"""Bounded evidence blocking and conservative complete-link clustering."""

import itertools
import math
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from location_evidence import distance
from names import comparison_key
from storage import InvalidData


RULE = "identity-1"
GENERIC = {"clinic", "hospital", "school", "mandir", "temple", "shop", "store", "bank", "park", "road",
           "lane", "gali", "centre", "center", "public", "government", "office", "branch", "market",
           "मंदिर", "विद्यालय", "दुकान", "गली", "सड़क", "शाखा"}
STRUCTURAL = {"BUILDING", "TENANT", "LOCALITY", "AREA", "ROAD", "JUNCTION", "WATERWAY"}
NEIGHBOURS = tuple(itertools.product((-1, 0, 1), repeat=3))


def distinctive(name):
    return {word for word in name.split() if word not in GENERIC and len(word) >= 3 and not word.isdecimal()}


def address_key(row):
    return row["address_data"]["comparison"]


def address_part(row, key):
    return comparison_key(row["address_data"][key])


def source_key(row):
    return row["source_id"], row["source_record_id"]


def branch_key(row):
    declared = address_part(row, "branch")
    if declared:
        return declared
    match = re.search(r"(?:^| )(?:branch|unit|suite|शाखा) (?:no )?(\d+[a-z]?)(?: |$)", row["search_name"])
    return match[1] if match else ""


def precise_address(row):
    if len(address_key(row).split()) < 3:
        return False
    postal = address_part(row, "postal_code")
    return bool(branch_key(row) or any(token.isdecimal() and token != postal and len(token) <= 5
                                      for token in address_key(row).split()))


def spatial_cell(point):
    lon, lat = map(math.radians, point)
    return tuple(math.floor(6_371_000 * value / 90) for value in
                 (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))


def blocking(records):
    groups, spatial = defaultdict(list), defaultdict(list)
    vocabulary = Counter(token for row in records.values() for token in distinctive(row["search_name"]))
    pairs, dropped = set(), Counter()

    def add(left, right):
        if left != right:
            pairs.add(tuple(sorted((left, right))))
            if len(pairs) > 80_000:
                raise InvalidData("Candidate pair budget exceeded. Split the review scope.")

    for key, row in records.items():
        groups[("SOURCE_ID", *source_key(row))].append(key)
        for name in sorted(row["match_names"]):
            if distinctive(name):
                groups["NAME", name, address_part(row, "locality")].append(key)
                groups["NAME_CATEGORY", name, row["category"]].append(key)
        if address_key(row):
            groups["ADDRESS", address_key(row)].append(key)
        for token in sorted(distinctive(row["search_name"]), key=lambda token: (vocabulary[token], token))[:8]:
            if 1 < vocabulary[token] <= 16:
                groups["RARE_TOKEN", token].append(key)
        branch = branch_key(row)
        if branch and address_part(row, "locality"):
            groups["BRANCH", branch, address_part(row, "locality"), row["category"]].append(key)
        if row["location"]["point"] is not None:
            point = spatial_cell(row["location"]["point"])
            spatial[point].append(key)
    for group, keys in groups.items():
        if len(keys) > 45:
            if group[0] == "SOURCE_ID":
                raise InvalidData("Too many observations for one source identity.")
            dropped[group[0]] += 1
            continue
        for left, right in itertools.combinations(keys, 2):
            add(left, right)
    for cell, ids in sorted(spatial.items()):
        if len(ids) > 45:
            dropped["SPATIAL_HOTSPOT"] += 1
            continue
        for delta in NEIGHBOURS:
            nearby = tuple(value + step for value, step in zip(cell, delta, strict=True))
            if nearby < cell or len(spatial.get(nearby, ())) > 45:
                continue
            for left, right in itertools.product(ids, spatial.get(nearby, ())):
                add(left, right)
    return sorted(pairs), dict(dropped)


