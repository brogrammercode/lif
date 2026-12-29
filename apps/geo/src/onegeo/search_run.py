"""Durable coordinator for bounded adaptive search and source-partition audits."""

import json
import shutil
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import sleep

from shapely import box
from shapely.ops import unary_union

from arcgis import ward_extent
from boundary_policy import SourceBlocked
from fixture import quarantine_pending
from locality_graph import FEATURES, verify_graph
from run_ledger import DiskBudget, append_event, events, reserve
from search_plan import POINTS, TASK, interleave, load_plan, saved_scope, task_record
from source_policy import authorize
from source_transport import ACTIVE, ReadDeferred, Transport
from storage import (InvalidData, atomic_json, manifest_file, read_csv, read_json, safe_id, staged_directory,
                     verify_directory, ward_lock, write_csv, write_json)
from supplemental import extract_rows
from ward_state import fingerprint


OBS = ("source_id", "external_id", "name", "category", "longitude", "latitude", "geometry_role", "import_ready")
OUTCOME = ("task_id", "status", "reason", "returned", "in_scope", "declared_count", "cursor_complete", "cap")
RESULT_FILES = {"observations.csv": OBS, "children.csv": TASK, "outcome.csv": OUTCOME}
AUDIT_FIELDS = ("task_id", "source_id", "category", "cell_id", "status", "reason", "is_leaf", "observations")
SUCCESS = {"SUCCEEDED", "EMPTY_VERIFIED"}
INCOMPLETE = {"FAILED", "BLOCKED_SOURCE", "BLOCKED_POLICY", "CAPPED", "BUDGET_STOPPED", "TIME_STOPPED",
              "RETRY_WAIT", "PENDING", "REFINEMENT_LIMIT"}


def now():
    return datetime.now(timezone.utc)


def pose(row, source):
    return {key: str(value) for key, value in {
        "source_id": source, "external_id": row["external_id"], "name": row["name"], "category": row["category"],
        "longitude": row["longitude"], "latitude": row["latitude"], "geometry_role": "SOURCE_POINT",
        "import_ready": "NO"}.items()}


def fixture_query(task, scope, path):
    square = json.loads(task["square"])
    request = json.loads(task["request"])
    records = []
    for row in read_csv(path, POINTS):
        if row["category"] != task["category"]:
            continue
        x, y = scope.forward.transform(float(row["longitude"]), float(row["latitude"]))
        if request["kind"] == "CIRCLE":
            cx, cy = request["metric_center"]
            covered = (x - cx) ** 2 + (y - cy) ** 2 <= request["radius_m"] ** 2
        else:
            x0, y0, x1, y1 = request["metric_bounds"]
            covered = x0 <= x <= x1 and y0 <= y <= y1
        if covered and (not task["variant"] or task["variant"].casefold() in row["name"].casefold()):
            records.append(pose(row, task["source_id"]))
    ranked = task["source_id"] == "fixture_ranked"
    cap = 1 if ranked and int(task["depth"]) == 0 and square else 8
    selected = records[:cap] if ranked else records
    return {"rows": selected, "expected_ids": None if ranked else [row["external_id"] for row in records],
            "declared_count": None if ranked else len(records), "cursor_complete": True,
            "ranked": ranked, "cap": cap if ranked else None}


