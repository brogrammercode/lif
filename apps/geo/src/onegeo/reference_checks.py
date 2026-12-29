"""Check published candidate points against the official ward service."""

from collections import Counter
from datetime import datetime, timezone
from time import sleep
from uuid import uuid4

from boundary_policy import SourceBlocked
from overture_candidates import verify_overture
from storage import (InvalidData, digest, local_path, manifest_file, read_csv, safe_id,
                     staged_directory, verify_directory, write_csv, write_json)


FIELDS = ("gers_id", "status", "count")
FILES = {"point_references.csv": FIELDS}


def collect_references(root, source_bundle):
    from arcgis import point_reference, probe_ward
    from source_policy import authorize

    authorize("overture_places", "poi", "derive")
    authorize("bihar_ward_layer", "point_count", "export", purpose="reference")

    manifest, rows = verify_overture(source_bundle)
    if not 1 <= len(rows) <= 50:
        raise InvalidData("Reference checking requires a bundle of 1 to 50 published candidates.")
    attributes = manifest["scope"].get("attributes")
    if not isinstance(attributes, dict) or type(attributes.get("ULB_CODE")) is not int:
        raise InvalidData("Candidate bundle lacks the official ward identity.")
    ulb, ward = safe_id(str(attributes["ULB_CODE"])), safe_id(attributes["WARD_NO"])
    observed = probe_ward(ulb, ward)
    if observed["attributes"] != attributes:
        raise SourceBlocked("Official ward identity changed since the candidate scan.")
    started = datetime.now(timezone.utc)
    results, coordinates_seen = [], {}
    failure = None
    for row in rows:
        coordinates = float(row["longitude"]), float(row["latitude"])
        if failure is not None:
            reference = {"status": "PENDING", "count": ""}
        elif coordinates in coordinates_seen:
            reference = coordinates_seen[coordinates]
        else:
            try:
                reference = point_reference(ulb, ward, *coordinates, observed)
                coordinates_seen[coordinates] = reference
                sleep(0.35)
            except (SourceBlocked, InvalidData) as error:
                failure = str(error)
                reference = {"status": "REQUEST_FAILED", "count": ""}
        results.append({"gers_id": row["gers_id"], "status": reference["status"], "count": reference["count"]})
    summary = dict(Counter(record["status"] for record in results))
    target = local_path(root / "output" / "reference_checks" / ulb / ward
                        / f"{started:%Y%m%dT%H%M%S}-{uuid4().hex[:8]}")
    with staged_directory(target) as stage:
        write_csv(stage / "point_references.csv", FIELDS, results)
        write_json(stage / "manifest.json", {
            "kind": "overture-point-references", "schema": 1, "scope": "POINT_REFERENCE_ONLY",
            "ward": observed, "candidate_manifest_sha256": digest(source_bundle / "manifest.json"),
            "started_at": started.isoformat(), "observed_at": datetime.now(timezone.utc).isoformat(),
            "summary": summary, "failure": failure, "geometry_acquired": False, "import_ready": 0,
            "files": {"point_references.csv": manifest_file(stage / "point_references.csv", csv_file=True)},
        })
    verify_references(target, source_bundle, manifest, rows)
    return (3 if failure else 0), {
        "outcome": "POINT_REFERENCES_PARTIAL" if failure else "POINT_REFERENCES_CHECKED",
        "bundle": str(target), "summary": summary, "import_ready": 0, "failure": failure,
    }


def verify_references(bundle, source, origin, candidates):
    manifest = verify_directory(bundle, FILES, "overture-point-references")
    ward = manifest.get("ward")
    if (manifest.get("candidate_manifest_sha256") != digest(source / "manifest.json")
            or manifest.get("scope") != "POINT_REFERENCE_ONLY"
            or manifest.get("geometry_acquired") is not False or manifest.get("import_ready") != 0
            or not isinstance(ward, dict) or ward.get("attributes") != origin["scope"].get("attributes")):
        raise InvalidData("Point-reference manifest does not match the candidate evidence.")
    results = read_csv(bundle / "point_references.csv", FIELDS)
    if [row["gers_id"] for row in results] != [row["gers_id"] for row in candidates]:
        raise InvalidData("Point-reference rows do not match the candidate IDs.")
    expected = {"INTERSECTS": "1", "DISJOINT": "0", "PENDING": "", "REQUEST_FAILED": ""}
    if any(row["status"] not in expected or row["count"] != expected[row["status"]] for row in results):
        raise InvalidData("Point-reference count disagrees with its outcome.")
    if dict(Counter(row["status"] for row in results)) != manifest.get("summary"):
        raise InvalidData("Point-reference manifest summary disagrees with its CSV.")
    return {row["gers_id"]: row["status"] for row in results}
