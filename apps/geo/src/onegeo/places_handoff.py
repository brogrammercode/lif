"""Immutable, offline compatibility preview for the 1MORE Places CSV importer."""

import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from shapely.geometry import Point

from boundary import parse_boundary
from boundary_policy import SourceBlocked
from location_evidence import distance
from names import clean
from source_policy import authorize, https_url
from spatial_rules import coordinate
from storage import (InvalidData, digest, local_path, manifest_file, read_csv, read_json, safe_id,
                     verify_directory, ward_lock, write_csv, write_json)
from ward_export import ACTUAL, collect, verify as verify_ward
from ward_state import fingerprint


APP_CSV = ("name", "category", "address", "locality", "latitude", "longitude", "aliases", "external_id", "code", "place_id")
INVENTORY = (*APP_CSV, "version", "source_name")
MAPPING = ("entity_uuid", "city_id", "place_id", "code", "target_version")
SOURCES = ("source_id", "field", "name", "reference", "license", "attribution", "approval_id")
CATEGORIES = ("category", "subcategory", "app_category")
APP_CATEGORIES = {"station", "hospital", "school", "market", "shop", "landmark", "food", "other"}
REPORT = ("entity_uuid", "target_ward_no", "disposition", "reason", "expected_place_id", "expected_code",
          "expected_version", "search_ready", "pickup_ready")
SIMULATION = ("entity_uuid", *APP_CSV[:8], "source_name")
CITY = {"city_id", "ulb", "revision", "scope", "approval_id", "observed_on", "expires_on", "boundary", "inventory_sha256"}
FILES = {"app_import_candidate.csv": APP_CSV, "simulation_candidates.csv": APP_CSV,
         "import_preview.csv": REPORT, "summary.json": None, "source.json": None}
STATUSES = {"ADD", "UPDATE", "UNCHANGED", "CONFLICT", "UNMAPPED", "REJECTED", "SCHEMA_ONLY"}


def contract(config):
    pin = read_json(config / "places_contract.json")
    repo = config.parents[2]
    if (repo / "apps/api/v2/src/features/city_catalogue").is_dir():
        for name, expected in pin["files"].items():
            if digest(repo / name) != expected:
                raise InvalidData("The Places importer changed. Revalidate the pinned compatibility contract.")
    return pin


def checked(path, sha256):
    path = local_path(path)
    if not sha256 or path.stat().st_size > 16 * 1024 * 1024 or digest(path) != sha256.lower():
        raise InvalidData("Use the expected SHA-256 of the bounded local Places input.")
    return path


def text(value, maximum, required=False):
    value = clean(value, maximum)
    if value != value.strip() or len(value.encode("utf-16-le")) // 2 > maximum or required and not value:
        raise InvalidData("Text is blank, untrimmed or outside the Places field limit.")
    return value


def target_id(value):
    return text(value, 100, True)


def identity(value):
    if str(UUID(value)) != value:
        raise InvalidData("Expected a canonical GDE UUID.")
    return value


def code(value):
    if not re.fullmatch(r"L[1-9][0-9]{0,18}", value):
        raise InvalidData("Use an existing app-owned place code.")
    return value


def version(value):
    if not re.fullmatch(r"[1-9][0-9]{0,14}", value):
        raise InvalidData("Expected an existing app version.")
    return value


def city_inputs(args, ulb, simulation):
    if not args.city:
        if args.inventory or args.mapping:
            raise InvalidData("A comparison inventory or mapping requires its pinned city.")
        return {}, None, None, []
    snap = read_json(checked(args.city, args.city_sha256))
    if (set(snap) != CITY or snap["scope"] != ("SYNTHETIC" if simulation else "APPROVED_LOCAL")
            or snap["ulb"] != ulb or not date.fromisoformat(snap["observed_on"]) <= date.today() <= date.fromisoformat(snap["expires_on"])):
        raise InvalidData("City snapshot is stale or has the wrong scope or ULB.")
    target_id(snap["city_id"])
    safe_id(snap["revision"])
    safe_id(snap["approval_id"])
    raw = snap["boundary"]
    if set(raw) != {"type", "coordinates"} or raw["type"] not in {"Polygon", "MultiPolygon"}:
        raise InvalidData("City boundary must use the app's WGS84 polygon shape.")
    polygons = [raw["coordinates"]] if raw["type"] == "Polygon" else raw["coordinates"]
    if (not 1 <= len(polygons) <= 12 or any(not 1 <= len(poly) <= 8 or any(
            not 4 <= len(ring) <= 2000 or ring[0] != ring[-1] or any(
                len(pair) != 2 or any(type(number) not in {int, float} for number in pair) for pair in ring)
            for ring in poly) for poly in polygons)):
        raise InvalidData("City boundary exceeds the app importer limits.")
    boundary = parse_boundary(json.dumps(raw, allow_nan=False).encode("utf-8"))
    inventory = read_csv(checked(args.inventory, snap["inventory_sha256"]), INVENTORY) if args.inventory else None
    mappings = read_csv(checked(args.mapping, args.mapping_sha256), MAPPING) if args.mapping else []
    return snap, boundary, inventory, mappings


