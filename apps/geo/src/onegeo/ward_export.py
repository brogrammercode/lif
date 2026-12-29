"""Final ward quality gate and reproducible, immutable CSV/GeoJSON export."""

import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from shapely.geometry import mapping

from boundary import geometry_report
from boundary_policy import SourceBlocked
from fixture import MASTER_FIELDS
from identity_input import POLICY
from identity_state import read_revision
from location_evidence import ACTUAL_ROLES
from quality_audit import GAPS, SEARCH_RECORDS, completion, profile, read_search
from source_policy import authorize
from spatial_rules import coordinate
from spatial_state import make_row, read_scope, strict_shape, verify as verify_spatial
from storage import (InvalidData, atomic_json, digest, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)
from survey_queue import CASE
from survey_state import field_policy, sample, verify as verify_survey
from ward_state import fingerprint


VERSION = "ward-output-v2"
SUBSETS = ("poi_catalogue", "import_ready", "verified", "unresolved", "coordinate_conflicts", "outside_boundary")
DETAIL = ("entity_uuid", "geometry_id", "geometry_type", "coordinate_role", "coordinate_observation_id",
          "coordinate_accuracy_m", "boundary_revision", "identity_status", "lifecycle", "source_observation_refs",
          "category_evidence", "duplicate_status", "conflict_status", "quantity_basis", "ward_topology", "ward_status",
          "point_reference", "official_owner", "catalogue_import_ready", "pickup_ready", "access_point_id",
          "access_latitude", "access_longitude", "quality_reasons", "taxonomy_version", "policy_version")
ACTUAL = ACTUAL_ROLES | {"FIELD_ESTABLISHMENT_POINT"}
NUMBER_COLUMNS = {"latitude", "longitude", "survey_anchor_latitude", "survey_anchor_longitude"}


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def spreadsheet(rows):
    return [{key: ("'" + val if key not in NUMBER_COLUMNS and (
        val.startswith(("\t", "\r", "\n")) or val.lstrip().startswith(("=", "+", "-", "@"))) else val)
             for key, val in row.items()} for row in rows]


def permitted(config, source, fixture, *, canonical=False):
    if fixture:
        return {} if canonical else {"attribution": "Synthetic fixture", "evidence_url": "", "revision": "fixture"}
    try:
        return authorize(source, POLICY.get(source, "supplemental"), "export", config=config,
                         purpose="canonical" if canonical else "reference")
    except SourceBlocked:
        return {}


def survey_evidence(bundle, path, config, spec):
    if bundle is None:
        if spec["pins"]["survey_decisions"]:
            raise InvalidData("Applied spatial evidence requires its matching survey revision.")
        return {}, {}, {}, "", {"outcome": "UNMEASURED", "count": 0}
    manifest, tables = verify_survey(bundle)
    source = manifest["contract"]
    if manifest["kind"] != "survey-revision" or local_path(Path(source["current_spatial"])) != path:
        raise InvalidData("The survey revision is for another spatial snapshot.")
    cases = defaultdict(list)
    for row in tables["cases.csv"]:
        cases[row["entity_id"]].append(row)
    applied = {row["observation_id"]: row for row in tables["observations.csv"]
               if row["result"] == "APPLIED" and not row["sample_of"]}
    policy = field_policy(config, (spec["ulb"], spec["ward"]), required=bool(applied)) if applied else {}
    if spec["pins"]["survey_decisions"]:
        records = [dict(row, catalogue_policy=policy["catalogue_allowed"], pickup_policy=policy["pickup_allowed"])
                   for row in applied.values()]
        if spec["pins"]["survey_decisions"] != fingerprint([policy, records]):
            raise InvalidData("Applied survey observations differ from the spatial decision pin.")
    measured = sample(tables, policy, spec["options"]["fixture"])
    measured.pop("observations", None)
    return cases, applied, policy, digest(bundle / "manifest.json"), measured


def schemas(ward):
    prefix = f"ward_{safe_id(ward)}"
    return {**{f"{prefix}_{key}.csv": MASTER_FIELDS for key in (*SUBSETS, "spreadsheet")},
            f"{prefix}_survey_queue.csv": CASE, f"{prefix}_evidence.csv": DETAIL, f"{prefix}_gaps.csv": GAPS,
            f"{prefix}_search_records.csv": SEARCH_RECORDS,
            f"{prefix}.geojson": None, f"{prefix}_features.geojson": None, f"{prefix}_coverage.geojson": None,
            f"{prefix}_summary.json": None, f"{prefix}_entities.json": None,
            f"{prefix}_quality_report.md": None, "checksums.sha256": None}


