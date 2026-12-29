"""Versioned spatial, access and output-readiness evidence from identity revisions."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from shapely.geometry import shape

from boundary import geometry_report, parse_boundary, read_boundary
from boundary_analysis import registered_geometry
from boundary_policy import SourceBlocked
from identity_input import POLICY, policy_for as identity_policy
from identity_state import read_revision as identity_read
from locality_graph import FEATURES, verify_graph
from location_evidence import distance
from overture_candidates import verify_overture
from reference_checks import verify_references
from source_policy import authorize
from spatial_rules import Scope, Ward, coordinate, snap_access
from spatial_rules import readiness
from storage import (InvalidData, digest, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)
from ward_state import fingerprint


ASSIGN = ("entity_id", "name", "category", "locality", "lifecycle", "identity_status", "source_id", "evidence_id",
          "original_x", "original_y", "original_crs", "original_axes", "original_accuracy_m",
          "latitude", "longitude", "coordinate_role", "source_declared_ward", "target_ward", "boundary_revision",
          "topology", "ward_status", "distance_to_border_m", "distance_band", "computed_owner",
          "neighbour_ward", "neighbour_revision", "assigned_reason", "point_reference", "spatial_class",
          "catalogue_import_ready", "pickup_ready", "gate_reasons")
ACCESS = ("access_id", "entity_id", "observation_id", "role", "observed_latitude", "observed_longitude",
          "accuracy_m", "observed_at", "mode", "restriction", "level", "road_id", "road_evidence",
          "snap_latitude", "snap_longitude", "snap_distance_m", "state", "ward_status", "evidence_id", "reviewer")
GEO = ("entity_id", "source_id", "source_record_id", "geometry_id", "geometry_type", "original_crs", "status",
       "intersecting_wards", "evidence")
ROAD = ("road_id", "ulb", "ward", "source_id", "field", "filename", "sha256")
FILES = {"ward_assignments.csv": ASSIGN, "border_outside_review.csv": ASSIGN, "access_points.csv": ACCESS,
         "non_point.csv": GEO, "non_point.geojson": None, "clipped_wards.geojson": None}


def cell(value):
    if value is None:
        return ""
    if value is True:
        return "YES"
    if value is False:
        return "NO"
    return str(value)


def make_row(fields, **values):
    return {key: cell(values.get(key)) for key in fields}


def strict_shape(value, kinds):
    geom = shape(value)
    if (geom.is_empty or not geom.is_valid or geom.has_z or geom.geom_type not in kinds
            or not all(-180 <= geom.bounds[i] <= 180 and -90 <= geom.bounds[i + 1] <= 90 for i in (0, 2))):
        raise InvalidData("Expected valid two-dimensional WGS84 source geometry.")
    return geom


def read_scope(root, config, ulb, ward, options):
    neighbours = []
    fixture = options["fixture"]
    primary = options["boundary"]
    if primary:
        primary_geom = parse_boundary(read_boundary(Path(primary))) if fixture else registered_geometry(
            root, config, ulb, ward, primary)
        primary_revision = geometry_report(primary_geom)["geometry_sha256"] if fixture else primary
        bound = Ward(ward, primary_revision, primary_geom)
    else:
        bound = None
    for code, version in sorted(options["neighbours"].items()):
        if not primary or safe_id(code) == ward or not re.fullmatch(r"[0-9]{1,4}", code):
            raise InvalidData("Neighbour evidence requires a selected target boundary and a different ward.")
        neighbour = parse_boundary(read_boundary(Path(version))) if fixture else registered_geometry(root, config, ulb, code, version)
        neighbours.append(Ward(code, geometry_report(neighbour)["geometry_sha256"] if fixture else version, neighbour))
    authority = "FIXTURE" if fixture else "OFFICIAL" if bound else "REFERENCE_ONLY"
    return Scope(ward, bound, neighbours, band_m=options["band_m"], authority=authority)


def load_roads(root, config, ulb, ward, key):
    if not key:
        return [], ""
    rows = [row for row in read_csv(config / "spatial_road_inputs.csv", ROAD)
            if (row["road_id"], row["ulb"], row["ward"]) == (safe_id(key), ulb, ward)]
    if len(rows) != 1:
        raise SourceBlocked("There is no uniquely approved scoped access-road input.")
    source = rows[0]
    for operation in ("process", "retain", "derive"):
        authorize(source["source_id"], source["field"], operation, config=config)
    authorize(source["source_id"], source["field"], "export", config=config, purpose="reference")
    filename = source["filename"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,80}\.geojson", filename):
        raise InvalidData("Road evidence requires a registered local GeoJSON file.")
    path = local_path(root / "incoming" / "spatial" / filename)
    if path.stat().st_size > 2 * 1024 * 1024 or digest(path) != source["sha256"]:
        raise InvalidData("Road evidence bytes differ from the registered input.")
    geo = read_json(path)
    if geo.get("type") != "FeatureCollection" or "crs" in geo or not isinstance(geo.get("features"), list):
        raise InvalidData("Road evidence requires an explicit WGS84 feature collection.")
    roads = []
    seen = set()
    for item in geo["features"]:
        if len(roads) >= 2000 or item.get("type") != "Feature":
            raise InvalidData("Road input is malformed or above its feature cap.")
        props = item.get("properties", {})
        key = safe_id(props.get("id", ""))
        if key in seen or props.get("access") not in {"PUBLIC", "PRIVATE", "UNKNOWN"} or props.get("motor_vehicle") not in {
                "YES", "NO", "UNKNOWN"} or props.get("barrier") not in {"CLEAR", "PRESENT", "UNKNOWN"} or not re.fullmatch(
                    r"(?:-?[0-9]{1,2})?", props.get("level", "")):
            raise InvalidData("Road input lacks distinct identities or explicit public access and level evidence.")
        seen.add(key)
        roads.append({**{name: props[name] for name in ("id", "access", "motor_vehicle", "barrier", "level")},
                      "geometry": strict_shape(item["geometry"], {"LineString", "MultiLineString"}),
                      "evidence": f"{source['sha256']}:{key}"})
    return roads, source["sha256"]


def load_references(config, options, ulb, ward):
    if not options["references"]:
        return {}, ""
    if options["fixture"] or not options["candidates"]:
        raise InvalidData("Count-only references need their matching licensed candidate bundle.")
    authorize("bihar_ward_layer", "point_count", "export", config=config, purpose="reference")
    identity_policy("overture_places", config)
    source = Path(options["candidates"])
    refs = Path(options["references"])
    origin, candidates = verify_overture(source)
    identity = origin["scope"]["attributes"]
    if (str(identity["ULB_CODE"]), identity["WARD_NO"]) != (ulb, ward):
        raise InvalidData("Reference input is for another ward.")
    return verify_references(refs, source, origin, candidates), digest(refs / "manifest.json")


def graph_shapes(config, options, ulb, ward):
    if not options["graph"]:
        return {}, ""
    bundle = Path(options["graph"])
    verify_graph(bundle, config)
    manifest = read_json(bundle / "manifest.json")
    if (manifest["evidence"]["ulb"], manifest["evidence"]["ward"]) != (ulb, ward):
        raise InvalidData("Graph evidence belongs to another ward.")
    observed = {item["id"]: item["geometry"] for item in read_json(bundle / "geometry.geojson")["features"]}
    result = {(row["source_id"], row["record_id"]): (row["feature_id"], observed[row["feature_id"]])
              for row in read_csv(bundle / "features.csv", FEATURES) if row["feature_id"] in observed}
    return result, digest(bundle / "manifest.json")


def canonical_allowed(source, config):
    try:
        authorize(source, POLICY.get(source, "supplemental"), "export", config=config, purpose="canonical")
    except SourceBlocked:
        return False
    return True


def access_candidate(scope, entity_id, item, roads):
    role = item["role"]
    lon, lat = coordinate(item["longitude"], item["latitude"], item["crs"], item["axes"])
    location = scope.point(lon, lat)
    road = snap_access(scope, lon, lat, item.get("level", ""), roads)
    approved = (scope.authority == "OFFICIAL" and role == "PUBLIC_PICKUP" and item.get("mode") == "DRIVING"
                and item.get("restriction") == "PUBLIC_VEHICLE_VERIFIED" and item.get("reviewer")
                and item.get("accuracy_m") and float(item["accuracy_m"]) <= 15
                and item.get("pickup_policy") is True and location["status"] == "INSIDE"
                and not location["distance_band"] and road["status"] == "ROAD_SNAP_CANDIDATE"
                and road["snap_distance_m"] <= 10)
    state = "PICKUP_EVIDENCE_VERIFIED" if approved else road["status"]
    return make_row(ACCESS, access_id=fingerprint([entity_id, item["observation_id"], role]), entity_id=entity_id,
                    observation_id=item["observation_id"], role=role, observed_longitude=lon, observed_latitude=lat,
                    accuracy_m=item.get("accuracy_m"), observed_at=item.get("observed_at"), mode=item.get("mode"),
                    restriction=item.get("restriction"), level=item.get("level"), road_id=road.get("road_id"),
                    road_evidence=road.get("road_evidence"), snap_longitude=road.get("snap_longitude"),
                    snap_latitude=road.get("snap_latitude"), snap_distance_m=road.get("snap_distance_m"),
                    state=state, ward_status=location["status"], evidence_id=item["evidence_id"], reviewer=item.get("reviewer"))


def evaluate(root, config, identity_path, options, *, survey=(), decision_hash=""):
    identity_manifest, tables = identity_read(identity_path, config)
    identity = identity_manifest["contract"]
    ulb, ward = identity["ulb"], identity["ward"]
    if options["fixture"] is not identity["synthetic"]:
        raise InvalidData("Spatial scope does not match the identity evidence class.")
    scope = read_scope(root, config, ulb, ward, options)
    graph, graph_hash = graph_shapes(config, options, ulb, ward)
    references, reference_hash = load_references(config, options, ulb, ward)
    roads, road_hash = load_roads(root, config, ulb, ward, options["road_id"])
    observations = {row["observation_id"]: row for row in tables["observations.csv"]}
    types = {row["observation_id"]: row["status"] for row in tables["type_review.csv"]}
    members = defaultdict(list)
    for row in tables["members.csv"]:
        members[row["entity_id"]].append(observations[row["observation_id"]])
    observations_by_entity = defaultdict(list)
    for item in survey:
        observations_by_entity[item["entity_id"]].append(item)
    assignments, review, accesses, features, original, clips = [], [], [], [], [], []
    for entity in tables["entities.csv"]:
        key = entity["entity_id"]
        source_rows = members[key]
        name_row = observations[entity["name_evidence"]]
        reference = references.get(name_row["source_record_id"], "")
        target_revision = scope.boundary.revision if scope.boundary else ""
        real_point = observations.get(entity["point_evidence"])
        input_point = None
        normalized = None
        point_evidence, point_source = "", ""
        gated = False
        row_status = dict(entity, taxonomy_review=types.get(entity["category_evidence"], "REVIEW"))
        for observed in source_rows:
            feature = graph.get((observed["source_id"], observed["source_record_id"]))
            if feature is None or feature[1]["type"] not in {"LineString", "MultiLineString", "Polygon", "MultiPolygon"}:
                continue
            feature_id, geometry = feature
            identifier = fingerprint([key, feature_id])
            found = strict_shape(geometry, {"LineString", "MultiLineString", "Polygon", "MultiPolygon"})
            feature_status, cuts = scope.feature(found)
            features.append(make_row(GEO, entity_id=key, source_id=observed["source_id"],
                source_record_id=observed["source_record_id"], geometry_id=identifier,
                geometry_type=geometry["type"], original_crs="EPSG:4326", status=feature_status,
                intersecting_wards="|".join(item["ward"] for item in cuts), evidence=observed["evidence"]))
            original.append({"type": "Feature", "id": identifier, "geometry": geometry,
                             "properties": {"entity_id": key, "role": observed["feature_role"], "status": feature_status}})
            for fragment in cuts:
                clips.append({"type": "Feature", "id": fingerprint([identifier, fragment["ward"]]),
                              "geometry": fragment["geometry"], "properties": {
                                  "geometry_id": identifier, **{k: v for k, v in fragment.items() if k != "geometry"}}})
        if real_point and entity["longitude"] and entity["latitude"]:
            input_point = {"x": real_point["longitude"], "y": real_point["latitude"], "crs": real_point["crs"],
                           "axes": "LON_LAT", "role": real_point["coordinate_role"], "accuracy": real_point["accuracy_m"]}
            point_evidence, point_source = real_point["observation_id"], real_point["source_id"]
            gated = bool(not options["fixture"] and canonical_allowed(point_source, config))
        candidates = observations_by_entity[key]
        first_party = [item for item in candidates if item.get("reviewer") and item["role"] == "ESTABLISHMENT"]
        if first_party:
            latest = max(first_party, key=lambda item: (item["observed_at"], item["observation_id"]))
            row_status.update(lifecycle=latest["observed_status"], category=latest["mapped_category"], taxonomy_review="MAPPED")
        field_points = [item for item in candidates if item["role"] == "ESTABLISHMENT" and
                        item["observed_status"] == "OPEN" and item.get("reviewer")]
        disagreement = False
        if field_points:
            selected = max(field_points, key=lambda item: (item["observed_at"], item["observation_id"]))
            points = [coordinate(item["longitude"], item["latitude"], item["crs"], item["axes"])
                      for item in field_points]
            if input_point:
                points.append(coordinate(input_point["x"], input_point["y"], input_point["crs"], input_point["axes"]))
            disagreement = any(distance(a, b) > 35 for i, a in enumerate(points) for b in points[i + 1:])
            if not disagreement:
                input_point = {"x": selected["longitude"], "y": selected["latitude"], "crs": selected["crs"],
                               "axes": selected["axes"], "role": "FIELD_ESTABLISHMENT_POINT", "accuracy": selected["accuracy_m"]}
                point_evidence, point_source = selected["observation_id"], "first_party_survey"
                gated = selected.get("catalogue_policy") is True and not options["fixture"]
                if entity["location_status"] != "IDENTITY_AMBIGUOUS":
                    row_status["status"] = "IDENTITY_RESOLVED"
        for item in candidates:
            if item["role"] in {"ENTRANCE", "PUBLIC_PICKUP"} and item["observed_status"] == "OPEN":
                accesses.append(access_candidate(scope, key, item, roads))
        for item in source_rows:
            if item["coordinate_role"] == "ENTRANCE" and item["longitude"] and item["latitude"] and (
                    item["lifecycle"] not in {"CLOSED", "TEMPORARILY_CLOSED", "NOT_OBSERVED"}):
                accesses.append(access_candidate(scope, key, dict(item, role="ENTRANCE", axes="LON_LAT",
                    evidence_id=item["observation_id"], observed_at=item["observed_on"]), roads))
        access_ok = any(item["entity_id"] == key and item["state"] == "PICKUP_EVIDENCE_VERIFIED" for item in accesses)
        decision = {"topology": "UNVERIFIED", "status": "BOUNDARY_UNAVAILABLE" if not scope.boundary
                    else entity["location_status"], "distance_m": None, "distance_band": "", "owner": "",
                    "neighbour": "", "neighbour_revision": "", "reason": entity["location_status"]}
        declared = real_point["ward_declaration"] if real_point and point_source != "first_party_survey" else name_row["ward_declaration"]
        if input_point and not disagreement:
            normalized = coordinate(input_point["x"], input_point["y"], input_point["crs"], input_point["axes"])
            decision = scope.point(*normalized, declared)
        if disagreement:
            decision.update(topology="UNVERIFIED", status="FIELD_LOCATION_CONFLICT", reason="OBSERVED_POINTS_DISAGREE")
            normalized = None
        non_pt = entity["location_status"] == "NON_POINT_FEATURE"
        if non_pt:
            decision.update(topology="NON_POINT", status="NON_POINT_FEATURE", reason="GEOMETRY_LAYER_ONLY")
        flags = readiness(authority=scope.authority, location=decision, row=row_status,
                          point_eligible=bool(normalized and point_evidence and not non_pt), policy=gated, access_ok=access_ok)
        row = make_row(ASSIGN, entity_id=key, name=entity["name"], category=row_status["category"],
            locality=entity["locality"], lifecycle=row_status["lifecycle"], identity_status=row_status["status"],
            source_id=point_source or name_row["source_id"], evidence_id=point_evidence or name_row["observation_id"],
            original_x=input_point["x"] if input_point else None, original_y=input_point["y"] if input_point else None,
            original_crs=input_point["crs"] if input_point else None, original_axes=input_point["axes"] if input_point else None,
            original_accuracy_m=input_point["accuracy"] if input_point else None,
            latitude=normalized[1] if normalized else None, longitude=normalized[0] if normalized else None,
            coordinate_role=input_point["role"] if input_point else "", source_declared_ward=declared,
            target_ward=ward, boundary_revision=target_revision, topology=decision["topology"], ward_status=decision["status"],
            distance_to_border_m=decision["distance_m"], distance_band=decision["distance_band"],
            computed_owner=decision["owner"], neighbour_ward=decision["neighbour"], neighbour_revision=decision["neighbour_revision"],
            assigned_reason=decision["reason"], point_reference=reference, spatial_class="NON_POINT" if non_pt else "POINT_REVIEW",
            catalogue_import_ready=flags["catalogue_import_ready"], pickup_ready=flags["pickup_ready"],
            gate_reasons="|".join(flags["reasons"]))
        assignments.append(row)
        if row["ward_status"] != "INSIDE" or row["distance_band"] or reference:
            review.append(row)
    input_pins = {"identity": identity_manifest["revision"], "graph": graph_hash, "reference": reference_hash,
                  "roads": road_hash, "boundary": scope.boundary.revision if scope.boundary else "",
                  "neighbours": {item.code: item.revision for item in scope.neighbours},
                  "policy": digest(config / "field_policies.csv"), "survey_decisions": decision_hash}
    if survey:
        input_pins["survey_policy"] = digest(config / "survey_policy.csv")
    csvs = {"ward_assignments.csv": assignments, "border_outside_review.csv": review,
            "access_points.csv": accesses, "non_point.csv": features}
    jsons = {"non_point.geojson": {"type": "FeatureCollection", "features": original},
             "clipped_wards.geojson": {"type": "FeatureCollection", "features": clips}}
    contract = {"identity_bundle": str(identity_path), "ulb": ulb, "ward": ward, "options": options,
                "pins": input_pins, "authority": scope.authority, "metric_crs": scope.metric_crs}
    key = fingerprint({"contract": contract, "tables": csvs, "geometry": jsons})
    target = root / "output" / "spatial_qa" / safe_id(ulb) / safe_id(ward) / key
    with ward_lock(target.parent / ".spatial.lock"):
        if not target.is_dir():
            with staged_directory(target) as stage:
                for name, rows in csvs.items():
                    write_csv(stage / name, FILES[name], rows)
                for name, payload in jsons.items():
                    write_json(stage / name, payload)
                write_json(stage / "manifest.json", {"kind": "spatial-qa", "schema": 1, "revision": key,
                           "contract": contract, "files": {name: manifest_file(stage / name, csv_file=fields is not None)
                                                          for name, fields in FILES.items()}})
        verify(target, config, root)
    return report(target, key, contract, assignments, accesses, features)


def verify(bundle, config, root):
    manifest = verify_directory(bundle, FILES, "spatial-qa")
    contract = manifest["contract"]
    csvs = {name: read_csv(bundle / name, fields) for name, fields in FILES.items() if fields is not None}
    jsons = {name: read_json(bundle / name) for name in FILES if FILES[name] is None}
    key = fingerprint({"contract": contract, "tables": csvs, "geometry": jsons})
    if key != bundle.name or manifest["revision"] != key:
        raise InvalidData("Spatial bundle revision changed.")
    if digest(config / "field_policies.csv") != contract["pins"]["policy"]:
        raise SourceBlocked("Spatial source policy has changed. Recompute the review.")
    identity, _ = identity_read(Path(contract["identity_bundle"]), config)
    if identity["revision"] != contract["pins"]["identity"]:
        raise InvalidData("Spatial identity lineage changed.")
    options, pins = contract["options"], contract["pins"]
    ulb, ward = contract["ulb"], contract["ward"]
    if pins.get("survey_policy") and not options["fixture"]:
        from survey_state import field_policy
        field_policy(config, (ulb, ward))
        if pins["survey_policy"] != digest(config / "survey_policy.csv"):
            raise SourceBlocked("Survey policy changed. Rerun review before using applied field evidence.")
    scope = read_scope(root, config, ulb, ward, options)
    if (pins["boundary"] != (scope.boundary.revision if scope.boundary else "")
            or pins["neighbours"] != {item.code: item.revision for item in scope.neighbours}
            or pins["roads"] != load_roads(root, config, ulb, ward, options["road_id"])[1]
            or pins["graph"] != graph_shapes(config, options, ulb, ward)[1]
            or pins["reference"] != load_references(config, options, ulb, ward)[1]):
        raise InvalidData("Spatial boundary, road, graph or reference lineage changed.")
    return manifest, csvs


def report(target, key, contract, assignments, accesses, features):
    return {"outcome": "SPATIAL_QA_SAVED", "bundle": str(target), "revision": key, "authority": contract["authority"],
            "ward_results": dict(Counter(row["ward_status"] for row in assignments)),
            "reference_results": dict(Counter(row["point_reference"] for row in assignments if row["point_reference"])),
            "import_ready": sum(row["catalogue_import_ready"] == "YES" for row in assignments),
            "pickup_ready": sum(row["pickup_ready"] == "YES" for row in assignments),
            "entities": len(assignments), "access_candidates": len(accesses), "non_point_features": len(features)}
