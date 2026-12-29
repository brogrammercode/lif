"""A locally verified import of the documented Overture Places export."""

import hashlib
import json
import re
from collections import Counter

from storage import (InvalidData, local_path, manifest_file, read_csv, staged_directory,
                     verify_directory, ward_lock, write_csv, write_json)


RELEASE = "2026-12-16.0"
ATTRIBUTION = "Overture Maps Foundation and source contributors"
TERMS = "https://docs.overturemaps.org/attribution/"
LICENCES = {"meta": "CDLA-Permissive-2.0", "Microsoft": "CDLA-Permissive-2.0",
            "Foursquare": "Apache-2.0"}
MAPPING = {
    "womens_clothing_store": "RETAIL", "fabric_store": "RETAIL", "shopping": "RETAIL",
    "traditional_clothing": "RETAIL", "fashion_and_apparel_store": "RETAIL", "clothing_store": "RETAIL",
    "textile_manufacturer": "INDUSTRIAL", "manufacturer": "INDUSTRIAL",
    "hindu_place_of_worship": "RELIGIOUS", "financial_service": "PROFESSIONAL",
    "insurance_agency": "PROFESSIONAL", "professional_service": "PROFESSIONAL",
    "school": "EDUCATION", "education": "EDUCATION", "post_office": "GOVERNMENT",
    "community_and_government": "GOVERNMENT", "party_and_event_planning": "EVENTS",
    "internet_cafe": "DIGITAL", "import_export_service": "LOGISTICS",
    "gas_station": "FUEL_ENERGY", "doctors_office": "HEALTHCARE",
    "candy_store": "FOOD_BEVERAGE", "amusement_park": "RECREATION",
}
FIELDS = ("gers_id", "name", "category", "source_type", "latitude", "longitude",
          "source_dataset", "source_licence", "provider_confidence", "ward_status", "import_ready")
FILES = {"poi_candidates.csv": FIELDS}
GERS_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def safe_display(value):
    if not isinstance(value, str) or len(value) > 120:
        return ""
    clean = " ".join(value.split())
    return "" if clean.startswith(("=", "+", "-", "@")) else clean


def scope_bounds(scope):
    if not isinstance(scope, dict) or scope.get("scope") != "REFERENCE_ENVELOPE_ONLY":
        raise InvalidData("Overture candidates require the reference envelope.")
    bounds = scope.get("bbox")
    identity = scope.get("attributes")
    if (not isinstance(bounds, list) or len(bounds) != 4
            or any(type(value) not in (int, float) for value in bounds)
            or not isinstance(identity, dict) or type(identity.get("ULB_CODE")) is not int
            or type(identity.get("OBJECTID")) is not int or identity["OBJECTID"] <= 0
            or not isinstance(identity.get("WARD_NO"), str)
            or not re.fullmatch(r"[0-9]{1,4}", identity["WARD_NO"])):
        raise InvalidData("Reference envelope is invalid.")
    west, south, east, north = bounds
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90
            and east - west <= 0.05 and north - south <= 0.05):
        raise InvalidData("Reference envelope is outside the bounded collection scope.")
    return west, south, east, north