def classification(row, has_point):
    if row["spatial_class"] == "NON_POINT":
        return "NON_POINT"
    if "CONFLICT" in row["ward_status"] or row["assigned_reason"] in {"COORDINATE_CONFLICT", "IDENTITY_AMBIGUOUS"}:
        return "CONFLICT"
    if row["topology"] == "OUTSIDE":
        return "OUTSIDE"
    if has_point and row["ward_status"] == "INSIDE" and not row["distance_band"]:
        return "ACTUAL_INSIDE"
    if has_point:
        return "ACTUAL_REVIEW"
    return "REFERENCE_ONLY" if row["point_reference"] else "MISSING"


def collect(root, config, path, survey, profile_id, search_plan, *, resume=False, offline=False, progress=None):
    spatial, tables = verify_spatial(path, config, root)
    spec = spatial["contract"]
    scope = read_scope(root, config, spec["ulb"], spec["ward"], spec["options"])
    fixture = spec["options"]["fixture"]
    identity, origin = read_revision(Path(spec["identity_bundle"]), config)
    ic = identity["contract"]
    cases, applied, field, survey_pin, measurement = survey_evidence(survey, path, config, spec)
    if search_plan and ic.get("search_plan") and search_plan != ic["search_plan"]:
        raise InvalidData("The selected search plan differs from identity recovery evidence.")
    search, gaps, scan_records, coverage, coverage_shapes, recovery = read_search(
        root, config, search_plan or ic.get("search_plan"), spec, profile_id, resume=resume, offline=offline, progress=progress)
    source_rows = {row["observation_id"]: row for row in origin["observations.csv"]}
    members, aliases, allowed_features, access, labels = (defaultdict(list) for _ in range(5))
    types = {row["observation_id"]: row for row in origin["type_review.csv"]}
    for row in origin["members.csv"]:
        members[row["entity_id"]].append(row["observation_id"])
    for row in origin["aliases.csv"]:
        if row["kind"] == "OBSERVED_ALIAS":
            aliases[row["entity_id"]].append(row)
    for row in tables["non_point.csv"]:
        if permitted(config, row["source_id"], fixture):
            allowed_features[row["entity_id"]].append(row)
    for row in tables["access_points.csv"]:
        access[row["entity_id"]].append(row)
    assignments = {row["entity_id"]: row for row in tables["ward_assignments.csv"]}
    master, details, features, survey_queue, withheld = [], [], [], [], 0
    subjects = {row["entity_id"] for row in origin["entities.csv"]}
    if (set(assignments) != subjects or set(cases) - subjects
            or len(tables["ward_assignments.csv"]) != len(subjects)):
        raise InvalidData("The spatial, identity and survey catalogues do not reconcile.")
    for row in sorted(origin["entities.csv"], key=lambda item: item["entity_id"]):
        key = row["entity_id"]
        status = assignments[key]
        name = source_rows[row["name_evidence"]]
        visible = {obs_id for obs_id in members[key] if source_rows[obs_id]["visibility"] == "PUBLIC"
                   and permitted(config, source_rows[obs_id]["source_id"], fixture)}
        if name["observation_id"] not in visible:
            withheld += 1
            continue
        name_policy = permitted(config, name["source_id"], fixture)
        actual = status["evidence_id"]
        field_row = applied.get(actual)
        allowed_field = bool(field_row and field_row["entity_id"] == key and field_row["reviewer"])
        original = source_rows.get(actual)
        point = None
        blockers = {flag for flag in status["gate_reasons"].split("|") if flag}
        if (status["longitude"] and status["latitude"] and status["coordinate_role"] in ACTUAL
                and (allowed_field or actual in visible) and scope.boundary):
            point = coordinate(status["original_x"], status["original_y"], status["original_crs"], status["original_axes"])
            if point != coordinate(status["longitude"], status["latitude"], "EPSG:4326", "LON_LAT"):
                raise InvalidData("Normalized spatial point disagrees with the original coordinate.")
            if allowed_field:
                evidence = coordinate(field_row["longitude"], field_row["latitude"], field_row["crs"], field_row["axes"])
            else:
                evidence = coordinate(original["longitude"], original["latitude"], original["crs"], "LON_LAT")
            if point != evidence or (allowed_field and field_row["role"] != "ESTABLISHMENT") or (
                    not allowed_field and (original["coordinate_role"] != status["coordinate_role"] or row["point_evidence"] != actual)):
                raise InvalidData("Actual-coordinate role or evidence provenance disagrees with the spatial revision.")
            report = scope.point(*point, status["source_declared_ward"])
            if (report["status"], report["owner"]) != (status["ward_status"], status["computed_owner"]):
                raise InvalidData("Point membership changed before export.")
        else:
            blockers.add("COORDINATE_EVIDENCE")
        if not (field.get("catalogue_allowed") if allowed_field else original and permitted(
                config, original["source_id"], fixture, canonical=True)):
            blockers.add("POINT_CATALOGUE_POLICY")
        required = {row[column] for column in ("name_evidence", "category_evidence", "address_evidence") if row[column]}
        if any(obs not in visible or not permitted(config, source_rows[obs]["source_id"], fixture, canonical=True)
               for obs in required):
            blockers.add("FIELD_CATALOGUE_POLICY")
        if not row["category_evidence"] or status["category"] == "UNKNOWN":
            blockers.add("CATEGORY_EVIDENCE")
        if status["identity_status"] != "IDENTITY_RESOLVED" or row["location_status"] == "IDENTITY_AMBIGUOUS":
            blockers.add("IDENTITY")
        if status["lifecycle"] != "OPEN":
            blockers.add("LIFECYCLE")
        if not point or status["ward_status"] != "INSIDE" or status["distance_band"] or scope.authority != "OFFICIAL":
            blockers.add("TARGET_INTERIOR")
        valid = not (blockers - {"ACCESS_UNVERIFIED"}) and status["catalogue_import_ready"] == "YES"
        pickup = next((item for item in access[key] if item["state"] == "PICKUP_EVIDENCE_VERIFIED"
                       and item["observation_id"] in applied and applied[item["observation_id"]]["entity_id"] == key
                       and field.get("pickup_allowed") and item["reviewer"]), None)
        hints = sorted(cases.get(key, []), key=lambda item: (-int(item["priority"]), item["case_id"]))
        hint = {} if valid else next((item for item in hints if item["state"] in {"PENDING", "ASSIGNED", "SUBMITTED", "DEFERRED"}), {})
        survey_queue.extend(item for item in hints if item["state"] in {"PENDING", "ASSIGNED", "SUBMITTED", "DEFERRED"})
        distribution = classification(status, point is not None)
        labels[distribution].append(key)
        accepted_aliases = sorted({item["value"] for item in aliases[key] if item["observation_id"] in visible
                                  and (not valid or permitted(config, source_rows[item["observation_id"]]["source_id"],
                                                              fixture, canonical=True))})
        langs = [source_rows[item]["name"] for item in sorted(visible)
                 if any("\u0900" <= char <= "\u097f" for char in source_rows[item]["name"])
                 and (not valid or permitted(config, source_rows[item]["source_id"], fixture, canonical=True))]
        langs.extend(value for value in accepted_aliases if any("\u0900" <= char <= "\u097f" for char in value))
        type_labels = json.loads(types.get(row["category_evidence"], {}).get("labels", "[]"))
        subcategory = next((item["subcategory"] for item in type_labels if item["category"] == status["category"]), "")
        geom = allowed_features[key]
        kinds = {item["geometry_type"] for item in geom}
        feature_type = ("LINES" if kinds & {"LineString", "MultiLineString"} else "POLYGON" if kinds else
                        "POINT" if point else "REFERENCE" if status["point_reference"] else "UNKNOWN")
        reason = "|".join(sorted(blockers))
        published_source = status["source_id"] if point else name["source_id"]
        master.append(make_row(MASTER_FIELDS, poi_id=key, ulb_code=spec["ulb"], target_ward_no=spec["ward"],
            name=row["name"], name_hi=langs[0] if langs else "", aliases=json_text(accepted_aliases),
            category=status["category"] if row["category_evidence"] in visible or allowed_field else "UNKNOWN",
            subcategory=subcategory if row["category_evidence"] in visible else "",
            feature_type=feature_type,
            latitude=point[1] if point else "", longitude=point[0] if point else "",
            coordinate_source=published_source if point else "", ward_status=status["ward_status"],
            field_verification="REVIEWED_OBSERVATION" if allowed_field and not fixture else "UNMEASURED",
            address=row["address"] if row["address_evidence"] in visible else "",
            source=name_policy["attribution"], source_id=f"{name['source_id']}:{name['source_record_id']}",
            source_record_date=name["observed_on"],
            remarks=reason, import_ready=valid, survey_anchor_name=hint.get("anchor_name"),
            survey_anchor_latitude=hint.get("anchor_latitude"), survey_anchor_longitude=hint.get("anchor_longitude"),
            survey_anchor_type=hint.get("anchor_kind"), survey_anchor_ward_status=hint.get("anchor_membership"),
            survey_next_action=hint.get("instruction")))
        details.append(make_row(DETAIL, entity_uuid=key, geometry_id="|".join(item["geometry_id"] for item in geom),
            geometry_type="|".join(item["geometry_type"] for item in geom) or ("Point" if point else ""),
            coordinate_role=status["coordinate_role"] if point else "", coordinate_observation_id=actual if point else "",
            coordinate_accuracy_m=status["original_accuracy_m"] if point else "", boundary_revision=spec["pins"]["boundary"],
            identity_status=status["identity_status"], lifecycle=status["lifecycle"],
            source_observation_refs=json_text(sorted(visible)), category_evidence=row["category_evidence"] if row["category_evidence"] in visible else "",
            duplicate_status="REVIEW" if status["identity_status"] != "IDENTITY_RESOLVED" else "CANONICAL",
            conflict_status=distribution if distribution == "CONFLICT" else "", quantity_basis=distribution,
            ward_topology=status["topology"], ward_status=status["ward_status"], point_reference=status["point_reference"],
            official_owner=status["computed_owner"] if scope.authority == "OFFICIAL" else "",
            catalogue_import_ready=valid, pickup_ready=bool(valid and pickup and status["pickup_ready"] == "YES"),
            access_point_id=pickup["access_id"] if valid and pickup else "",
            access_latitude=pickup["observed_latitude"] if valid and pickup else "",
            access_longitude=pickup["observed_longitude"] if valid and pickup else "", quality_reasons=reason,
            taxonomy_version=ic["taxonomy_revision"], policy_version=spec["pins"]["policy"]))
        if point:
            features.append({"type": "Feature", "id": key, "geometry": {"type": "Point", "coordinates": list(point)},
                             "properties": {"entity_uuid": key, "role": status["coordinate_role"], "source_id": published_source}})
    licensed_geometry = {item["geometry_id"]: item for rows in allowed_features.values() for item in rows}
    published_ids = {row["poi_id"] for row in master}
    for feature in read_json(path / "non_point.geojson")["features"]:
        if feature["id"] in licensed_geometry and licensed_geometry[feature["id"]]["entity_id"] in published_ids:
            item = licensed_geometry[feature["id"]]
            rights = permitted(config, item["source_id"], fixture)
            features.append(dict(feature, properties={**feature["properties"], "source_id": item["source_id"],
                "attribution": rights["attribution"], "policy_revision": rights["revision"], "evidence": item["evidence"]}))
    rule = profile(config, profile_id)
    total_points = len(master) - len(labels["NON_POINT"])
    outcome = completion(rule, spec["authority"], search, gaps, coverage, total_points,
                         total_points - len(labels["ACTUAL_INSIDE"]) - len(labels["OUTSIDE"]))
    identity_keys = {(row["source_id"], row["source_record_id"]) for row in source_rows.values()}
    pending_identity = sorted({(row["source_id"], row["external_id"]) for row in scan_records
                               if (row["source_id"], row["external_id"]) not in identity_keys}) if not fixture else []
    if pending_identity:
        outcome["required_gaps"].append("DISCOVERY_OBSERVATIONS_PENDING_IDENTITY")
        outcome["state"] = "PARTIAL_WITH_GAPS"
    summary = {"profile": profile_id, "scope": spec["authority"], "physical_accuracy": measurement["outcome"],
               "independent_comparison": measurement,
               "master_rows": len(master), "identity_entities": len(subjects), "policy_withheld": withheld,
               "quantity_basis": {key: len(value) for key, value in sorted(labels.items())},
               "point_references": dict(Counter(item["point_reference"] for item in details if item["point_reference"])),
               "category_counts": dict(Counter(item["category"] for item in master)),
               "import_ready": sum(row["import_ready"] == "YES" for row in master),
               "pickup_ready": sum(row["pickup_ready"] == "YES" for row in details),
               "coverage": coverage, "completion": outcome, "completion_policy": rule,
               "source_execution": {source: dict(Counter(row["status"] for row in gaps if row["source_id"] == source))
                                    for source in sorted({row["source_id"] for row in gaps})},
               "search_record_rows": len(scan_records),
               "discovery_records_pending_identity": len(pending_identity) if not fixture else None}
    if withheld:
        outcome["required_gaps"].append("POLICY_WITHHELD_RECORDS")
        outcome["state"] = "PARTIAL_WITH_GAPS"
    boundary = []
    if scope.boundary:
        if fixture:
            allowed = True
        else:
            source = read_json(root / "registry" / "boundaries" / spec["ulb"] / spec["ward"] /
                               scope.boundary.revision / "manifest.json")["input"]["source_id"]
            try:
                authorize(source, "geometry", "export", config=config)
                allowed = True
            except SourceBlocked:
                allowed = False
        if allowed:
            boundary.append({"type": "Feature", "id": scope.boundary.revision, "geometry": mapping(scope.boundary.geometry),
                             "properties": {"authority": scope.authority, "ward": spec["ward"]}})
        else:
            outcome["required_gaps"].append("BOUNDARY_EXPORT_POLICY")
            outcome["state"] = "PARTIAL_WITH_GAPS"
            coverage_shapes = []
    if not boundary and any(row["import_ready"] == "YES" for row in master):
        for row in master:
            row["import_ready"] = "NO"
        for row in details:
            row.update(catalogue_import_ready="NO", pickup_ready="NO", access_point_id="", access_latitude="", access_longitude="")
        summary.update(import_ready=0, pickup_ready=0)
    inputs = {"spatial": spatial["revision"], "spatial_manifest": digest(path / "manifest.json"), "spatial_path": str(path),
              "survey_manifest": survey_pin, "identity": identity["revision"], "search": search,
              "survey_path": str(survey) if survey else "", "identity_path": spec["identity_bundle"],
              "boundary": spec["pins"]["boundary"], "source_pins": spec["pins"], "identity_parent": ic["parent"],
              "boundary_geometry_sha256": geometry_report(scope.boundary.geometry)["geometry_sha256"] if scope.boundary else "",
              "identity_inputs_sha256": ic["input_sha256"],
              "observation_sources": sorted({row["source_id"] for row in source_rows.values()}),
              "taxonomy": ic["taxonomy_revision"], "matching_rule": ic.get("rule_revision", ic["rule"]),
              "quality_config": digest(config / "quality_profiles.json")}
    return spec, inputs, master, details, survey_queue, gaps, scan_records, summary, boundary, features, coverage_shapes, recovery


