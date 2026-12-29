"""Policy-scoped resolution input and lossless normalized observations."""

import re
from datetime import date, datetime, timezone

from boundary_policy import SourceBlocked
from location_evidence import BASES, POINT_ROLES, REFERENCE_ROLES, STATUS, evidence
from names import address_parts, clean, comparison_key, normalize_name
from overture_candidates import verify_overture
from source_policy import authorize
from storage import InvalidData, digest, read_csv, read_json, safe_id
from taxonomy_store import ROLES
from ward_state import fingerprint


FIELDS = ("observation_id", "source_id", "source_record_id", "source_group", "evidence", "observed_on", "name",
          "aliases", "raw_types", "feature_role", "address", "district", "locality", "lane", "postal_code",
          "branch", "landmark", "coordinate_role", "longitude", "latitude", "accuracy_m", "crs", "identity_basis",
          "ward_declaration", "lifecycle", "plus_code", "visibility")
POLICY = {"overture_places": "poi", "osm_eastern_zone": "named_features", "bihar_public_layers": "institution"}


def policy_for(source, config):
    field = POLICY.get(source, "supplemental")
    for operation in ("process", "retain", "derive"):
        authorize(source, field, operation, config=config)
    return authorize(source, field, "export", config=config, purpose="reference")


def fixture(path):
    checksum = digest(path)
    rows = read_csv(path, FIELDS)
    if digest(path) != checksum:
        raise InvalidData("Fixture input changed during acquisition.")
    return rows, checksum


def licensed(bundle, config, ulb, ward):
    header = read_json(bundle / "manifest.json")
    if header.get("kind") == "locality-graph":
        return graph_rows(bundle, config, ulb, ward)
    if header.get("kind") == "supplemental-evidence":
        return supplemental_rows(bundle, config, ulb, ward, header)
    if header.get("kind") != "overture-envelope-candidates":
        raise InvalidData("Unsupported licensed identity bundle type.")
    rule = policy_for("overture_places", config)
    manifest, inputs = verify_overture(bundle)
    attrs = manifest["scope"]["attributes"]
    if (str(attrs["ULB_CODE"]), attrs["WARD_NO"]) != (ulb, ward):
        raise InvalidData("Licensed candidate bundle belongs to another ward.")
    checksum = digest(bundle / "manifest.json")
    rows = []
    for item in inputs:
        key = fingerprint({"source_id": "overture_places", "external_id": item["gers_id"],
                           "snapshot": manifest["source_snapshot"], "input": checksum})
        row = {name: "" for name in FIELDS}
        row.update(observation_id=key, source_id="overture_places", source_record_id=item["gers_id"],
                   source_group=f"overture-upstream-{item['source_dataset'].casefold()}",
                   evidence=f"{checksum}:{rule['revision']}:{item['source_licence']}",
                   observed_on=manifest["source_snapshot"].split(".")[0], name=item["name"], raw_types=item["source_type"],
                   feature_role="PLACE", coordinate_role="ESTABLISHMENT_PIN", longitude=item["longitude"],
                   latitude=item["latitude"], crs="EPSG:4326", identity_basis="NAMED_SOURCE", visibility="PUBLIC")
        rows.append(row)
    return rows, checksum


def graph_rows(bundle, config, ulb, ward):
    from locality_graph import ALIASES, FEATURES, verify_graph

    verify_graph(bundle, config)
    header = read_json(bundle / "manifest.json")
    if (header["evidence"]["ulb"], header["evidence"]["ward"]) != (ulb, ward):
        raise InvalidData("Licensed locality graph belongs to another ward.")
    checksum = digest(bundle / "manifest.json")
    shapes = {item["id"]: item["geometry"] for item in read_json(bundle / "geometry.geojson")["features"]}
    aliases = {}
    for entry in read_csv(bundle / "aliases.csv", ALIASES):
        aliases.setdefault(entry["feature_id"], []).append(entry["alias"])
    kinds = {"river": "WATERWAY", "road": "ROAD", "lane": "ROAD", "bridge": "ROAD",
             "junction": "JUNCTION", "locality": "LOCALITY", "geographic_reference": "LANDMARK"}
    rows = []
    for entry in read_csv(bundle / "features.csv", FEATURES):
        source = entry["source_id"]
        rule = policy_for(source, config)
        shape = shapes.get(entry["feature_id"], {})
        role = "UNKNOWN"
        basis = "REFERENCE"
        lon = lat = ""
        raw_type = entry["kind"]
        if source == "bihar_public_layers":
            raw_type = entry["record_id"].rpartition("-")[0] or raw_type
        if shape.get("type") == "Point":
            lon, lat = map(str, shape["coordinates"])
            if source == "bihar_public_layers" and entry["kind"] == "institution":
                role, basis = "OFFICIAL_POINT", "PUBLIC_OFFICIAL"
            else:
                role = "SOURCE_POINT"
        elif shape:
            role = "ROAD_LINE" if shape["type"] in {"LineString", "MultiLineString"} else "POLYGON"
        row = dict.fromkeys(FIELDS, "")
        row.update(observation_id=fingerprint([checksum, entry["feature_id"]]), source_id=source,
                   source_record_id=entry["record_id"], source_group=source, evidence=f"{checksum}:{rule['revision']}",
                   observed_on=entry["observed_on"], name=entry["original_name"] or entry["name"],
                   aliases="|".join(sorted(set(aliases.get(entry["feature_id"], ())))), raw_types=raw_type,
                   feature_role=kinds.get(entry["kind"], "PLACE"), locality=entry["locality"],
                   coordinate_role=role, longitude=lon, latitude=lat, crs="EPSG:4326", identity_basis=basis,
                   ward_declaration=entry["declared_ward"], visibility="PUBLIC")
        rows.append(row)
    return rows, checksum