def payload(row):
    labels = row["aliases"].split("|") if row["aliases"] else []
    if len(labels) > 16 or len(set(labels)) != len(labels):
        raise InvalidData("Aliases exceed the app limit or repeat.")
    text(row["name"], 120, True)
    text(row["address"], 250, True)
    text(row["locality"], 100)
    text(row["external_id"], 150)
    for label in labels:
        text(label, 120, True)
    if row["category"] not in APP_CATEGORIES:
        raise InvalidData("Category is outside the Places contract.")
    return coordinate(row["longitude"], row["latitude"], "EPSG:4326", "LON_LAT")


def plan(candidates, blocked, city, boundary, inventory, mappings, ward):
    by_id, by_code, mapped = {}, {}, {}
    index, names, source_ids = {}, defaultdict(list), defaultdict(list)
    target_repeats = Counter()
    for row in inventory or []:
        app_id, app_code = target_id(row["place_id"]), code(row["code"])
        version(row["version"])
        text(row["source_name"], 120, True)
        if app_id in by_id or app_code in by_code:
            raise InvalidData("Inventory snapshot has conflicting app IDs or codes.")
        by_id[app_id] = by_code[app_code] = row
        index[app_id] = payload(row)
        names[row["name"].lower()].append(row)
        if row["external_id"]:
            source_ids[row["source_name"], row["external_id"]].append(row)
    for row in mappings:
        entity = identity(row["entity_uuid"])
        if entity in mapped or row["city_id"] != city.get("city_id") or not (row["place_id"] or row["code"]):
            raise InvalidData("Mappings need distinct GDE IDs and an app-owned target in this city.")
        if row["place_id"]:
            target_id(row["place_id"])
        if row["code"]:
            code(row["code"])
        version(row["target_version"])
        mapped[entity] = row
        target = by_id.get(row["place_id"]) if row["place_id"] else by_code.get(row["code"])
        if target:
            target_repeats[target["place_id"]] += 1
    if set(mapped) - (set(candidates) | set(blocked)):
        raise InvalidData("Places mapping contains an entity outside this ward bundle.")
    valid, preview, duplicate_index = {}, {}, defaultdict(list)
    for entity, item in candidates.items():
        try:
            point = payload(item["row"])
        except InvalidData:
            blocked[entity] = "INVALID_APP_VALUES"
            continue
        valid[entity] = point
        row = item["row"]
        duplicate_index[("name", row["name"].lower())].append(entity)
        if row["external_id"]:
            duplicate_index[("source", item["source_name"], row["external_id"])].append(entity)
    def record(entity, state, reason, target=None, candidate=None):
        preview[entity] = {"entity_uuid": entity, "target_ward_no": ward, "disposition": state, "reason": reason,
            "expected_place_id": target["place_id"] if target else "", "expected_code": target["code"] if target else "",
            "expected_version": target["version"] if target else "", "search_ready": "YES" if state in {"ADD", "UPDATE", "UNCHANGED"} else "NO",
            "pickup_ready": candidate["pickup"] if candidate and state in {"ADD", "UPDATE", "UNCHANGED"} else "NO"}
    accepted = []
    for entity in sorted(valid):
        point = valid[entity]
        item = candidates[entity]
        row = item["row"]
        if boundary is None or inventory is None:
            record(entity, "SCHEMA_ONLY", "CITY_OR_INVENTORY_NOT_AVAILABLE")
            continue
        if not boundary.covers(Point(*point)):
            record(entity, "REJECTED", "OUTSIDE_CITY")
            continue
        mapping = mapped.get(entity)
        target = None
        if mapping:
            left = by_id.get(mapping["place_id"])
            right = by_code.get(mapping["code"])
            if ((mapping["place_id"] and not left) or (mapping["code"] and not right) or (left and right and left != right)):
                record(entity, "UNMAPPED", "MAPPED_APP_IDENTITY_NOT_FOUND_OR_CONFLICTING")
                continue
            target = left or right
            if target["version"] != mapping["target_version"]:
                record(entity, "CONFLICT", "TARGET_CHANGED", target)
                continue
            if target_repeats[target["place_id"]] > 1:
                record(entity, "CONFLICT", "MULTIPLE_ENTITIES_FOR_APP_TARGET", target)
                continue
        target_key = target["place_id"] if target else ""
        ext_key = item["source_name"], row["external_id"]
        name_key = row["name"].lower()
        peers = duplicate_index[("name", name_key)]
        if ((row["external_id"] and len(duplicate_index[("source", *ext_key)]) > 1)
                or len(peers) > 250 or any(candidate != entity and distance(point, valid[candidate]) <= 100 for candidate in peers)):
            record(entity, "CONFLICT", "DUPLICATE_IN_CANDIDATES", target)
            continue
        external = source_ids[ext_key]
        if any(other["place_id"] != target_key for other in external):
            record(entity, "UNMAPPED" if not target else "CONFLICT", "EXTERNAL_ID_REQUIRES_EXPLICIT_MAPPING", target)
            continue
        if any(other["place_id"] != target_key and distance(point, index[other["place_id"]]) <= 100 for other in names[name_key]):
            record(entity, "CONFLICT", "EXISTING_NEAR_SAME_NAME", target)
            continue
        if target:
            aliases = list(dict.fromkeys(
                alias for value in (target["aliases"], row["aliases"]) for alias in value.split("|") if alias))
            if len(aliases) > 16:
                record(entity, "CONFLICT", "MERGED_ALIASES_EXCEED_APP_LIMIT", target)
                continue
            update = {**row, "place_id": target["place_id"], "code": target["code"],
                      "locality": row["locality"] or target["locality"], "aliases": "|".join(aliases)}
            changes = (any(update[key] != target[key] for key in ("name", "address", "locality", "aliases", "category"))
                       or bool(update["external_id"] and update["external_id"] != target["external_id"]))
            if not changes and point == index[target_key]:
                record(entity, "UNCHANGED", "APP_FIELDS_MATCH", target, item)
                continue
            record(entity, "UPDATE", "EXPLICIT_APP_TARGET", target, item)
            accepted.append(update)
        else:
            record(entity, "ADD", "NO_APP_COLLISION", candidate=item)
            accepted.append(row)
    for entity, reason in blocked.items():
        record(entity, "REJECTED", reason)
    if len(accepted) > 250:
        for row in preview.values():
            if row["disposition"] in {"ADD", "UPDATE"}:
                row.update(disposition="REJECTED", reason="APP_BATCH_LIMIT_SELECT_SMALLER_SCOPE", search_ready="NO", pickup_ready="NO")
        accepted = []
    return [preview[key] for key in sorted(preview)], accepted