def structured(master, detail):
    return [{"entity_uuid": row["poi_id"], "name": row["name"],
             "actual_location": ({"longitude": float(row["longitude"]), "latitude": float(row["latitude"])}
                                 if row["latitude"] else None),
             "survey_anchor": ({"longitude": float(row["survey_anchor_longitude"]), "latitude": float(row["survey_anchor_latitude"])}
                               if row["survey_anchor_latitude"] else None),
             "evidence": info} for row, info in zip(master, detail, strict=True)]


def verify(bundle, *, expected=None):
    bundle = local_path(bundle)
    header = read_json(bundle / "manifest.json")
    contract = header["contract"]
    ward = contract["ward"]
    fields = schemas(ward)
    if contract["version"] == "ward-output-v1":
        fields.pop(f"ward_{ward}_entities.json")
        fields.pop(f"ward_{ward}_search_records.csv")
        fields[f"ward_{ward}_gaps.csv"] = tuple(name for name in GAPS[:10] if name != "is_leaf")
    elif contract["version"] != VERSION:
        raise InvalidData("Unsupported ward export schema version.")
    manifest = verify_directory(bundle, fields, "ward-quality-export")
    identity = fingerprint([contract, manifest["files"], manifest["created_at"]])
    if identity != (expected or bundle.name) or manifest["revision"] != identity:
        raise InvalidData("Ward export manifest or revision identity differs from its contents.")
    metadata = {name: {"schema": contract["version"], "role": name.removeprefix(f"ward_{ward}_").rsplit(".", 1)[0],
                      **record} for name, record in manifest["files"].items()}
    if manifest["file_roles"] != metadata:
        raise InvalidData("Ward export file roles or schemas changed.")
    checks = bundle / "checksums.sha256"
    if checks.read_text(encoding="utf-8").splitlines() != [
            f"{manifest['files'][name]['sha256']}  {name}" for name in sorted(fields) if name != checks.name]:
        raise InvalidData("Checksum list differs from the manifest.")
    prefix = f"ward_{ward}"
    master = read_csv(bundle / f"{prefix}_poi_catalogue.csv", MASTER_FIELDS)
    detail = read_csv(bundle / f"{prefix}_evidence.csv", DETAIL)
    summary = read_json(bundle / f"{prefix}_summary.json")
    entries = {row["poi_id"]: row for row in master}
    evidence = {row["entity_uuid"]: row for row in detail}
    if (len(entries) != len(master) or len(evidence) != len(detail) or tuple(entries) != tuple(evidence)
            or sorted(entries) != list(entries) or len(master) != summary["master_rows"]
            or len(master) + summary["policy_withheld"] != summary["identity_entities"]):
        raise InvalidData("Master, evidence and source entity counts do not reconcile.")
    for key, row in entries.items():
        info = evidence[key]
        if (row["target_ward_no"] != ward or row["ulb_code"] != contract["ulb"]
                or row["import_ready"] != info["catalogue_import_ready"]
                or row["import_ready"] not in {"YES", "NO"}
                or info["pickup_ready"] == "YES" and row["import_ready"] != "YES"):
            raise InvalidData("Export row scopes or quality states do not reconcile.")
        for x, y in (("longitude", "latitude"), ("survey_anchor_longitude", "survey_anchor_latitude")):
            if bool(row[x]) != bool(row[y]):
                raise InvalidData("Publish complete coordinate pairs or leave both values blank.")
            if row[x]:
                coordinate(row[x], row[y], "EPSG:4326", "LON_LAT")
        if bool(row["latitude"]) != bool(info["coordinate_observation_id"]) or (
                row["import_ready"] == "YES" and (info["quantity_basis"] != "ACTUAL_INSIDE"
                                                or row["survey_anchor_latitude"] or contract["scope"] != "OFFICIAL")):
            raise InvalidData("Missing point lineage or ineligible catalogue membership.")
        aliases = json.loads(row["aliases"])
        if not isinstance(aliases, list) or any(not isinstance(item, str) for item in aliases):
            raise InvalidData("Aliases require a reversible JSON array of strings.")
    expected_subsets = subsets(master, detail)
    for name, rows in expected_subsets.items():
        if rows != read_csv(bundle / f"{prefix}_{name}.csv", MASTER_FIELDS):
            raise InvalidData("A subset differs from its recorded evidence and quality decision.")
    if (len(expected_subsets["import_ready"]) != summary["import_ready"]
            or sum(row["pickup_ready"] == "YES" for row in detail) != summary["pickup_ready"]
            or read_csv(bundle / f"{prefix}_spreadsheet.csv", MASTER_FIELDS) != spreadsheet(master)):
        raise InvalidData("Readiness totals or spreadsheet results differ from the master.")
    if f"{prefix}_entities.json" in fields and structured(master, detail) != read_json(bundle / f"{prefix}_entities.json"):
        raise InvalidData("Structured entity coordinates or nulls differ from the master.")
    if f"{prefix}_search_records.csv" in fields:
        search_records = read_csv(bundle / f"{prefix}_search_records.csv", SEARCH_RECORDS)
        tasks = read_csv(bundle / f"{prefix}_gaps.csv", GAPS)
        if (summary["search_record_rows"] != len(search_records) or len({row["task_id"] for row in tasks}) != len(tasks)
                or summary["completion"]["task_counts"] != dict(Counter(row["status"] for row in tasks))
                or len({tuple(row.values()) for row in search_records}) != len(search_records)):
            raise InvalidData("Task and source record counts differ from the quality summary.")
    for name in (prefix, f"{prefix}_features", f"{prefix}_coverage"):
        geo = read_json(bundle / f"{name}.geojson")
        seen = set()
        if geo["type"] != "FeatureCollection":
            raise InvalidData("Output geometry requires GeoJSON FeatureCollection.")
        for item in geo["features"]:
            if item["id"] in seen or item["type"] != "Feature":
                raise InvalidData("Output geometry has duplicate or invalid feature entries.")
            seen.add(item["id"])
            strict_shape(item["geometry"], {"Point", "LineString", "MultiLineString", "Polygon", "MultiPolygon"})
            if item["geometry"]["type"] == "Point" and name.endswith("_features"):
                row = entries.get(item["id"])
                if not row or list(coordinate(row["longitude"], row["latitude"], "EPSG:4326", "LON_LAT")) != item["geometry"]["coordinates"]:
                    raise InvalidData("Point geometry does not match an actual catalogue coordinate.")
    survey = read_csv(bundle / f"{prefix}_survey_queue.csv", CASE)
    if len({row["case_id"] for row in survey}) != len(survey) or any(
            row["entity_id"] not in entries or row["ulb"] != contract["ulb"] or row["ward"] != ward for row in survey):
        raise InvalidData("Survey queue has duplicate cases or dangling entities.")
    return manifest, master, detail, summary


