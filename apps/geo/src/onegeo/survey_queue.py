"""Deterministic ward case selection and evidence-linked navigation anchors."""

from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from identity_input import policy_for
from identity_state import read_revision
from locality_graph import FEATURES, RELATIONS, name_key
from spatial_rules import coordinate
from spatial_state import make_row, read_scope, verify
from storage import read_csv, read_json
from ward_state import fingerprint


CASE = ("case_id", "entity_id", "ulb", "ward", "name", "category", "locality", "reasons", "state", "assignee",
        "priority", "priority_reason", "source_evidence", "actual_latitude", "actual_longitude", "anchor_kind",
        "anchor_name", "anchor_role", "anchor_latitude", "anchor_longitude", "anchor_membership", "anchor_evidence",
        "instruction", "related_case")
REASONS = {"COORD_MISSING": 20, "IDENTITY_AMBIGUITY": 25, "LOCATION_CONFLICT": 45, "BOUNDARY_REVIEW": 35,
           "STALE_STATUS": 15, "ACCESS_PENDING": 10, "UNMAPPED_TAXONOMY": 18}
RIDES = {"TRANSPORTATION": 40, "HEALTHCARE": 35, "EDUCATION": 25, "GOVERNMENT": 25}
ANCHOR_ORDER = ("ADDRESS_LANDMARK", "POLLING_CATCHMENT_SCHOOL", "LOCALITY_REFERENCE", "CANDIDATE_ONLY")
INSTRUCTION = ("From a public place, verify the displayed establishment name, type and operating status. "
               "Record the establishment, pedestrian entrance and any lawful vehicle pickup as separate GPS roles. "
               "Record UTC time, device accuracy and a redacted public evidence ID when available. "
               "Stop at access restrictions or unsafe routes. Keep private details and person tracking out of the survey. "
               "An anchor is a navigation hint. Verify the actual location independently.")


def in_date(row):
    today = date.today().isoformat()
    return (not row["effective_on"] or row["effective_on"] <= today) and (not row["valid_to"] or row["valid_to"] >= today)


def select_anchor(options):
    for kind in ANCHOR_ORDER:
        matches = {tuple(row.items()): row for row in options.get(kind, ())}
        if len(matches) == 1:
            return {"anchor_kind": kind, **next(iter(matches.values()))}
    return {"anchor_kind": "NONE"}