def normalize(document, scope):
    west, south, east, north = scope_bounds(scope)
    features = document.get("features") if isinstance(document, dict) else None
    if not isinstance(features, list) or document.get("type") != "FeatureCollection" or len(features) > 500:
        raise InvalidData("Expected a bounded Overture GeoJSON feature collection.")
    seen, rows, counts = set(), [], Counter(received=len(features))
    for feature in features:
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise InvalidData("Malformed Overture feature.")
        identifier, geometry, props = feature.get("id"), feature.get("geometry"), feature.get("properties")
        if not isinstance(identifier, str) or not GERS_ID.fullmatch(identifier) or identifier in seen:
            raise InvalidData("Invalid or repeated GERS ID.")
        seen.add(identifier)
        if not isinstance(geometry, dict) or geometry.get("type") != "Point" or not isinstance(props, dict):
            raise InvalidData("Expected a Place point feature and properties.")
        point = geometry.get("coordinates")
        if (not isinstance(point, list) or len(point) != 2
                or any(type(value) not in (int, float) for value in point)):
            raise InvalidData("Place point coordinate is invalid.")
        longitude, latitude = point
        if not (west <= longitude <= east and south <= latitude <= north):
            raise InvalidData("Overture Place lies outside the requested rectangle.")
        provenance = props.get("sources")
        if not isinstance(provenance, list) or any(not isinstance(source, dict) for source in provenance):
            raise InvalidData("Place feature is missing its source lineage.")
        primary = {source.get("dataset") for source in provenance
                   if source.get("property") in ("", None) and isinstance(source.get("dataset"), str)}
        contributors = {source.get("dataset") for source in provenance if isinstance(source.get("dataset"), str)}
        if (len(primary) != 1 or contributors - {*LICENCES, "Overture"}
                or not primary <= LICENCES.keys()):
            counts["excluded_unknown_licence"] += 1
            continue
        dataset, = primary
        names = props.get("names")
        name = safe_display(names.get("primary")) if isinstance(names, dict) else ""
        taxonomy = props.get("taxonomy")
        source_type = taxonomy.get("primary") if isinstance(taxonomy, dict) else ""
        confidence = props.get("confidence")
        if not isinstance(source_type, str) or not re.fullmatch(r"[a-z0-9_]{1,100}", source_type):
            raise InvalidData("Overture Place classification is invalid.")
        if type(confidence) not in (int, float) or not 0 <= confidence <= 1:
            raise InvalidData("Overture Place confidence is outside its declared range.")
        rows.append({"gers_id": identifier, "name": name, "category": MAPPING.get(source_type, "UNKNOWN"),
                     "source_type": source_type, "latitude": latitude, "longitude": longitude,
                     "source_dataset": dataset, "source_licence": LICENCES[dataset],
                     "provider_confidence": confidence, "ward_status": "UNVERIFIED_ENVELOPE",
                     "import_ready": "NO"})
    counts["candidates"] = len(rows)
    return sorted(rows, key=lambda row: row["gers_id"]), dict(counts)


def verify_overture(bundle):
    evidence = verify_directory(bundle, FILES, "overture-envelope-candidates")
    if (evidence.get("source_snapshot") != RELEASE or evidence.get("attribution") != ATTRIBUTION
            or evidence.get("licence_url") != TERMS or evidence.get("import_ready") != 0):
        raise InvalidData("Overture candidate licence, release or import limits are missing.")
    west, south, east, north = scope_bounds(evidence.get("scope"))
    rows = read_csv(bundle / "poi_candidates.csv", FIELDS)
    counts = evidence.get("counts")
    if not isinstance(counts, dict) or counts.get("candidates") != len(rows):
        raise InvalidData("Overture manifest count disagrees with its CSV.")
    seen = set()
    for row in rows:
        identity = row["gers_id"]
        if (not GERS_ID.fullmatch(identity) or identity in seen
                or LICENCES.get(row["source_dataset"]) != row["source_licence"]
                or row["ward_status"] != "UNVERIFIED_ENVELOPE" or row["import_ready"] != "NO"
                or not (west <= float(row["longitude"]) <= east and south <= float(row["latitude"]) <= north)):
            raise InvalidData("Overture candidate row has invalid source or geographic status.")
        seen.add(identity)
    return evidence, rows


def commit_overture(root, path, expected_sha256, scope, ulb, ward):
    from source_policy import authorize

    for operation in ("acquire", "process", "retain"):
        authorize("overture_places", "poi", operation)
    with local_path(path).open("rb") as stream:
        payload = stream.read(1024 * 1024 + 1)
    payload_sha = hashlib.sha256(payload).hexdigest()
    if len(payload) > 1024 * 1024 or payload_sha != expected_sha256.lower():
        raise InvalidData("Overture export exceeds its limit or checksum differs from the capture.")
    rows, counts = normalize(json.loads(payload), scope)
    evidence = {"scope": scope, "source_snapshot": RELEASE, "capture_sha256": payload_sha,
                "endpoint": "https://docs.overturemaps.org/guides/places/",
                "licence_url": TERMS, "attribution": ATTRIBUTION, "counts": counts, "import_ready": 0}
    revision = hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()
    target = local_path(root / "output" / "overture_candidates" / ulb / ward / revision)
    with ward_lock(target.parent / ".coordinator.lock"):
        if not target.is_dir():
            with staged_directory(target) as stage:
                write_csv(stage / "poi_candidates.csv", FIELDS, rows)
                write_json(stage / "manifest.json", {
                    **evidence, "schema": 1, "kind": "overture-envelope-candidates",
                    "files": {"poi_candidates.csv": manifest_file(stage / "poi_candidates.csv", csv_file=True)},
                })
        stored, saved_rows = verify_overture(target)
        if (any(stored.get(key) != value for key, value in evidence.items())
                or saved_rows != [{key: str(value) for key, value in row.items()} for row in rows]):
            raise InvalidData("Overture candidate bundle differs from its verified input.")
    return {"outcome": "OVERTURE_ENVELOPE_CANDIDATES", "bundle": str(target), **evidence}