def subsets(master, details):
    classified = {row["entity_uuid"]: row["quantity_basis"] for row in details}
    return {"import_ready": [row for row in master if row["import_ready"] == "YES"],
            "verified": [row for row in master if classified[row["poi_id"]] == "ACTUAL_INSIDE"],
            "unresolved": [row for row in master if classified[row["poi_id"]] in
                           {"MISSING", "REFERENCE_ONLY", "CONFLICT", "ACTUAL_REVIEW"}],
            "coordinate_conflicts": [row for row in master if classified[row["poi_id"]] == "CONFLICT"],
            "outside_boundary": [row for row in master if classified[row["poi_id"]] == "OUTSIDE"]}


def text_file(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def publish(root, config, path, survey, profile_id, search_plan, *, write=False, resume=False, offline=False,
            progress=None, engine=None, hook=None):
    spec, inputs, master, details, queue, gaps, scan_records, summary, boundary, features, coverage, recovery = collect(
        root, config, path, survey, profile_id, search_plan, resume=resume, offline=offline, progress=progress)
    result = {"outcome": summary["completion"]["state"], "summary": summary, "recovery": recovery}
    if not write:
        return result
    ward = spec["ward"]
    prefix = f"ward_{ward}"
    area = root / "output" / spec["ulb"] / ward / "quality"
    with ward_lock(area / ".export.lock"):
        folder = area / "revisions"
        index = area / "runs"
        index.mkdir(parents=True, exist_ok=True)
        latest = area / "LATEST_ELIGIBLE.json"
        selection = area / "LATEST_DIAGNOSTIC.json"
        selected = read_json(selection)["revision"] if selection.is_file() else ""
        contract = {"version": VERSION, "ulb": spec["ulb"], "ward": ward, "scope": spec["authority"],
                    "profile": profile_id, "engine": engine or {}, "inputs": inputs,
                    "aliases_encoding": "JSON array in one RFC 4180 field"}
        run_id = fingerprint(contract)
        receipt = index / f"{run_id}.json"
        if receipt.is_file():
            key = safe_id(read_json(receipt)["revision"])
            manifest, _, _, recorded = verify(folder / key)
            if manifest["contract"]["run_id"] != run_id or recorded != summary:
                raise InvalidData("Existing run index differs from the recomputed export.")
        else:
            from fixture import quarantine_pending
            quarantine_pending(root, folder, "quality-export")
            intent_path = index / f"{run_id}.intent.json"
            if not intent_path.is_file():
                atomic_json(intent_path, {"parent": selected, "created_at": datetime.now(timezone.utc).isoformat()})
            intent = read_json(intent_path)
            parent = intent["parent"]
            if parent:
                verify(folder / safe_id(parent))
            contract.update(run_id=run_id, parent=parent)
            filename_contract = schemas(ward)
            provisional = folder / f"commit-{run_id}"
            committed = bool(intent.get("revision") and (folder / safe_id(intent["revision"])).is_dir())
            if committed:
                key = safe_id(intent["revision"])
                saved, _, _, _ = verify(folder / key)
                if saved["contract"] != contract:
                    raise InvalidData("Committed export differs from its prepared run.")
            elif provisional.exists():
                # This path is used only at the commit boundary before the content ID is known.
                pending_manifest = read_json(provisional / "manifest.json")
                key = safe_id(pending_manifest["revision"])
                verify(provisional, expected=key)
                if pending_manifest["contract"] != contract:
                    raise InvalidData("Prepared export differs from the current run.")
            else:
                with staged_directory(provisional) as stage:
                    csvs = {"poi_catalogue": master, **subsets(master, details), "spreadsheet": spreadsheet(master),
                            "survey_queue": queue, "evidence": details, "gaps": gaps, "search_records": scan_records}
                    for name, rows in csvs.items():
                        filename = f"{prefix}_{name}.csv"
                        write_csv(stage / filename, filename_contract[filename], rows)
                    for name, rows in ((prefix, boundary), (f"{prefix}_features", features), (f"{prefix}_coverage", coverage)):
                        write_json(stage / f"{name}.geojson", {"type": "FeatureCollection", "features": rows})
                    write_json(stage / f"{prefix}_summary.json", summary)
                    write_json(stage / f"{prefix}_entities.json", structured(master, details))
                    counters = "\n".join(f"- {key.replace('_', ' ').title()} — {count}"
                                         for key, count in summary["quantity_basis"].items())
                    reasons = "\n".join(f"- {reason}" for reason in summary["completion"]["required_gaps"]) or "- None"
                    text_file(stage / f"{prefix}_quality_report.md",
                              f"# Ward {ward} quality report\n\n{spec['authority']} · {result['outcome']}\n\n"
                              f"{len(master)} catalogue rows, {summary['import_ready']} import-ready and {summary['pickup_ready']} "
                              f"pickup-ready. Independent comparison status is {summary['physical_accuracy']}.\n\n{counters}\n\n"
                              f"## Required gaps\n\n{reasons}\n\n"
                              "Subsets share master IDs. Coordinate conflicts also appear in unresolved. "
                              "Source and leaf tasks are listed in the gap ledger.\n")
                    files = {name: manifest_file(stage / name, csv_file=schema is not None)
                             for name, schema in filename_contract.items() if name != "checksums.sha256"}
                    text_file(stage / "checksums.sha256", "".join(f"{files[name]['sha256']}  {name}\n" for name in sorted(files)))
                    files["checksums.sha256"] = manifest_file(stage / "checksums.sha256")
                    created = intent["created_at"]
                    key = fingerprint([contract, files, created])
                    file_roles = {name: {"schema": VERSION, "role": name.removeprefix(f"{prefix}_").rsplit(".", 1)[0], **info}
                                  for name, info in files.items()}
                    write_json(stage / "manifest.json", {"kind": "ward-quality-export", "schema": 1,
                        "revision": key, "contract": contract, "created_at": created, "files": files, "file_roles": file_roles})
                    verify(stage, expected=key)
                    atomic_json(intent_path, {**intent, "revision": key})
                    if hook:
                        hook("validated")
            if not committed:
                provisional.rename(folder / key)
                if hook:
                    hook("committed")
            atomic_json(receipt, {"revision": key})
        target = folder / key
        verified, _, _, _ = verify(target)
        if hook:
            hook("before_pointer")
        if selected in {verified["contract"]["parent"], key}:
            if result["outcome"] == "COMPLETE" and spec["authority"] == "OFFICIAL":
                atomic_json(latest, {"revision": key, "run_id": run_id})
            atomic_json(selection, {"revision": key, "run_id": run_id, "outcome": result["outcome"]})
    return result | {"run_id": run_id, "revision": key, "bundle": str(target)}


def record_changes(before, after, former, current):
    changes = []
    if before["name"] != after["name"]:
        changes.append("RENAMED")
    if (before["latitude"], before["longitude"]) != (after["latitude"], after["longitude"]):
        changes.append("MOVED" if before["latitude"] and after["latitude"] else "COORDINATE_EVIDENCE_CHANGED")
    if former["lifecycle"] != current["lifecycle"]:
        life = current["lifecycle"]
        changes.append(life if life in {"CLOSED", "RETIRED", "NOT_OBSERVED", "TEMPORARILY_CLOSED"} else "LIFECYCLE_CHANGED")
    ward_fields = ("boundary_revision", "official_owner", "ward_status")
    if any(former[key] != current[key] for key in ward_fields):
        changes.append("BOUNDARY_DECISION_CHANGED")
    if any(former[key] != current[key] for key in ("catalogue_import_ready", "pickup_ready")):
        changes.append("READINESS_CHANGED")
    return changes


def compare(before, after):
    old_manifest, old, old_detail, _ = verify(before)
    new_manifest, new, new_detail, summary = verify(after)
    old_scope, new_scope = old_manifest["contract"], new_manifest["contract"]
    if any(old_scope[key] != new_scope[key] for key in ("ulb", "ward", "scope")):
        raise InvalidData("Compare exports from the same jurisdiction, ward and evidence class.")
    old_map, new_map = ({row["poi_id"]: row for row in rows} for rows in (old, new))
    former, current = ({row["entity_uuid"]: row for row in rows} for rows in (old_detail, new_detail))
    result = []
    for key in sorted(old_map.keys() | new_map.keys()):
        if key not in old_map:
            changes = ["ADDED"]
        elif key not in new_map:
            changes = ["ABSENT_IN_NEW_SNAPSHOT"]
        else:
            changes = record_changes(old_map[key], new_map[key], former[key], current[key])
        if changes:
            result.append({"entity_uuid": key, "changes": changes})
    return {"outcome": "COMPARED", "before": old_manifest["revision"], "after": new_manifest["revision"],
            "after_completion": summary["completion"]["state"], "changes": result}