def download(task, contract, config, scope, transport):
    mode = task["mode"]
    paths = contract["inputs"]
    if mode == "fixture":
        return fixture_query(task, scope, paths["fixture_points"])
    if mode == "partition":
        manifest, rows = extract_rows(Path(paths["overture"]), config)
        if not box(*manifest["scope"]["bbox"]).covers(scope.wgs84):
            raise SourceBlocked("Pinned Overture partition cannot cover the selected scope.")
        rows = [pose(row, task["source_id"]) for row in rows if row["category"] == task["category"]]
    elif mode == "graph":
        bundle = Path(paths["graph"])
        verify_graph(bundle, config)
        manifest = read_json(bundle / "manifest.json")
        if not box(*manifest["evidence"]["scope"]["bbox"]).covers(scope.wgs84):
            raise SourceBlocked("Pinned OSM graph cannot cover the selected scope.")
        category = {"road": "ROAD_INFRASTRUCTURE", "lane": "ROAD_INFRASTRUCTURE", "bridge": "ROAD_INFRASTRUCTURE",
                    "junction": "TRANSPORTATION", "ghat": "TRANSPORTATION", "institution": "GOVERNMENT",
                    "locality": "LOCALITY", "utility": "WATER"}
        features = read_csv(bundle / "features.csv", FEATURES)
        rows = [{"source_id": row["source_id"], "external_id": row["record_id"], "name": row["name"],
                 "category": task["category"], "longitude": "", "latitude": "",
                 "geometry_role": row["geometry_role"], "import_ready": "NO"}
                for row in features if category.get(row["kind"], "NATURAL") == task["category"]]
        # A regional graph does not carry actual point coordinates in its feature CSV.
        # The pinned GeoJSON is the original geometry evidence for these references.
        geometry = read_json(bundle / "geometry.geojson")
        from shapely.geometry import shape

        shapes = {item["id"]: shape(item["geometry"]) for item in geometry["features"]}
        index = {row["record_id"]: row["feature_id"] for row in features}
        rows = [row for row in rows if index[row["external_id"]] in shapes
                and shapes[index[row["external_id"]]].intersects(scope.wgs84)]
    elif mode == "reference":
        if transport is None:
            raise SourceBlocked("Live reference check is unavailable in offline execution.")
        token = ACTIVE.set(transport)
        try:
            live = ward_extent(contract["ulb"], contract["ward"])
        finally:
            ACTIVE.reset(token)
        pinned = contract["expected_reference"]
        if live["attributes"] != pinned["attributes"] or live["bbox"] != pinned["bbox"]:
            raise SourceBlocked("The live reference envelope differs from the pinned extract.")
        rows = []
    else:
        raise SourceBlocked("No approved execution adapter for this source mode.")
    return {"rows": rows, "expected_ids": [row["external_id"] for row in rows], "declared_count": len(rows),
            "cursor_complete": True, "ranked": False, "cap": None}


def reconcile(payload, task, scope):
    rows = payload["rows"]
    ids = [row["external_id"] for row in rows]
    if len(ids) != len(set(ids)) or any(not value for value in ids):
        raise InvalidData("Source page returned duplicate or empty record identifiers.")
    declared, cap, expected = payload["declared_count"], payload["cap"], payload["expected_ids"]
    complete = payload["cursor_complete"]
    if not complete or (expected is not None and (sorted(expected) != sorted(ids) or declared != len(ids))):
        raise InvalidData("Source response did not reconcile its cursor, count or IDs.")
    if not payload["ranked"] and expected is None:
        raise InvalidData("Exact source adapter supplied no completeness proof.")
    square = json.loads(task["square"])
    clipped = scope.clipped(square)
    eligible = [row for row in rows if row["latitude"] == ""
                or scope.contains_point(float(row["longitude"]), float(row["latitude"]), square, clipped)]
    if task["mode"] == "reference":
        status = "REFERENCE_VERIFIED"
    elif payload["ranked"] and cap is not None and len(rows) >= cap:
        status = "CAPPED"
    elif payload["ranked"]:
        status = "RANKED_RESPONSE_DONE"
    else:
        status = "SUCCEEDED" if eligible else "EMPTY_VERIFIED"
    return status, eligible, (len(rows), len(eligible), declared, complete, cap)


def refine(task, plan, scope, status, count, picked, seen):
    config = plan["contract"]["limits"]
    square = json.loads(task["square"])
    if (task["mode"] != "fixture" or not square or int(task["pass_no"]) >= config["passes"]
            or task["query_kind"] != "category"):
        return [], ""
    cause = "SATURATED" if status == "CAPPED" else "DENSITY" if count >= 3 else "LOCALITY" if picked else ""
    if not cause:
        return [], ""
    depth = int(task["depth"])
    if depth >= config["depth"]:
        return [], "DEPTH_LIMIT"
    source = {key: task[key] for key in ("source_id", "mode", "field", "required")}
    request = json.loads(task["request"])["kind"]
    rows = []
    if cause in {"SATURATED", "DENSITY"}:
        children = scope.children(square)
        if not children:
            return [], "MIN_CELL_SIZE"
        rows.extend(task_record(plan["plan_id"], source, task["category"], f"{task['cell_id']}/{number}", bounds,
                                scope.request(bounds, request), pass_no=int(task["pass_no"]) + 1,
                                depth=depth + 1, parent=task["task_id"]) for number, bounds in children)
    else:
        rows.extend(task_record(plan["plan_id"], source, task["category"], task["cell_id"], square,
                                scope.request(square, request), kind="locality", variant=item["value"],
                                language=item["language"], pass_no=int(task["pass_no"]) + 1,
                                depth=depth + 1, parent=task["task_id"]) for item in picked)
    return [row for row in rows if row["task_id"] not in seen], cause


