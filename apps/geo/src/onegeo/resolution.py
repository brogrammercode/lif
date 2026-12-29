"""Read-only resolution proposals for approved local observations."""

import math
from collections import defaultdict
from itertools import combinations

from pyproj import Geod

from boundary import position
from storage import InvalidData, read_csv, safe_id
from taxonomy import search_key


FIELDS = ("observation_id", "source_id", "source_record_id", "name", "category",
          "coordinate_role", "latitude", "longitude")
ROLES = {"ACTUAL", "ENTRANCE", "ANCHOR", "CENTROID", "UNKNOWN"}
GEOD = Geod(ellps="WGS84")


def read_candidates(path):
    records = read_csv(path, FIELDS)
    if len(records) > 2000:
        raise InvalidData("Review at most 2,000 observations per local resolution input.")
    seen = set()
    for row in records:
        observation = safe_id(row["observation_id"])
        if observation in seen:
            raise InvalidData("Duplicate observation ID.")
        seen.add(observation)
        safe_id(row["source_id"])
        safe_id(row["category"])
        if (not row["source_record_id"].strip() or len(row["source_record_id"]) > 250
                or row["coordinate_role"] not in ROLES):
            raise InvalidData("Missing source identity or invalid coordinate role.")
        latitude, longitude = row["latitude"], row["longitude"]
        if bool(latitude) != bool(longitude):
            raise InvalidData("Coordinate must contain both latitude and longitude.")
        row["point"] = position([float(longitude), float(latitude)]) if latitude else None
    return records


def proposals(path, threshold_m=50.0):
    if not math.isfinite(threshold_m) or not 0 < threshold_m <= 250:
        raise InvalidData("Resolution review distance must be greater than 0 and at most 250 metres.")
    records = read_candidates(path)
    by_source = defaultdict(list)
    by_name = defaultdict(list)
    for row in sorted(records, key=lambda item: item["observation_id"]):
        by_source[row["source_id"], row["source_record_id"]].append(row)
        key = search_key(row["name"])
        if key and row["category"] != "UNKNOWN":
            by_name[key, row["category"]].append(row)
    groups = [*by_source.values(), *by_name.values()]
    if sum(len(group) * (len(group) - 1) // 2 for group in groups) > 10_000:
        raise InvalidData("Local resolution exceeds the candidate-pair limit.")
    comparisons = {}
    for group in groups:
        for left, right in combinations(group, 2):
            ids = left["observation_id"], right["observation_id"]
            if ids in comparisons:
                continue
            same_source_key = ((left["source_id"], left["source_record_id"])
                               == (right["source_id"], right["source_record_id"]))
            if not same_source_key and left["source_id"] == right["source_id"]:
                continue
            distance = None
            if (left["coordinate_role"] == right["coordinate_role"] == "ACTUAL"
                    and left["point"] is not None and right["point"] is not None):
                _, _, distance = GEOD.inv(*left["point"], *right["point"])
            if not same_source_key and (distance is None or distance > threshold_m):
                continue
            if same_source_key and (left["category"] != right["category"]
                                    or distance is not None and distance > threshold_m):
                reason = "SOURCE_ID_CONFLICT"
            elif same_source_key:
                reason = "SOURCE_RECORD_LINK_REVIEW"
            else:
                reason = "SAME_NAME_NEARBY_REVIEW"
            comparisons[ids] = {"left": ids[0], "right": ids[1], "reason": reason,
                                "distance_m": round(distance, 2) if distance is not None else None}
    return {"outcome": "LOCAL_REVIEW_ONLY", "observations": len(records),
            "proposals": [comparisons[pair] for pair in sorted(comparisons)],
            "automatic_merges": 0}
