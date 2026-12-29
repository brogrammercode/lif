"""Offline compatibility evidence for synthetic GDE exports."""

import hashlib
import json

from fixture import MASTER_FIELDS, verify_bundle
from storage import (InvalidData, digest, local_path, manifest_file, read_csv, read_json, staged_directory,
                     verify_directory, ward_lock, write_csv, write_json)


FIELDS = ("poi_id", "target_ward_no", "disposition", "reason")
FILES = {"import_preview.csv": FIELDS}
REVIEW_FIELDS = ("gers_id", "name", "category", "latitude", "longitude", "source_dataset",
                 "source_licence", "official_point_reference", "import_ready", "reason")


def fixture_preview(root, bundle, contract):
    origin = verify_bundle(bundle)
    rows = read_csv(bundle / "catalogue.csv", MASTER_FIELDS)
    evidence = {"origin_sha256": digest(bundle / "manifest.json"), "origin_run_id": origin["run_id"],
                "contract_sha256": digest(contract), "mode": "SYNTHETIC_REJECTION_ONLY"}
    preview = [{"poi_id": row["poi_id"], "target_ward_no": row["target_ward_no"],
                "disposition": "REJECTED", "reason": "SYNTHETIC_SOURCE"} for row in rows]
    return commit_preview(root, evidence, preview, "fixture-places-preview", "FIXTURE_PREVIEW")


def envelope_preview(root, bundle, contract, references=None):
    from source_policy import authorize

    manifest = read_json(bundle / "manifest.json")
    authorize("bihar_ward_layer", "identity", "export", purpose="reference")
    authorize("bihar_ward_layer", "extent", "export", purpose="reference")
    if isinstance(manifest, dict) and manifest.get("kind") == "overture-envelope-candidates":
        from overture_candidates import verify_overture

        authorize("overture_places", "poi", "export", purpose="reference")
        origin, rows = verify_overture(bundle)
        scope = origin["scope"]
        evidence = {
            "origin_sha256": digest(bundle / "manifest.json"), "mode": "OVERTURE_ENVELOPE_REJECTION_ONLY",
            "contract_sha256": digest(contract), "licence_url": origin["licence_url"],
            "attribution": origin["attribution"], "scope": scope,
            "source_licences": sorted({row["source_licence"] for row in rows}),
        }
        outcomes = {}
        review = None
        if references:
            from reference_checks import verify_references

            authorize("bihar_ward_layer", "point_count", "export", purpose="reference")
            outcomes = verify_references(references, bundle, origin, rows)
            evidence["reference_manifest_sha256"] = digest(references / "manifest.json")
            evidence["mode"] = "OVERTURE_POINT_REFERENCE_REVIEW_V1"
            review = [
                {**{field: row[field] for field in REVIEW_FIELDS[:7]},
                 "official_point_reference": "INTERSECTS", "import_ready": "NO",
                 "reason": "POLYGON_REVISION_OR_REUSE_UNVERIFIED"}
                for row in rows if outcomes[row["gers_id"]] == "INTERSECTS"
            ]
        reasons = {"DISJOINT": "OFFICIAL_REFERENCE_DISJOINT",
                   "INTERSECTS": "POLYGON_REVISION_OR_REUSE_UNVERIFIED"}
        preview = [
            {"poi_id": row["gers_id"], "target_ward_no": scope["attributes"]["WARD_NO"],
             "disposition": "REJECTED", "reason": reasons.get(outcomes.get(row["gers_id"]),
                                                             "WARD_MEMBERSHIP_UNVERIFIED")}
            for row in rows
        ]
        return commit_preview(root, evidence, preview, "overture-places-preview", "ENVELOPE_PREVIEW", review)

    if references:
        raise InvalidData("Official reference receipt must match the Overture candidate bundle.")
    from candidate_schema import ATTRIBUTION, LICENCE_URL, verify_candidates

    origin, rows = verify_candidates(bundle)
    source = "osm_overpass" if origin.get("collection_mode") == "OVERPASS_SELECTED_TAGS" else "osm_eastern_zone"
    authorize(source, "poi", "export", purpose="reference")
    scope = origin["scope"]
    ward = scope["attributes"]["WARD_NO"]
    evidence = {"origin_sha256": digest(bundle / "manifest.json"), "mode": "ENVELOPE_REJECTION_ONLY",
                "contract_sha256": digest(contract), "licence": "ODbL-1.0",
                "licence_url": LICENCE_URL, "attribution": ATTRIBUTION, "scope": scope}
    preview = [{"poi_id": row["source_id"], "target_ward_no": ward,
                "disposition": "REJECTED", "reason": "WARD_MEMBERSHIP_UNVERIFIED"} for row in rows]
    return commit_preview(root, evidence, preview, "envelope-places-preview", "ENVELOPE_PREVIEW")


def commit_preview(root, evidence, preview, kind, outcome, review=None):
    revision = hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()
    target = local_path(root / "output" / "places_previews" / revision)
    schemas = FILES if review is None else {**FILES, "reference_review.csv": REVIEW_FIELDS}
    with ward_lock(target.parent / ".coordinator.lock"):
        if not target.is_dir():
            with staged_directory(target) as stage:
                write_csv(stage / "import_preview.csv", FIELDS, preview)
                if review is not None:
                    write_csv(stage / "reference_review.csv", REVIEW_FIELDS, review)
                write_json(stage / "manifest.json", {
                    **evidence, "schema": 1, "kind": kind,
                    "files": {name: manifest_file(stage / name, csv_file=True) for name in schemas},
                })
        actual = verify_directory(target, schemas, kind)
        if any(actual.get(key) != value for key, value in evidence.items()) or read_csv(
            target / "import_preview.csv", FIELDS
        ) != preview:
            raise InvalidData("Committed local Places preview failed reconciliation.")
        if review is not None and read_csv(target / "reference_review.csv", REVIEW_FIELDS) != review:
            raise InvalidData("Committed reference review differs from the official point checks.")
    return {"outcome": outcome, "eligible": 0, "rejected": len(preview),
            "reference_review_rows": len(review) if review is not None else 0, "bundle": str(target)}