def approved_source(config, source_id):
    profile = [row for row in read_csv(config / "places_sources.csv", SOURCES) if row["source_id"] == source_id]
    if len(profile) != 1:
        raise InvalidData("Select one approved single-source Places import profile.")
    profile = profile[0]
    safe_id(profile["approval_id"])
    for operation in ("process", "retain", "derive", "export"):
        permission = authorize(source_id, profile["field"], operation, config=config)
    https_url(profile["reference"])
    if profile["attribution"] != permission["attribution"]:
        raise InvalidData("Places attribution differs from the current source policy.")
    source = {key: text(profile[key], limit, True) for key, limit in
              (("name", 120), ("reference", 400), ("license", 120), ("attribution", 200))}
    return dict(source, reuse_approved=True), profile["approval_id"]


def verify_current(root, config, contract, master, evidence):
    inputs = contract["inputs"]
    spatial_path = local_path(Path(inputs["spatial_path"]))
    survey_path = local_path(Path(inputs["survey_path"])) if inputs["survey_path"] else None
    if digest(spatial_path / "manifest.json") != inputs["spatial_manifest"]:
        raise InvalidData("The Ward spatial manifest differs from the export pin.")
    try:
        spec, current, current_master, current_evidence, *rest = collect(
            root, config, spatial_path, survey_path, contract["profile"], None, offline=True)
    except SourceBlocked as error:
        raise InvalidData("Current authoritative ward or source permission is unavailable.") from error
    if (spec["authority"] != "OFFICIAL" or current != inputs or current_master != master
            or current_evidence != evidence or rest[3]["completion"]["state"] != "COMPLETE"):
        raise InvalidData("Current ward geometry, evidence, readiness or permissions differ from the export.")