def stored_result(target, task):
    folder = target / "results" / safe_id(task["task_id"])
    if not folder.exists():
        return None
    manifest = verify_directory(folder, RESULT_FILES, "adaptive-task")
    outcome, = read_csv(folder / "outcome.csv", OUTCOME)
    rows = read_csv(folder / "observations.csv", OBS)
    children = read_csv(folder / "children.csv", TASK)
    if (manifest["task_sha256"] != fingerprint(task) or outcome["task_id"] != task["task_id"]
            or len(rows) != int(outcome["in_scope"]) or any(child["parent"] != task["task_id"] for child in children)):
        raise InvalidData("Adaptive task result does not match its pinned frontier or outcome.")
    return outcome, rows, children


def commit_result(target, task, status, reason, observations, children, counts):
    stats = [str(value) if value is not None else "" for value in counts]
    result = dict(zip(OUTCOME, (task["task_id"], status, reason, *stats), strict=True))
    directory = target / "results" / task["task_id"]
    with staged_directory(directory) as stage:
        write_csv(stage / "observations.csv", OBS, observations)
        write_csv(stage / "children.csv", TASK, children)
        write_csv(stage / "outcome.csv", OUTCOME, [result])
        write_json(stage / "manifest.json", {"kind": "adaptive-task", "schema": 1, "task_sha256": fingerprint(task),
                   "files": {name: manifest_file(stage / name, csv_file=True) for name in RESULT_FILES}})
    return stored_result(target, task)


def frontier(target, seed):
    tasks, commits = {}, {}
    queue = deque(seed)
    while queue:
        task = queue.popleft()
        identity = task["task_id"]
        if identity in tasks:
            raise InvalidData("Adaptive frontier scheduled a repeated task identity.")
        tasks[identity] = task
        result = stored_result(target, task)
        if result:
            commits[identity] = result
            queue.extend(result[2])
    return tasks, commits


def ready_tasks(target, tasks, commits):
    result, deferred = defaultdict(list), []
    for row in tasks.values():
        if row["task_id"] in commits or row["plan_status"] != "PLANNED":
            continue
        attempts = events(target, row["task_id"])
        if attempts and attempts[-1]["next_retry"]:
            date = datetime.fromisoformat(attempts[-1]["next_retry"])
            if date > now():
                deferred.append(date)
                continue
        result[row["source_id"], row["category"]].append(row)
    return interleave(result.values()), deferred


def admission(target, task, settings, reserved_total, saved):
    prior = events(target, task["task_id"])
    if sum(row["state"] == "RESERVED" for row in prior) >= settings["max_attempts"]:
        return "FAILED", "EXHAUSTED_ATTEMPTS"
    budget = settings["disk_mib"] * 1024 ** 2
    estimate = 256 * 1024
    if saved + estimate > budget:
        return "BUDGET_STOPPED", "SAVED_DISK_LIMIT"
    try:
        reserve(target, task["task_id"], requests=int(task["cost"]), size=estimate,
                request_limit=settings["requests"], disk_floor=16 * 1024 ** 2,
                attempts_limit=settings["max_attempts"], reserved_total=reserved_total)
    except DiskBudget:
        return "BUDGET_STOPPED", "FREE_DISK_LIMIT"
    except InvalidData:
        return "BUDGET_STOPPED", "REQUEST_OR_ATTEMPT_LIMIT"
    return None


