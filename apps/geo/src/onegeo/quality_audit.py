"""Combine the adaptive task ledger and accepted spatial evidence into bounded quality decisions."""

from collections import Counter
from pathlib import Path

from boundary_policy import SourceBlocked
from search_plan import load_plan, saved_scope
from search_run import AUDIT_FIELDS, INCOMPLETE, audit, execute, frontier
from run_ledger import events
from storage import InvalidData, digest, read_csv, read_json, safe_id, verify_directory
from ward_state import fingerprint


GAPS = ("stage", "source_id", "category", "task_id", "cell_id", "status", "required", "is_leaf", "reason", "observations",
        "result_returned", "result_in_scope", "declared_count", "cursor_complete", "result_cap", "attempts",
        "reserved_requests")
SEARCH_RECORDS = ("source_id", "external_id", "category", "geometry_role")
AUDIT_FILES = {"tasks.csv": AUDIT_FIELDS, "leaf_coverage.geojson": None, "report.json": None}


def profile(config, key):
    rules = read_json(config / "quality_profiles.json")
    rule = rules.get(key)
    if (not isinstance(rule, dict) or set(rule) != {"max_unresolved_ratio", "max_recovery_passes", "require_exact_coverage"}
            or type(rule["max_unresolved_ratio"]) not in {float, int} or not 0 <= rule["max_unresolved_ratio"] <= 1
            or type(rule["max_recovery_passes"]) is not int or not 0 <= rule["max_recovery_passes"] <= 3
            or type(rule["require_exact_coverage"]) is not bool):
        raise InvalidData("Invalid completion profile.")
    return rule


def read_search(root, config, plan_id, spatial, quality_profile, *, resume=False, offline=False, progress=None):
    if not plan_id:
        return {}, [], [], [], [], {"reason": "NO_PINNED_SEARCH_PLAN"}
    plan_path = root / "work" / "search" / safe_id(plan_id)
    target = root / "work" / "search_runs" / plan_id
    plan, seed = load_plan(plan_path, config, check_current=False)
    spec = plan["contract"]
    expected = {"OFFICIAL": "OFFICIAL_POLYGON", "FIXTURE": "FIXTURE", "REFERENCE_ONLY": "REFERENCE_ENVELOPE"}
    if ((spec["ulb"], spec["ward"], spec["profile"]) != (spatial["ulb"], spatial["ward"], quality_profile)
            or spec["scope"]["authority"] != expected[spatial["authority"]]):
        raise InvalidData("Search plan profile, scope or evidence class differs from the spatial revision.")
    scope = saved_scope(plan_path, spec)
    if spatial["options"]["boundary"]:
        from spatial_state import read_scope
        polygon = read_scope(root, config, spatial["ulb"], spatial["ward"], spatial["options"]).boundary
        if not polygon.geometry.equals(scope.wgs84) or (
                spatial["authority"] == "OFFICIAL" and polygon.revision != spec["scope"]["revision"]):
            raise InvalidData("Search coverage and spatial validation use different ward polygons.")
    recovery = {"passes": 0, "reason": "AUDIT_ONLY"}
    if resume:
        previous = None
        for _ in range(profile(config, quality_profile)["max_recovery_passes"]):
            tasks, commits = frontier(target, seed)
            pending = [task for key, task in tasks.items() if key not in commits and task["plan_status"] == "PLANNED"]
            if not pending:
                recovery["reason"] = "NO_ACTIONABLE_TASKS"
                break
            if offline and any(task["mode"] == "reference" for task in pending):
                recovery["reason"] = "OFFLINE_REFERENCE_TASKS_PAUSED"
                break
            if progress:
                progress(f"Discovery recovery pass {recovery['passes'] + 1}. Known tasks {len(tasks)}")
            try:
                result = execute(root, config, plan_id, offline=offline)
            except SourceBlocked:
                recovery["reason"] = "PINS_OR_AUTHORITY_CHANGED"
                break
            recovery["passes"] += 1
            signature = (result["counts"], result["reserved_requests"], result["task_total"])
            if result["stop_reason"] or signature == previous:
                recovery["reason"] = result["stop_reason"] or "NO_PROGRESS"
                break
            previous = signature
        else:
            recovery["reason"] = "RECOVERY_PASS_LIMIT"
    pointer = target / "audit.json"
    if not pointer.is_file():
        return {}, [], [], [], [], recovery | {"reason": "NO_COMMITTED_SEARCH_AUDIT"}
    saved = read_json(pointer)
    folder = Path(saved["audit_bundle"])
    if folder.parent != target / "audits":
        raise InvalidData("Search audit pointer is outside its plan.")
    manifest = verify_directory(folder, AUDIT_FILES, "adaptive-search-audit")
    report = read_json(folder / "report.json")
    rows = read_csv(folder / "tasks.csv", AUDIT_FIELDS)
    geometry = read_json(folder / "leaf_coverage.geojson")
    tasks, commits = frontier(target, seed)
    authoritative = audit(target, plan, scope, tasks, commits, stopped=report["stop_reason"])
    revision = fingerprint({"report": report, "table": [dict(row, observations=int(row["observations"])) for row in rows],
                            "spatial": geometry["features"]})
    if (folder.name != revision or manifest["revision"] != revision or report != authoritative
            or report != {key: value for key, value in saved.items() if key != "audit_bundle"}
            or {row["task_id"] for row in rows} != set(tasks) or len(rows) != len(tasks)):
        raise InvalidData("The saved search audit differs from its durable task ledger.")
    from source_policy import authorize

    ledger, records, rights = [], {}, {}
    for row in rows:
        task_id = row["task_id"]
        task = tasks[task_id]
        found = commits.get(task_id, ({}, [], []))
        outcomes, observations = found[:2]
        attempts = [entry for entry in events(target, task_id) if entry["state"] == "RESERVED"]
        metrics = dict(zip(GAPS[10:15], (outcomes.get(key, "") for key in
                       ("returned", "in_scope", "declared_count", "cursor_complete", "cap")), strict=True))
        ledger.append(dict(stage=task["query_kind"], **row, required=task["required"], **metrics,
                           attempts=str(len(attempts)), reserved_requests=str(sum(int(entry["requests"]) for entry in attempts))))
        policy_key = task["source_id"], task["field"]
        if observations and policy_key not in rights:
            try:
                rights[policy_key] = bool(spec["scope"]["authority"] == "FIXTURE" or authorize(
                    *policy_key, "export", config=config, purpose="reference"))
            except SourceBlocked:
                rights[policy_key] = False
        if observations and rights[policy_key]:
            for item in observations:
                record = {key: item[key] for key in SEARCH_RECORDS}
                if any(value.lstrip().startswith(("=", "+", "-", "@")) for value in record.values()):
                    raise InvalidData("Unsafe search record identifier in a quality result.")
                records[tuple(record.values())] = record
    inputs = {"plan": plan_id, "plan_manifest": digest(plan_path / "manifest.json"), "audit": revision,
              "audit_manifest": digest(folder / "manifest.json"), "sources": spec["sha256"], "limits": spec["limits"]}
    return inputs, ledger, [records[key] for key in sorted(records)], report["coverage"], geometry["features"], recovery