def generate(root, config, bundle):
    manifest, spatial = verify(bundle, config, root)
    contract = manifest["contract"]
    options = contract["options"]
    ulb, ward = contract["ulb"], contract["ward"]
    scope = read_scope(root, config, ulb, ward, options)
    _, identity = read_revision(Path(contract["identity_bundle"]), config)
    observations = {row["observation_id"]: row for row in identity["observations.csv"]}
    by_entity, points, links = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in identity["members.csv"]:
        by_entity[row["entity_id"]].append(observations[row["observation_id"]])
    for row in identity["point_candidates.csv"]:
        points[row["entity_id"]].append(row)
    for row in identity["address_links.csv"]:
        if row["kind"] == "landmark":
            links[row["entity_id"]].append(row)
    features, edges, geometries = [], [], {}
    if options["graph"]:
        graph = Path(options["graph"])
        features = [row for row in read_csv(graph / "features.csv", FEATURES) if in_date(row)]
        edges = [row for row in read_csv(graph / "relations.csv", RELATIONS) if in_date(row)]
        geometries = {item["id"]: item["geometry"] for item in read_json(graph / "geometry.geojson")["features"]
                      if item["geometry"]["type"] == "Point"}
    names = {row["feature_id"]: row for row in features}
    assignments = [row for row in spatial["ward_assignments.csv"] if row["spatial_class"] != "NON_POINT"]
    clusters = Counter(name_key(row["locality"]) for row in assignments if row["locality"])
    rows = {}

    def anchor(name, x, y, role, evidence, reference=""):
        lon, lat = coordinate(x, y, "EPSG:4326", "LON_LAT")
        membership = scope.point(lon, lat)["status"]
        if membership not in {"INSIDE", "BOUNDARY_UNAVAILABLE"}:
            return None
        if reference:
            membership = "REFERENCE_" + reference
        return dict(anchor_name=name, anchor_longitude=str(lon), anchor_latitude=str(lat), anchor_role=role,
                    anchor_membership=membership, anchor_evidence=evidence)

    for row in assignments:
        entity = row["entity_id"]
        if row["pickup_ready"] == "YES":
            continue
        reasons = set()
        if not row["longitude"]:
            reasons.add("COORD_MISSING")
        if row["identity_status"] != "IDENTITY_RESOLVED":
            reasons.add("IDENTITY_AMBIGUITY")
        if "CONFLICT" in row["ward_status"] or row["assigned_reason"] == "COORDINATE_CONFLICT":
            reasons.add("LOCATION_CONFLICT")
        if row["ward_status"] != "INSIDE" or row["distance_band"]:
            reasons.add("BOUNDARY_REVIEW")
        if row["lifecycle"] != "OPEN":
            reasons.add("STALE_STATUS")
        if row["category"] == "UNKNOWN":
            reasons.add("UNMAPPED_TAXONOMY")
        reasons.add("ACCESS_PENDING")
        candidates = defaultdict(list)
        records = {(item["source_id"], item["source_record_id"]) for item in by_entity[entity]}
        subjects = {item["feature_id"] for item in features if (item["source_id"], item["record_id"]) in records}
        for feature in features:
            fid = feature["feature_id"]
            if fid not in geometries or fid in subjects:
                continue
            key = name_key(feature["name"])
            lineage = []
            matching = [edge for edge in edges if edge["subject_id"] in subjects and edge["object_id"] == fid]
            landmark_links = [link for link in links[entity] if key and key == name_key(link["value"])]
            if landmark_links:
                lineage.append(("ADDRESS_LANDMARK", fingerprint(landmark_links)))
            if feature["kind"] in {"polling_station", "institution"} and any(
                    word in key.split() for word in ("school", "विद्यालय", "स्कूल")):
                lineage.extend(("POLLING_CATCHMENT_SCHOOL", fingerprint(edge)) for edge in matching
                               if edge["predicate"] in {"polling_catchment_of", "catchment_association"})
            if feature["kind"] == "locality":
                local_edges = [edge for edge in matching if edge["predicate"] == "located_in"]
                local_observations = [item["observation_id"] for item in by_entity[entity]
                                      if key and key == name_key(item["locality"])]
                if local_edges or local_observations:
                    lineage.append(("LOCALITY_REFERENCE", fingerprint([local_edges, local_observations])))
            for kind, evidence in lineage:
                result = anchor(feature["name"], *geometries[fid]["coordinates"], "OBSERVED_POINT",
                                f"{evidence}:{fid}")
                if result:
                    candidates[kind].append(result)
        if row["point_reference"] != "DISJOINT":
            for point in points[entity]:
                origin = observations[point["observation_id"]]
                if (not point["longitude"] or not point["latitude"] or origin["visibility"] != "PUBLIC"
                        or point["role"] in {"VIEWPORT", "CAMERA", "BUILDING_CENTROID", "UNKNOWN", ""}
                        or (not scope.boundary and (row["point_reference"] != "INTERSECTS"
                                                   or point["observation_id"] != row["evidence_id"]))):
                    continue
                if not options["fixture"]:
                    policy_for(origin["source_id"], config)
                result = anchor(row["name"], point["longitude"], point["latitude"], point["role"],
                                point["observation_id"], row["point_reference"])
                if result:
                    candidates["CANDIDATE_ONLY"].append(result)
        locality_bonus = min(10, clusters[name_key(row["locality"])])
        ride = RIDES.get(row["category"], 10)
        score = ride + sum(REASONS[reason] for reason in reasons) + locality_bonus
        case_id = fingerprint([ulb, ward, entity, "field-review"])
        rows[case_id] = make_row(CASE, case_id=case_id, entity_id=entity, ulb=ulb, ward=ward, name=row["name"],
            category=row["category"], locality=row["locality"], reasons="|".join(sorted(reasons)), state="PENDING",
            priority=score, priority_reason=f"Ride relevance {ride}; unresolved reviews {score-ride-locality_bonus}; locality {locality_bonus}",
            source_evidence=row["evidence_id"], actual_latitude=row["latitude"], actual_longitude=row["longitude"],
            instruction=INSTRUCTION, **select_anchor(candidates))
    return manifest, rows