def audit(target, plan, scope, tasks, commits, *, stopped=None, artifacts=False):
    counts = Counter()
    unique = set()
    per_source = defaultdict(list)
    refined = {item["parent"] for item in tasks.values() if item["parent"] and item["query_kind"] == "category"}
    blocking = []
    journal = Counter()
    reserved_requests = 0
    table, spatial = [], []
    for task_id, task in tasks.items():
        history = events(target, task_id)
        for row in history:
            journal[row["state"]] += 1
            if row["state"] == "RESERVED":
                reserved_requests += int(row["requests"])
        result = commits.get(task_id)
        if result:
            status = result[0]["status"]
            unique.update((row["source_id"], row["external_id"]) for row in result[1])
            reason = result[0]["reason"]
        else:
            status = task["plan_status"]
            if status == "PLANNED":
                status = stopped or ("RETRY_WAIT" if history and history[-1]["next_retry"] else "PENDING")
            reason = history[-1]["reason"] if history else status
        counts[status] += 1
        leaf = task_id not in refined
        table.append(dict(zip(AUDIT_FIELDS, (task_id, task["source_id"], task["category"], task["cell_id"],
                                             status, reason, "YES" if leaf else "NO",
                                             len(result[1]) if result else 0), strict=True)))
        square = json.loads(task["square"])
        searchable_geometry = (square and task["query_kind"] == "category") or (
            task["mode"] in {"partition", "graph"} and scope.authority == "OFFICIAL_POLYGON")
        if artifacts and leaf and searchable_geometry:
            spatial.append({"type": "Feature", "id": task_id, "geometry": scope.outline(scope.clipped(square)),
                            "properties": {"source_id": task["source_id"], "category": task["category"],
                                           "cell_id": task["cell_id"], "status": status}})
        if task_id not in refined:
            per_source[task["source_id"], task["category"]].append((task, status))
            if task["required"] == "YES" and status in INCOMPLETE:
                blocking.append(status)
    coverage = []
    for (source, category), group in sorted(per_source.items()):
        denominator = scope.header()["target_area_m2"]
        completed = [scope.clipped(json.loads(task["square"])) for task, status in group
                     if status in SUCCESS and (task["mode"] in {"partition", "graph"}
                                               or task["query_kind"] == "category" and task["mode"] == "fixture")]
        area = round(unary_union(completed).area, 6) if completed else None
        if denominator is None:
            area = None
        coverage.append({"source_id": source, "category": category, "counts": dict(Counter(status for _, status in group)),
                         "verified_leaf_area_m2": area, "ward_area_m2": denominator,
                         "verified_area_ratio": min(1, round(area / denominator, 8)) if area is not None and denominator else None})
    status = "PARTIAL_WITH_GAPS" if blocking else "COMPLETE"
    verified = sum(counts[state] for state in SUCCESS | {"REFERENCE_VERIFIED", "RANKED_RESPONSE_DONE"})
    if not verified and blocking and not counts["PENDING"] and not counts["RETRY_WAIT"]:
        status = "FAILED"
    if not commits and not journal and not stopped:
        status = "PLANNED"
    report = {"outcome": status, "plan_id": plan["plan_id"], "scope": scope.authority,
            "counts": dict(counts), "coverage": coverage, "unique_source_observations": len(unique),
            "attempt_events": dict(journal), "reserved_requests": reserved_requests,
            "task_total": len(tasks), "authoritative_coverage": scope.authority == "OFFICIAL_POLYGON",
            "stop_reason": stopped, "import_ready": 0}
    if artifacts:
        revision = fingerprint({"report": report, "table": table, "spatial": spatial})
        folder = target / "audits" / revision
        if not folder.is_dir():
            with staged_directory(folder) as stage:
                write_csv(stage / "tasks.csv", AUDIT_FIELDS, table)
                write_json(stage / "leaf_coverage.geojson", {"type": "FeatureCollection", "features": spatial})
                write_json(stage / "report.json", report)
                write_json(stage / "manifest.json", {"kind": "adaptive-search-audit", "schema": 1,
                           "revision": revision,
                           "files": {name: manifest_file(stage / name, csv_file=name.endswith(".csv"))
                                     for name in ("tasks.csv", "leaf_coverage.geojson", "report.json")}})
        verify_directory(folder, {"tasks.csv": AUDIT_FIELDS, "leaf_coverage.geojson": None, "report.json": None},
                         "adaptive-search-audit")
        report["audit_bundle"] = str(folder)
    return report


