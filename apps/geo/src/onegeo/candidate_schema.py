"""Shared CSV and attribution contract for OSM candidate bundles."""

import re

from storage import InvalidData, read_csv, verify_directory

LICENCE_URL = "https://www.openstreetmap.org/copyright"
ATTRIBUTION = "© OpenStreetMap contributors"
FIELDS = ("source_id", "source_url", "name", "name_hi", "category", "source_type",
          "latitude", "longitude", "coordinate_role", "ward_status", "import_ready")
FILES = {"poi_candidates.csv": FIELDS}


def verify_candidates(bundle):
    manifest = verify_directory(bundle, FILES, "osm-envelope-candidates")
    scope = manifest.get("scope")
    if (not isinstance(scope, dict) or scope.get("scope") != "REFERENCE_ENVELOPE_ONLY"
            or manifest.get("attribution") != ATTRIBUTION or manifest.get("licence_url") != LICENCE_URL
            or manifest.get("licence") != "ODbL-1.0" or type(manifest.get("import_ready")) is not int
            or manifest["import_ready"] != 0):
        raise InvalidData("Candidate bundle is missing envelope scope, licence or eligibility limits.")
    bounds = scope.get("bbox")
    identity = scope.get("attributes")
    ward = identity.get("WARD_NO") if isinstance(identity, dict) else None
    if (not isinstance(bounds, list) or len(bounds) != 4
            or any(type(value) not in (int, float) for value in bounds)
            or not isinstance(ward, str) or not re.fullmatch(r"[0-9]{1,4}", ward)):
        raise InvalidData("Candidate manifest is missing the official reference envelope or ward.")
    west, south, east, north = bounds
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise InvalidData("Candidate manifest contains invalid WGS84 bounds.")
    rows = read_csv(bundle / "poi_candidates.csv", FIELDS)
    counts = manifest.get("counts")
    if not isinstance(counts, dict) or counts.get("candidates") != len(rows):
        raise InvalidData("Candidate row count disagrees with the manifest.")
    seen = set()
    for row in rows:
        source = row["source_id"]
        if source in seen or not re.fullmatch(r"osm:(node|way|relation)/[1-9][0-9]*", source):
            raise InvalidData("Invalid or repeated OSM candidate source ID.")
        seen.add(source)
        role = "MAPPED_NODE" if source.startswith("osm:node/") else "REPRESENTATIVE_BBOX_CENTER"
        if (row["source_url"] != "https://www.openstreetmap.org/" + source.removeprefix("osm:")
                or row["coordinate_role"] != role or row["ward_status"] != "UNVERIFIED_ENVELOPE"
                or row["import_ready"] != "NO"):
            raise InvalidData("Candidate row claims eligibility beyond its envelope scope.")
        if not (west <= float(row["longitude"]) <= east and south <= float(row["latitude"]) <= north):
            raise InvalidData("Candidate coordinate is outside the reference envelope.")
    return manifest, rows