def supplemental_rows(bundle, config, ulb, ward, header):
    from supplemental import FIELDS as SUPPLEMENTAL_FIELDS, verify

    if (header["ulb"], header["ward"]) != (ulb, ward):
        raise InvalidData("Supplemental bundle belongs to another ward.")
    verify(bundle, config)
    checksum = digest(bundle / "manifest.json")
    rows = []
    for entry in read_csv(bundle / "observations.csv", SUPPLEMENTAL_FIELDS):
        if entry["source_id"] == "overture_places":
            # The Overture bundle carries original raw provider types. Its downstream summary
            # supplies neither new source independence nor another coordinate observation.
            continue
        source = entry["source_id"]
        rule = policy_for(source, config)
        row = dict.fromkeys(FIELDS, "")
        row.update(observation_id=entry["observation_id"], source_id=source,
                   source_record_id=entry["external_id"], source_group=entry["source_group"],
                   evidence=f"{entry['source_hash']}:{rule['revision']}", observed_on=entry["observed_on"],
                   name=entry["name"], raw_types=entry["category"], feature_role="PLACE",
                   address=entry["address"], locality=entry["locality"], coordinate_role="UNKNOWN",
                   identity_basis="NAMED_SOURCE" if entry["branch_status"] == "BRANCH_CORROBORATED" else "UNKNOWN",
                   visibility="PUBLIC")
        rows.append(row)
    return rows, checksum


def normalize(rows, rules, config, ward, boundary, *, synthetic):
    seen = set()
    rejected, accepted = [], {}
    if len(rows) > 5000:
        raise InvalidData("Identity input exceeds its 5,000-row review limit.")
    for line, row in enumerate(rows, 2):
        if row["visibility"] != "PUBLIC":
            rejected.append({"observation_id": f"input-row-{line}", "row": str(line), "reason": "VISIBILITY_DENIED"})
            continue
        key = safe_id(row["observation_id"])
        if key in seen:
            raise InvalidData("Duplicate observation ID within the input.")
        seen.add(key)
        source = safe_id(row["source_id"])
        if synthetic:
            if not source.startswith("fixture_") and source != "approved_directory":
                rejected.append({"observation_id": key, "row": str(line), "reason": "FIXTURE_SOURCE_ONLY"})
                continue
        else:
            policy_for(source, config)
        try:
            for field in set(FIELDS) - {"longitude", "latitude", "plus_code"}:
                clean(row[field], 800 if field == "aliases" else 300)
            observed = date.fromisoformat(row["observed_on"])
            safe_id(row["source_group"])
            ward_claim = row["ward_declaration"]
            if (not row["evidence"] or not row["source_record_id"] or not row["name"]
                    or observed > datetime.now(timezone.utc).date()
                    or row["feature_role"] not in ROLES
                    or row["coordinate_role"] not in POINT_ROLES | REFERENCE_ROLES or row["identity_basis"] not in BASES
                    or row["lifecycle"] not in STATUS or (ward_claim and not re.fullmatch(r"[0-9]{1,4}", ward_claim))):
                raise InvalidData("Incomplete source, feature or time provenance.")
            number = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
            if any(len(row[name]) > 28 or not re.fullmatch(number, row[name])
                   for name in ("longitude", "latitude") if row[name]):
                raise InvalidData("Coordinate text is not a supported decimal value.")
            if row["plus_code"] and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9+]{0,19}", row["plus_code"]):
                raise InvalidData("Invalid location-code input characters.")
            name = normalize_name(row["name"])
            if not name["comparison"]:
                raise InvalidData("Name has no comparison key.")
            alias_values = [clean(value.strip()) for value in row["aliases"].split("|") if value.strip()]
            aliases = [{"value": value, "kind": "OBSERVED", "evidence": row["evidence"]} for value in alias_values]
            address = address_parts(row["address"], **{key: row[key] for key in ("district", "locality", "lane",
                                                                                "postal_code", "branch")})
            raw = [clean(value.strip()) for value in row["raw_types"].split("|") if value.strip()]
            mapping_source = "approved_directory" if synthetic else source
            mapping = rules.classify(mapping_source, raw, row["feature_role"])
            code_allowed = synthetic
            if row["plus_code"] and not synthetic:
                try:
                    authorize(source, "location_code", "derive", config=config)
                    code_allowed = True
                except SourceBlocked:
                    pass
            location = evidence(row, boundary, ward, code_allowed=code_allowed)
            accepted[key] = {**row, "display_name": name["display_nfc"], "language": name["language"],
                             "search_name": name["comparison"], "match_names": {name["comparison"],
                                *(comparison_key(item["value"]) for item in aliases if comparison_key(item["value"]))},
                             "address_data": address, "observed_aliases": aliases, "mapping": mapping,
                             "category": mapping["category"], "location": location}
        except (InvalidData, ValueError):
            rejected.append({"observation_id": key, "row": str(line), "reason": "INVALID_OBSERVATION_FIELDS"})
    return accepted, rejected