def execute(root, config, plan_id, *, offline=False, read=download, hook=None):
    import terminal

    plan_id = safe_id(plan_id)
    pinned = root / "work" / "search" / plan_id
    target = root / "work" / "search_runs" / plan_id
    stopped = None
    with ward_lock(target / ".search.lock", plan_id):
        plan, seed = load_plan(pinned, config, check_current=True)
        quarantine_pending(root, target / "results", plan_id + "-search")
        contract = plan["contract"]
        settings = contract["limits"]
        scope = saved_scope(pinned, contract)
        timer = target / "run-clock.json"
        if not timer.exists():
            atomic_json(timer, {"started_at": now().isoformat()})
        deadline = datetime.fromisoformat(read_json(timer)["started_at"]) + timedelta(seconds=settings["runtime_s"])
        transport = None if (offline or contract["offline"]) else Transport(
            root, config=config, request_limit=settings["requests"], runtime=max(0, (deadline - now()).total_seconds()))
        tasks, commits = frontier(target, seed)
        reserved_total = sum(int(row["requests"]) for identity in tasks for row in events(target, identity)
                             if row["state"] == "RESERVED")
        retries = 0

        def check_interrupt():
            if terminal.interrupted:
                atomic_json(target / "interrupt.json", {"plan_id": plan_id, "recorded_at": now().isoformat(),
                                                       "resume": f"search resume --plan {plan_id}"})
                terminal.checkpoint()

        with ThreadPoolExecutor(max_workers=1) as network, ThreadPoolExecutor(max_workers=2) as cpu:
            while True:
                check_interrupt()
                if not any(task["plan_status"] == "PLANNED" and identity not in commits
                           for identity, task in tasks.items()):
                    break
                if now() >= deadline:
                    stopped = "TIME_STOPPED"
                    break
                due, deferred = ready_tasks(target, tasks, commits)
                wave = []
                opened_network, opened_cpu = 0, 0
                saved = sum(path.stat().st_size for folder in ("results", "events")
                            for path in (target / folder).rglob("*") if path.is_file())
                for task in due:
                    check_interrupt()
                    if now() >= deadline:
                        break
                    mode = task["mode"]
                    if (mode == "reference" and opened_network >= 1) or (mode != "reference" and opened_cpu >= 2):
                        continue
                    identity = task["task_id"]
                    if mode != "fixture":
                        purpose = "reference" if mode == "reference" else "canonical"
                        try:
                            authorize(task["source_id"], task["field"], "process", config=config, purpose=purpose)
                            if mode in {"partition", "graph"}:
                                for operation in ("retain", "derive"):
                                    authorize(task["source_id"], task["field"], operation, config=config)
                        except SourceBlocked:
                            commits[identity] = commit_result(target, task, "BLOCKED_POLICY", "CURRENT_POLICY_DENIED",
                                                              [], [], (0, 0, None, None, None))
                            wave.append((task, None))
                            terminal.progress("discovery", "BLOCKED_POLICY", source_id=task["source_id"], task_id=identity,
                                              known=len(tasks), finished=len(commits), retries=retries)
                            continue
                    if refused := admission(target, task, settings, reserved_total, saved):
                        commits[identity] = commit_result(target, task, refused[0], refused[1], [], [],
                                                          (0, 0, None, None, None))
                        wave.append((task, None))
                        terminal.progress("discovery", refused[0], source_id=task["source_id"], task_id=identity,
                                          known=len(tasks), finished=len(commits), retries=retries)
                        continue
                    reserved_total += int(task["cost"])
                    saved += 256 * 1024
                    if mode == "reference":
                        opened_network += 1
                        pool = network
                    else:
                        opened_cpu += 1
                        pool = cpu
                    wave.append((task, pool.submit(read, task, contract, config, scope, transport)))
                    if opened_cpu + opened_network >= 3:
                        break
                if not wave:
                    if deferred:
                        sleep(max(0, min((min(deferred) - now()).total_seconds(), (deadline - now()).total_seconds(), 2)))
                        continue
                    break
                for task, future in wave:
                    if future is None:
                        continue
                    identity = task["task_id"]
                    try:
                        while not wait((future,), timeout=0.2).done:
                            check_interrupt()
                        payload = future.result()
                        if hook:
                            hook("after_fetch", task)
                        if task["mode"] in {"partition", "graph"}:
                            authorize(task["source_id"], task["field"], "retain", config=config)
                        status, observations, scanned = reconcile(payload, task, scope)
                    except (ReadDeferred, TimeoutError, ConnectionError) as error:
                        retry = error.retry_at if isinstance(error, ReadDeferred) else now() + timedelta(seconds=2)
                        append_event(target, identity, "RETRYABLE", reason="TRANSIENT_SOURCE", next_retry=retry.isoformat())
                        retries += 1
                        terminal.progress("discovery", "RETRYABLE", source_id=task["source_id"], task_id=identity,
                                          known=len(tasks), finished=len(commits), retries=retries)
                        continue
                    except SourceBlocked:
                        commits[identity] = commit_result(target, task, "BLOCKED_SOURCE", "SOURCE_UNAVAILABLE",
                                                          [], [], (0, 0, None, None, None))
                        append_event(target, identity, "BLOCKED_POLICY", reason="SOURCE_UNAVAILABLE")
                        continue
                    except (InvalidData, OSError, TypeError, ValueError):
                        commits[identity] = commit_result(target, task, "FAILED", "SOURCE_SCHEMA_OR_IO_ERROR",
                                                          [], [], (0, 0, None, None, None))
                        append_event(target, identity, "FAILED_SCHEMA", reason="SOURCE_SCHEMA_OR_IO_ERROR")
                        continue
                    picked = contract["variants"] if status in SUCCESS and task["mode"] == "fixture" and scanned[1] else []
                    children, reason = refine(task, plan, scope, status, scanned[1], picked, tasks)
                    if status == "CAPPED" and not children and not reason:
                        reason = "PASS_OR_ADAPTER_LIMIT"
                    if len(tasks) + len(children) > settings["max_tasks"]:
                        children, reason = [], "FRONTIER_BUDGET_LIMIT"
                    tasks.update({child["task_id"]: child for child in children})
                    commits[identity] = commit_result(target, task, status, reason, observations, children, scanned)
                    if hook:
                        hook("after_commit", task)
                    append_event(target, identity, "EMPTY_VERIFIED" if status == "EMPTY_VERIFIED" else "SUCCEEDED",
                                 reason=status, shard=identity)
                    terminal.progress("discovery", status, source_id=task["source_id"], task_id=identity, known=len(tasks),
                                      finished=len(commits), retries=retries)
        check_interrupt()
        report = audit(target, plan, scope, tasks, commits, stopped=stopped, artifacts=True)
        atomic_json(target / "audit.json", report)
        terminal.progress("discovery", report["outcome"], known=len(tasks), finished=len(commits), retries=retries,
                          observations=sum(len(item[1]) for item in commits.values()),
                          unique=report["unique_source_observations"])
    return report


def status(root, config, plan_id):
    plan_id = safe_id(plan_id)
    pinned = root / "work" / "search" / plan_id
    target = root / "work" / "search_runs" / plan_id
    with ward_lock(target / ".search.lock"):
        plan, seed = load_plan(pinned, config, check_current=True)
        tasks, commits = frontier(target, seed)
        saved = target / "audit.json"
        stopped = read_json(saved).get("stop_reason") if saved.is_file() else None
        result = audit(target, plan, saved_scope(pinned, plan["contract"]), tasks, commits, stopped=stopped)
        if saved.is_file():
            previous = read_json(saved)
            bundle = Path(previous.get("audit_bundle", ""))
            if bundle.parent == target / "audits" and {k: v for k, v in previous.items() if k != "audit_bundle"} == result:
                verify_directory(bundle, {"tasks.csv": AUDIT_FIELDS, "leaf_coverage.geojson": None, "report.json": None},
                                 "adaptive-search-audit")
                result["audit_bundle"] = str(bundle)
        return result