def completion(rule, authority, search, ledger, coverage, total_points, unresolved):
    blockers = []
    if authority == "REFERENCE_ONLY":
        blockers.append("OFFICIAL_BOUNDARY_AND_DENOMINATOR_UNAVAILABLE")
    if not search:
        blockers.append("SEARCH_EVIDENCE_UNAVAILABLE")
    if any(row["required"] == row["is_leaf"] == "YES" and row["status"] in INCOMPLETE for row in ledger):
        blockers.append("MANDATORY_TASK_GAPS")
    required = {(row["source_id"], row["category"]) for row in ledger
                if row["required"] == "YES" and row["status"] != "NOT_APPLICABLE"}
    exact_categories = {item["category"] for item in coverage if item["verified_area_ratio"] == 1
                        and (item["source_id"], item["category"]) in required}
    required_categories = {category for _, category in required if category != "*"}
    if rule["require_exact_coverage"] and required_categories - exact_categories:
        blockers.append("MANDATORY_LEAF_COVERAGE_UNKNOWN_OR_PARTIAL")
    ratio = round(unresolved / total_points, 8) if total_points else None
    if ratio is not None and ratio > rule["max_unresolved_ratio"]:
        blockers.append("UNRESOLVED_SATURATION_LIMIT")
    return {"state": "PARTIAL_WITH_GAPS" if blockers else "COMPLETE", "required_gaps": blockers,
            "unresolved_ratio": ratio, "task_counts": dict(Counter(row["status"] for row in ledger)),
            "required_categories_without_full_exact_coverage": sorted(required_categories - exact_categories),
            "optional_gaps": dict(Counter(row["status"] for row in ledger if row["required"] == "NO" and row["is_leaf"] == "YES"
                                          and row["status"] in INCOMPLETE))}
