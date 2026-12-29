"""Bounded address and coordinate recovery using saved eligible P08 results."""

from collections import defaultdict
from time import monotonic

from names import comparison_key, variants
from source_policy import authorize
from storage import InvalidData, local_path, safe_id


RECOVERY = ("entity_id", "query_id", "priority", "query", "reason", "language", "evidence", "search_plan",
            "status", "matched_observations", "task_ids", "matches_found", "cap_reason")
P08_FIELDS = {"overture_places": "poi", "osm_eastern_zone": "named_features"}


def open_search(root, config, plan_id, ulb, ward):
    if not plan_id:
        return {}, ""
    from search_plan import load_plan
    from search_run import SUCCESS, frontier

    plan_id = safe_id(plan_id)
    plan, seed = load_plan(root / "work" / "search" / plan_id, config, check_current=True)
    contract = plan["contract"]
    if (contract["ulb"], contract["ward"]) != (ulb, ward) or contract["scope"]["authority"] == "FIXTURE":
        raise InvalidData("Recovery search ledger must be an eligible matching live ward plan.")
    _, commits = frontier(local_path(root / "work" / "search_runs" / plan_id), seed)
    index = defaultdict(set)
    for task_id, (result, rows, _) in commits.items():
        if result["status"] not in SUCCESS:
            continue
        for row in rows:
            if row["source_id"] not in P08_FIELDS:
                continue
            source = row["source_id"]
            authorize(source, P08_FIELDS[source], "derive", config=config)
            authorize(source, P08_FIELDS[source], "export", config=config, purpose="reference")
            index[comparison_key(row["name"])].add((source, row["external_id"], task_id))
    return index, plan_id


def recovery_rows(entities, members, records, glossary, search_index, plan_id, ambiguous):
    priorities = {"COORDINATE_CONFLICT": 1, "WARD_OR_AXIS_CONFLICT": 2, "IDENTITY_AMBIGUOUS": 3,
                  "LOW_PRECISION": 4, "NEEDS_INDEPENDENT_POINT_EVIDENCE": 5, "MISSING_ACTUAL": 6,
                  "BOUNDARY_UNAVAILABLE": 7}
    result, omitted = [], 0
    started = monotonic()
    by_priority = sorted(entities, key=lambda row: (
        min(priorities.get(row["location_status"], 99), 3 if row["entity_id"] in ambiguous else 99), row["entity_id"]))
    for row in by_priority:
        identity = row["entity_id"]
        issue = row["location_status"]
        if identity in ambiguous and priorities.get(issue, 99) > 3:
            issue = "IDENTITY_AMBIGUOUS"
        if issue not in priorities:
            continue
        group = [records[key] for key in members[identity]]
        primary = records[row["name_evidence"]]
        address = records[row["address_evidence"]]["address_data"] if row["address_evidence"] else primary["address_data"]
        aliases = [alias for item in group for alias in item["observed_aliases"]]
        for item in group:
            if item["name"] != primary["name"]:
                aliases.append({"value": item["name"], "kind": "OBSERVED", "evidence": item["evidence"]})
        queries = variants(primary["name"], address, aliases, glossary, key=identity)
        original_keys = {(item["source_id"], item["source_record_id"]) for item in group}
        for query in queries:
            if len(result) >= 5000 or monotonic() - started > 30:
                omitted += 1
                continue
            matches = search_index.get(query["comparison"], ())
            external = sorted({f"{source}:{record}" for source, record, _ in matches
                               if (source, record) not in original_keys})
            tasks = sorted({task for _, _, task in matches})
            if external:
                state = "LOCAL_MATCH_REQUIRES_IDENTITY_REVIEW"
            elif matches:
                state = "NO_NEW_EVIDENCE_SELF_MATCH"
            else:
                state = "NO_MATCH_IN_SAVED_PARTITIONS" if plan_id else "NO_ELIGIBLE_LIVE_NAME_SOURCE"
            result.append(dict(zip(RECOVERY, (identity, query["query_id"], str(priorities[issue]), query["query"],
                                             query["reason"], query["language"], query["evidence"], plan_id, state,
                                             "|".join(external[:20]), "|".join(tasks[:20]), str(len(external)),
                                             "DISPLAY_LIMIT_20" if len(external) > 20 or len(tasks) > 20 else ""), strict=True)))
    return result, omitted