def ward_candidates(root, config, args):
    bundle = local_path(args.ward_bundle)
    manifest, rows, details, summary = verify_ward(bundle)
    spec = manifest["contract"]
    pins = {"ward_export": manifest["revision"], "ward_export_manifest": digest(bundle / "manifest.json"),
            "ward_scope": spec["scope"], "ward_outcome": summary["completion"]["state"],
            "ward_geometry": spec["inputs"]["boundary_geometry_sha256"],
            "ward_boundary": spec["inputs"]["boundary"]}
    complete = spec["scope"] == "OFFICIAL" and summary["completion"]["state"] == "COMPLETE"
    if complete:
        verify_current(root, config, spec, rows, details)
    category_map = {}
    for row in read_csv(config / "places_categories.csv", CATEGORIES):
        key = row["category"], row["subcategory"]
        if key in category_map or row["app_category"] not in APP_CATEGORIES:
            raise InvalidData("The Places taxonomy mapping is ambiguous or invalid.")
        category_map[key] = row["app_category"]
    source, approval = approved_source(config, args.source) if args.source and complete else ({}, "")
    evidence = {row["entity_uuid"]: row for row in details}
    candidates, blocked, provenance = {}, {}, {}
    for row in rows:
        entity = identity(row["poi_id"])
        detail = evidence[entity]
        source_id, _, source_record = row["source_id"].partition(":")
        category = category_map.get((row["category"], row["subcategory"]), category_map.get((row["category"], "")))
        if not complete:
            blocked[entity] = "PARTIAL_OR_NONAUTHORITATIVE_WARD"
        elif (row["import_ready"] != "YES" or detail["catalogue_import_ready"] != "YES"
              or detail["coordinate_role"] not in ACTUAL or detail["ward_status"] != "INSIDE"
              or detail["official_owner"] != spec["ward"] or detail["identity_status"] != "IDENTITY_RESOLVED"
              or detail["lifecycle"] != "OPEN" or detail["conflict_status"] or not detail["coordinate_observation_id"]):
            blocked[entity] = "NOT_WARD_IMPORT_READY"
        elif not source or source_id != args.source:
            blocked[entity] = "APP_SOURCE_APPROVAL_REQUIRED"
        elif not category:
            blocked[entity] = "APP_CATEGORY_REVIEW_REQUIRED"
        else:
            aliases = json.loads(row["aliases"])
            if any("|" in value for value in aliases):
                blocked[entity] = "ALIAS_CONTAINS_APP_SEPARATOR"
                continue
            candidates[entity] = {"row": dict(name=row["name"], category=category, address=row["address"],
                locality="", latitude=row["latitude"], longitude=row["longitude"], aliases="|".join(aliases),
                external_id=source_record, code="", place_id=""), "source_name": source["name"],
                "pickup": detail["pickup_ready"]}
            provenance[entity] = dict(coordinate_observation=detail["coordinate_observation_id"],
                                      source_observations=json.loads(detail["source_observation_refs"]))
    return spec["ulb"], spec["ward"], pins, candidates, blocked, source, approval, provenance


def simulation_candidates(args):
    path = checked(args.simulation_csv, args.simulation_sha256)
    rows = read_csv(path, SIMULATION)
    candidates = {}
    for row in rows:
        entity = identity(row["entity_uuid"])
        if entity in candidates:
            raise InvalidData("Simulation contains duplicate GDE entities.")
        candidates[entity] = {"row": {key: row.get(key, "") for key in APP_CSV},
                              "source_name": text(row["source_name"], 120, True), "pickup": "NO"}
    source_names = {item["source_name"] for item in candidates.values()}
    if len(source_names) > 1:
        raise InvalidData("Use one source per simulated app upload.")
    return (safe_id(args.ulb), safe_id(args.ward), {"simulation_sha256": digest(path)},
            candidates, {}, {}, "", {})


def summary_for(mode, preview, app_count, simulation_count):
    return {"mode": mode, "rows": len(preview), "app_import_candidates": app_count,
            "simulation_candidates": simulation_count, "dispositions": dict(sorted(Counter(
                row["disposition"] for row in preview).items())), "app_writes": 0}