def evaluate(left, right):
    left_name, right_name = left["search_name"], right["search_name"]
    same_id = source_key(left) == source_key(right)
    aliases = sorted(left["match_names"] & right["match_names"])
    exact = bool(left_name and left_name == right_name)
    similar = SequenceMatcher(None, left_name, right_name, autojunk=False).ratio() if left_name and right_name else None
    name = 1 if exact or aliases else similar
    if name is not None and not distinctive(left_name) and not distinctive(right_name):
        name = min(name, 0.45)
    address = address_key(left) == address_key(right) if address_key(left) and address_key(right) else None
    locality = (address_part(left, "locality") == address_part(right, "locality")
                if address_part(left, "locality") and address_part(right, "locality") else None)
    lane = (address_part(left, "lane") == address_part(right, "lane")
            if address_part(left, "lane") and address_part(right, "lane") else None)
    category = left["category"] == right["category"] if "UNKNOWN" not in {left["category"], right["category"]} else None
    pair = left["location"]["point"], right["location"]["point"]
    separation = distance(*pair) if all(point is not None for point in pair) else None
    independent = left["source_group"] != right["source_group"]
    branches = branch_key(left), branch_key(right)
    roles = left["feature_role"], right["feature_role"]
    hard = []
    if left["source_id"] == right["source_id"] and not same_id:
        hard.append("DISTINCT_SOURCE_IDS")
    if all(branches) and branches[0] != branches[1]:
        hard.append("DIFFERENT_BRANCHES")
    if category is False or (all(roles) and roles[0] != roles[1] and set(roles) & STRUCTURAL):
        hard.append("INCOMPATIBLE_KIND")
    if (address is False and precise_address(left) and precise_address(right)) or (locality is False and lane is False):
        hard.append("CONTRADICTORY_ADDRESS")
    if separation is not None and separation > 80:
        hard.append("FAR_NAMED_POINTS")
    score = round((name or 0) * .35 + .25 * (address is True) + .15 * (locality is True)
                  + .10 * (category is True) + .15 * (separation is not None and separation <= 25), 4)
    if same_id and not hard and (name is not None and name >= .65 or address is True):
        score = max(score, .96)
    sufficient = same_id or (independent and (exact or aliases) and address is True
                             and precise_address(left) and precise_address(right) and separation is not None
                             and separation <= 25 and category is True)
    ambiguous = same_id or bool(aliases) or (score >= .65 and independent)
    result = ("REJECTED" if hard else "STRONG" if score >= .90 and sufficient
              else "AMBIGUOUS" if ambiguous else "DISTINCT")
    return {"left": left["observation_id"], "right": right["observation_id"], "rule": RULE,
            "score": score, "result": result, "contradictions": hard, "same_source_id": same_id,
            "name_similarity": None if similar is None else round(similar, 4), "observed_alias_match": bool(aliases),
            "address_match": address, "locality_match": locality, "lane_match": lane, "category_match": category,
            "independent_sources": independent, "distance_m": None if separation is None else round(separation, 3)}


def cluster(records, *, prohibited=()):
    candidates, dropped = blocking(records)
    pairs = {pair: evaluate(*(records[key] for key in pair)) for pair in candidates}
    members = {key: {key} for key in records}
    owner = {key: key for key in records}
    holds = []
    bans = {frozenset(item) for item in prohibited}
    for pair, result in sorted(pairs.items(), key=lambda item: (-item[1]["score"], item[0])):
        if result["result"] != "STRONG":
            continue
        left, right = (owner[key] for key in pair)
        if left == right:
            continue
        cross = [tuple(sorted((a, b))) for a in members[left] for b in members[right]]
        if (len(members[left]) + len(members[right]) > 45
                or any(frozenset(key) in bans or key not in pairs or pairs[key]["result"] != "STRONG" for key in cross)):
            holds.append(pair)
            continue
        keep, drop = sorted((left, right))
        moved = members.pop(drop)
        members[keep].update(moved)
        owner.update({key: keep for key in moved})
    return sorted(tuple(sorted(group)) for group in members.values()), [pairs[pair] for pair in candidates], holds, dropped