def verify_handoff(bundle, expected=None):
    bundle = local_path(bundle)
    manifest = verify_directory(bundle, FILES, "places-handoff")
    pins = manifest["evidence"]
    revision = fingerprint([pins, manifest["files"]])
    if revision != manifest["revision"] or revision != (expected or bundle.name):
        raise InvalidData("Places handoff revision differs from its content.")
    preview = read_csv(bundle / "import_preview.csv", REPORT)
    app = read_csv(bundle / "app_import_candidate.csv", APP_CSV)
    simulated = read_csv(bundle / "simulation_candidates.csv", APP_CSV)
    mode = pins["mode"]
    action_count = sum(row["disposition"] in {"ADD", "UPDATE"} for row in preview)
    source = read_json(bundle / "source.json")
    if (mode not in {"ACTIONABLE_PREVIEW", "WITHHELD", "SCHEMA_ONLY", "SIMULATION_ONLY"}
            or (bool(app) and (mode != "ACTIONABLE_PREVIEW" or not source.get("reuse_approved")))
            or (bool(simulated) and mode != "SIMULATION_ONLY")
            or action_count != len(app) + len(simulated) or action_count > 250
            or len({identity(row["entity_uuid"]) for row in preview}) != len(preview)
            or any(row["disposition"] not in STATUSES or row["target_ward_no"] != pins["ward"] for row in preview)):
        raise InvalidData("Places handoff counts, disposition or evidence class disagree.")
    actions = [row for row in preview if row["disposition"] in {"ADD", "UPDATE"}]
    for row, action in zip(app + simulated, actions, strict=True):
        payload(row)
        if (row["place_id"], row["code"]) != (action["expected_place_id"], action["expected_code"]):
            raise InvalidData("Places candidate targets disagree with the preview.")
    summary = summary_for(mode, preview, len(app), len(simulated))
    if summary != read_json(bundle / "summary.json"):
        raise InvalidData("Places handoff summary disagrees with verified CSV rows.")
    return manifest, summary


def run_handoff(root, config, args):
    importer = contract(config)
    simulation = args.action == "simulate"
    if simulation:
        if args.source or not args.simulation_csv or args.ward_bundle:
            raise InvalidData("Simulation requires its pinned synthetic CSV. App sources and ward bundles are excluded.")
        values = simulation_candidates(args)
    else:
        if not args.ward_bundle or args.simulation_csv:
            raise InvalidData("A handoff requires a verified --ward-bundle.")
        values = ward_candidates(root, config, args)
    ulb, ward, pins, candidates, blocked, source, approval, provenance = values
    city, boundary, inventory, mappings = city_inputs(args, ulb, simulation)
    preview, accepted = plan(candidates, blocked, city, boundary, inventory, mappings, ward)
    mode = ("SIMULATION_ONLY" if simulation else "WITHHELD" if pins["ward_scope"] != "OFFICIAL"
            or pins["ward_outcome"] != "COMPLETE" else "SCHEMA_ONLY" if inventory is None
            else "ACTIONABLE_PREVIEW" if accepted else "WITHHELD")
    app = [] if simulation else accepted
    simulated = accepted if simulation else []
    summary = summary_for(mode, preview, len(app), len(simulated))
    pins.update(mode=mode, ulb=ulb, ward=ward, importer=importer, city_id=city.get("city_id", ""),
                city_revision=city.get("revision", ""), city_approval=city.get("approval_id", ""),
                city_sha256=digest(args.city) if city else "", inventory_sha256=city["inventory_sha256"] if inventory is not None else "",
                mapping_sha256=digest(args.mapping) if args.mapping else "", source_id=args.source or "",
                source_approval=approval, field_policies_sha256=digest(config / "field_policies.csv"),
                source_profiles_sha256=digest(config / "places_sources.csv"),
                category_map_sha256=digest(config / "places_categories.csv"), provenance=provenance)
    area = root / "output" / "places_handoffs"
    with ward_lock(area / ".handoff.lock"):
        from fixture import quarantine_pending
        quarantine_pending(root, area, "places-handoff")
        with TemporaryDirectory(prefix=".pending-", dir=area) as pending:
            stage = Path(pending)
            write_csv(stage / "app_import_candidate.csv", APP_CSV, app)
            write_csv(stage / "simulation_candidates.csv", APP_CSV, simulated)
            write_csv(stage / "import_preview.csv", REPORT, preview)
            write_json(stage / "summary.json", summary)
            write_json(stage / "source.json", source)
            files = {name: manifest_file(stage / name, csv_file=schema is not None) for name, schema in FILES.items()}
            revision = fingerprint([pins, files])
            write_json(stage / "manifest.json", {"kind": "places-handoff", "schema": 1, "revision": revision,
                                                  "evidence": pins, "files": files})
            verify_handoff(stage, expected=revision)
            target = area / revision
            if target.exists():
                verify_handoff(target)
            else:
                stage.rename(target)
    return {"outcome": "PREVIEW_ONLY", "bundle": str(target), "revision": revision, **summary}
