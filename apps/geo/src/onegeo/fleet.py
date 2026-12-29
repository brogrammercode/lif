"""Plan and coordinate explicit, bounded batches of local ward jobs."""

import json
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4

import terminal
from boundary_policy import SourceBlocked
from source_policy import authorize, https_url
from storage import (Busy, InvalidData, atomic_json, digest, local_path, manifest_file, read_csv, read_json,
                     safe_id, staged_directory, verify_directory, ward_lock, write_csv, write_json)
from ward_state import fingerprint


ASSIGNMENTS = ("ulb", "ward", "owner", "profile", "sources", "priority", "boundary_revision", "character",
               "evidence_url", "approval_id")
SELECTION = ("ulb", "ward", "spatial_bundle", "survey_bundle", "fixture_boundary", "observations")
MEMBER = ("ulb", "ward", "owner", "profile", "priority", "outcome", "reason", "run_id", "bundle",
          "bundle_sha256", "attempt", "elapsed_ms", "previous_bundle")
CHANGES = ("ulb", "ward", "entity_id", "change", "before", "after")
FILES = {"batch.csv": MEMBER, "refresh_changes.csv": CHANGES, "summary.json": None}
TERMINAL = {"COMPLETE", "FIXTURE_COMPLETE", "PARTIAL_WITH_GAPS", "BLOCKED", "CAPPED", "INVALID"}
SEVERITY = {"COMPLETE": 0, "FIXTURE_COMPLETE": 0, "PARTIAL_WITH_GAPS": 3, "PENDING": 3, "BUSY": 3,
            "CAPPED": 3, "INTERRUPTED": 3, "BLOCKED": 4, "INVALID": 5, "FAILED": 5}


def wards(values):
    result = []
    for item in values.split(","):
        match = re.fullmatch(r"([0-9]{1,4})(?:-([0-9]{1,4}))?", item.strip())
        if not match:
            raise InvalidData("Select explicit numeric ward IDs or ascending ranges, such as 01-03,07.")
        start, end = match.groups()
        if end is None:
            result.append(start)
            continue
        if int(start) > int(end) or int(end) - int(start) >= 100:
            raise InvalidData("Each range must be ascending and select at most 100 wards.")
        width = len(start) if start.startswith("0") else 0
        if end.startswith("0") and len(end) != width:
            raise InvalidData("Use consistent zero padding at both ends of a range.")
        result.extend(str(value).zfill(width) for value in range(int(start), int(end) + 1))
    return result


def selected(config, root, args):
    from jurisdiction import saved_wards

    if args.selection:
        if args.ulb or args.wards:
            raise InvalidData("Select a CSV or an explicit ULB and list/range.")
        rows = read_csv(local_path(args.selection), SELECTION)
    elif args.ulb and args.wards:
        rows = [dict.fromkeys(SELECTION, "") | {"ulb": args.ulb, "ward": ward} for ward in wards(args.wards)]
    else:
        raise InvalidData("Batch scope requires --selection or --ulb and --wards.")
    keys = [(row["ulb"], row["ward"]) for row in rows]
    if (not 1 <= len(keys) <= 100 or any(not re.fullmatch(r"[0-9]{1,12}", ulb) or
                                        not re.fullmatch(r"[0-9]{1,4}", ward) for ulb, ward in keys)
            or len({(int(ulb), int(ward)) for ulb, ward in keys}) != len(keys)):
        raise InvalidData("Select 1 to 100 distinct numeric ward scopes without duplicate padding variants.")
    if args.fixture:
        if any(row["spatial_bundle"] or row["survey_bundle"] or bool(row["fixture_boundary"]) != bool(row["observations"])
               for row in rows):
            raise InvalidData("Synthetic selection uses an optional fixture boundary and observations pair for each scope.")
        return [(row, {"owner": "fixture", "profile": args.profile, "priority": "50", "sources": "",
                       "boundary_revision": "", "character": "", "evidence_url": "", "approval_id": ""}, "")
                for row in rows]
    official, result = {}, []
    assignments = {}
    for item in read_csv(config / "batch_assignments.csv", ASSIGNMENTS):
        key = item["ulb"], item["ward"]
        if key in assignments:
            raise InvalidData("Duplicate scoped assignment. Resolve ownership before dispatch.")
        assignments[key] = item
    for row in rows:
        ulb, ward = row["ulb"], row["ward"]
        if ulb not in official:
            official[ulb] = saved_wards(root, config, ulb)
        registry = official[ulb]
        if not registry or ward not in {item["WARD_NO"] for item in registry["wards"]}:
            raise InvalidData("The exact ULB and ward must exist in the saved official registry. Sync and use its ward spelling.")
        if row["fixture_boundary"] or row["observations"]:
            raise InvalidData("Official batch selection cannot contain synthetic inputs.")
        assignment = assignments.get((ulb, ward), {})
        result.append((row, assignment, registry["revision"]))
    return result


def plan(root, config, args, engine):
    from search_plan import limits
    from spatial_state import verify

    if not 1 <= args.workers <= 4 or not 1 <= args.max_seconds <= 86400 or not 16 <= args.max_storage_mib <= 65536:
        raise InvalidData("Choose 1–4 workers, 1–86400 seconds and a 16–65536 MiB batch allocation.")
    if not args.fixture and args.workers > 1:
        raise InvalidData("Use one live worker until G8 confirms that higher concurrency is supportable.")
    prepared, allocated = [], 0
    for row, assignment, registry in sorted(selected(config, root, args), key=lambda part: (
            -int(part[1].get("priority") or 0), part[0]["ulb"], part[0]["ward"])):
        profile = assignment.get("profile", args.profile)
        budget = limits(config, profile)
        priority = int(assignment.get("priority") or 0)
        reason = ""
        if not args.fixture:
            if not assignment or not all(assignment.get(key) for key in
                                           ("owner", "approval_id", "evidence_url", "boundary_revision", "sources")):
                reason = "APPROVED_ASSIGNMENT_OR_BOUNDARY_MISSING"
            elif not row["spatial_bundle"]:
                reason = "PINNED_SPATIAL_BUNDLE_REQUIRED"
            else:
                safe_id(assignment["owner"])
                safe_id(assignment["approval_id"])
                https_url(assignment["evidence_url"])
                manifest, _ = verify(local_path(Path(row["spatial_bundle"])), config, root)
                scope = manifest["contract"]
                if (scope["ulb"], scope["ward"], scope["authority"], scope["pins"]["boundary"]) != (
                        row["ulb"], row["ward"], "OFFICIAL", assignment["boundary_revision"]):
                    raise InvalidData("The approved assignment and official spatial input use different scopes or revisions.")
                from identity_state import read_revision
                from identity_input import POLICY

                _, tables = read_revision(Path(scope["identity_bundle"]), config)
                approved = {safe_id(source) for source in assignment["sources"].split("|")}
                used = {item["source_id"] for item in tables["observations.csv"]}
                if not used <= approved:
                    reason = "SOURCE_NOT_IN_APPROVED_ASSIGNMENT"
                else:
                    for source in used:
                        authorize(source, POLICY.get(source, "supplemental"), "export", purpose="reference", config=config)
        if not 0 <= priority <= 100:
            raise InvalidData("Assignment priority must be between 0 and 100.")
        pins = {}
        for key in SELECTION[2:]:
            if row[key]:
                path = local_path(Path(row[key]))
                row[key] = str(path)
                pins[key] = digest(path / "manifest.json" if key.endswith("bundle") else path)
        allocation = 8 if args.fixture and not row["fixture_boundary"] else budget["disk_mib"]
        capped = not reason and allocated + allocation > args.max_storage_mib
        if not reason and not capped:
            allocated += allocation
        prepared.append({"scope": row, "owner": assignment.get("owner", ""), "profile": profile,
                         "priority": priority, "registry_revision": registry, "approval": assignment,
                         "pins": pins, "storage_mib": allocation, "ward_timeout": budget["runtime_s"] + 45,
                         "state": "BLOCKED" if reason else "CAPPED" if capped else "PENDING",
                         "reason": reason or ("GLOBAL_STORAGE_ALLOCATION_EXHAUSTED" if capped else "")})
    contract = {"engine": engine, "fixture": args.fixture, "workers": args.workers, "max_seconds": args.max_seconds,
                "max_storage_mib": args.max_storage_mib, "allocated_storage_mib": allocated,
                "max_provider_requests": 0, "members": prepared, "previous_batch": args.refresh_batch or ""}
    if args.refresh_batch:
        previous = load(root, args.refresh_batch)
        if previous["fixture"] != args.fixture:
            raise InvalidData("Batch refresh cannot change the evidence class.")
    return contract


def home(root, batch):
    return local_path(root / "work" / "ward_batches" / safe_id(batch))


def load(root, batch):
    saved = read_json(home(root, batch) / "plan.json")
    if saved["batch_id"] != batch or fingerprint(saved["contract"]) != saved["hash"]:
        raise InvalidData("Batch plan differs from its frozen contract.")
    return saved["contract"]


def create(root, contract):
    identifier = "ward-batch-" + uuid4().hex
    with staged_directory(home(root, identifier)) as stage:
        write_json(stage / "plan.json", {"batch_id": identifier, "contract": contract, "hash": fingerprint(contract)})
    return identifier


def fair(members):
    groups = defaultdict(deque)
    for member in members:
        groups[member["scope"]["ulb"]].append(member)
    while groups:
        for ulb in list(groups):
            yield groups[ulb].popleft()
            if not groups[ulb]:
                del groups[ulb]


def outcome(member, status, reason="", **fields):
    scope = member["scope"]
    return {key: str(value) for key, value in (dict.fromkeys(MEMBER, "") |
            {"ulb": scope["ulb"], "ward": scope["ward"], "profile": member["profile"], "owner": member["owner"],
             "priority": member["priority"], "outcome": status, "reason": reason} | fields).items()}


def worker(root, app, batch, member, previous, timeout):
    scope = member["scope"]
    for key, expected in member["pins"].items():
        path = Path(scope[key])
        if digest(path / "manifest.json" if key.endswith("bundle") else path) != expected:
            raise InvalidData("An approved batch input changed while queued.")
    # Each subprocess has its own terminal, startup state, locks and recovery journals.
    argv = [sys.executable, "-I", str(app / "src/onegeo/__main__.py"), "--root", str(root), "--offline",
            "--quiet", "--non-interactive"]
    if not member["registry_revision"] and not scope["fixture_boundary"]:
        argv += ["resume", "--run", previous["run_id"]]
    else:
        argv += ["run", "--ulb", scope["ulb"], "--ward", scope["ward"], "--profile", member["profile"]]
        if scope["fixture_boundary"]:
            argv += ["--fixture", "--category", "EDUCATION", "--category", "HEALTHCARE"]
        for key in SELECTION[2:]:
            if scope[key]:
                argv += ["--" + key.replace("_", "-"), scope[key]]
    deadline = monotonic() + timeout
    for attempt in range(3):
        with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8",
                              creationflags=subprocess.CREATE_NO_WINDOW) as child:
            try:
                while True:
                    terminal.checkpoint()
                    remaining = deadline - monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired("ward worker", timeout)
                    try:
                        stdout, _ = child.communicate(timeout=min(0.25, remaining))
                        break
                    except subprocess.TimeoutExpired:
                        continue
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.communicate()
        try:
            result = json.loads(stdout)
        except ValueError as error:
            raise InvalidData("Ward worker did not return a structured receipt.") from error
        if not isinstance(result, dict) or not isinstance(result.get("outcome"), str):
            raise InvalidData("Ward worker returned an invalid receipt.")
        if result["outcome"] == "WORKSPACE_BUSY":
            sleep(min(0.2 * (attempt + 1), max(0, deadline - monotonic())))
            continue
        if child.returncode not in (0, 3):
            if child.returncode == 4:
                raise SourceBlocked("Worker source permissions blocked dispatch.")
            if child.returncode == 5:
                raise OSError("Ward worker could not access its managed files.")
            raise InvalidData("Ward worker rejected the pinned job.")
        return result
    raise Busy("Shared local stage remained busy after bounded retries.")


def result_path(root, batch, member):
    scope = member["scope"]
    return home(root, batch) / "members" / (scope["ulb"] + "-" + scope["ward"] + ".json")


def previous_result(root, batch, member):
    path = result_path(root, batch, member)
    return read_json(path) if path.is_file() else {}


def verify_member(row, root):
    if not row.get("bundle"):
        return
    bundle = local_path(Path(row["bundle"]))
    if local_path(root) not in bundle.parents or digest(bundle / "manifest.json") != row["bundle_sha256"]:
        raise InvalidData("A committed ward bundle has changed or moved outside the batch workspace.")
    manifest = read_json(bundle / "manifest.json")
    if manifest["kind"] == "ward-quality-export":
        from ward_export import verify
        verified, _, _, _ = verify(bundle)
        scope = verified["contract"]
        if (scope["ulb"], scope["ward"]) != (row["ulb"], row["ward"]):
            raise InvalidData("A batch member points to a different ward.")
    else:
        from fixture import verify_bundle
        if bundle.parent.name != row["ward"] or bundle.parent.parent.name != row["ulb"]:
            raise InvalidData("A synthetic batch result points to a different ward.")
        verify_bundle(bundle, run_id=row["run_id"])


def dispatch_member(root, app, batch, member, prior, prior_bundle, timeout, run_ward=worker):
    scope = member["scope"]
    path = result_path(root, batch, member)
    path.parent.mkdir(exist_ok=True)
    lock = root / "work" / scope["ulb"] / scope["ward"] / ".batch-ward.lock"
    now = monotonic()
    attempt = int(prior.get("attempt") or 0) + 1
    started = dict(attempt=attempt, previous_bundle=prior_bundle, run_id=prior.get("run_id", ""))
    try:
        with ward_lock(lock, batch):
            if not started["run_id"] and not member["registry_revision"] and not scope["fixture_boundary"]:
                from fixture import create_run, plan_fixture
                run = create_run(root, scope["ulb"], scope["ward"], member["profile"],
                                 plan_fixture(app / "tests/fixtures/observations.csv"),
                                 pins=member["legacy_pins"])
                started["run_id"] = run.name
            atomic_json(path, outcome(member, "INTERRUPTED", "ATTEMPT_RESERVED", **started))
            result = run_ward(root, app, batch, member, started, timeout)
            status = result.get("outcome")
            if status not in {"COMPLETE", "FIXTURE_COMPLETE", "PARTIAL_WITH_GAPS"}:
                raise InvalidData("Unexpected ward job outcome.")
            saved = outcome(member, status, **(started | {"run_id": result["run_id"],
                "bundle": result["bundle"], "bundle_sha256": digest(Path(result["bundle"]) / "manifest.json"),
                "elapsed_ms": int((monotonic() - now) * 1000)}))
            verify_member(saved, root)
            atomic_json(path, saved)
            return saved
    except Busy:
        status, reason = "BUSY", "WARD_COORDINATOR_BUSY"
    except subprocess.TimeoutExpired:
        status, reason = "INTERRUPTED", "WARD_TIME_LIMIT_REACHED"
    except SourceBlocked:
        status, reason = "BLOCKED", "SOURCE_PERMISSION_OR_AVAILABILITY"
    except InvalidData:
        status, reason = "INVALID", "WARD_INPUT_OR_OUTPUT_INTEGRITY"
    except OSError:
        status, reason = "FAILED", "WARD_STORAGE_OR_WORKER_FAILURE"
    except KeyboardInterrupt:
        status, reason = "INTERRUPTED", "COOPERATIVE_BATCH_STOP"
    saved = outcome(member, status, reason, **started, elapsed_ms=int((monotonic() - now) * 1000))
    atomic_json(path, saved)
    return saved


def summary(root, batch, contract, results, *, write=False):
    counts = Counter(row["outcome"] for row in results)
    rollup = {"batch_id": batch, "scope": "FIXTURE" if contract["fixture"] else "OFFICIAL_ASSIGNMENTS",
              "outcome": "BATCH_COMPLETE" if all(SEVERITY[item] == 0 for item in counts) else "BATCH_PARTIAL",
              "exit_code": max(SEVERITY[item] for item in counts), "counts": dict(counts),
              "workers": contract["workers"], "members": len(results),
              "recovered": sum(int(row["attempt"] or 0) > 1 and SEVERITY[row["outcome"]] <= 3 and bool(row["bundle"])
                               for row in results),
              "elapsed_member_ms": sum(int(row["elapsed_ms"] or 0) for row in results),
              "allocated_storage_mib": contract["allocated_storage_mib"], "provider_request_cap": 0, "spend": 0,
              "previous_batch": contract["previous_batch"]}
    response = {**rollup, "results": results}
    if write:
        changes = refresh_changes(root, results)
        revision = fingerprint([rollup, results, changes])
        target = root / "output" / "ward_batches" / safe_id(batch) / revision
        if not target.is_dir():
            with staged_directory(target) as stage:
                write_csv(stage / "batch.csv", MEMBER, results)
                write_csv(stage / "refresh_changes.csv", CHANGES, changes)
                write_json(stage / "summary.json", rollup)
                write_json(stage / "manifest.json", {"schema": 1, "kind": "ward-batch-export", "revision": revision,
                    "files": {name: manifest_file(stage / name, csv_file=fields is not None) for name, fields in FILES.items()}})
        verify_summary(target, root)
        response.update(revision=revision, bundle=str(target))
        atomic_json(home(root, batch) / "latest.json", {"revision": revision, "bundle": str(target)})
    return response


def verify_summary(bundle, root):
    manifest = verify_directory(bundle, FILES, "ward-batch-export")
    report = read_json(bundle / "summary.json")
    rows = read_csv(bundle / "batch.csv", MEMBER)
    changes = read_csv(bundle / "refresh_changes.csv", CHANGES)
    if (fingerprint([report, rows, changes]) != bundle.name or manifest["revision"] != bundle.name
            or report["counts"] != dict(Counter(row["outcome"] for row in rows))
            or report["members"] != len({(row["ulb"], row["ward"]) for row in rows})):
        raise InvalidData("Batch manifest, row counts or revision do not agree.")
    for row in rows:
        verify_member(row, root)
    return report


def refresh_changes(root, results):
    from ward_export import compare

    changes = []
    for row in results:
        before, after = row["previous_bundle"], row["bundle"]
        if not before:
            continue
        previous = local_path(Path(before))
        if local_path(root) not in previous.parents:
            raise InvalidData("Previous batch output is outside the managed workspace.")
        prefix = {"ulb": row["ulb"], "ward": row["ward"], "before": previous.name,
                  "after": Path(after).name if after else ""}
        if not after or row["outcome"] not in {"COMPLETE", "FIXTURE_COMPLETE"}:
            changes.append({**prefix, "entity_id": "", "change": "PREVIOUS_EVIDENCE_RETAINED"})
        elif before == after:
            changes.append({**prefix, "entity_id": "", "change": "UNCHANGED"})
        elif all(read_json(Path(path) / "manifest.json")["kind"] == "ward-quality-export" for path in (before, after)):
            compared = compare(previous, Path(after))
            changes.extend({**prefix, "entity_id": item["entity_uuid"], "change": "|".join(item["changes"])}
                           for item in compared["changes"])
            if not compared["changes"]:
                changes.append({**prefix, "entity_id": "", "change": "UNCHANGED"})
        else:
            changes.append({**prefix, "entity_id": "", "change": "FIXTURE_ARTIFACT_REFRESHED"})
    return changes


def run(root, app, batch, *, engine=None, status_only=False, run_ward=worker):
    contract = load(root, batch)
    members = contract["members"]
    if status_only:
        return summary(root, batch, contract, [previous_result(root, batch, member)
                       or outcome(member, member["state"], member["reason"]) for member in members])
    if engine != contract["engine"]:
        raise InvalidData("Batch engine or configuration changed. Refresh explicitly with the same scopes.")
    with ward_lock(home(root, batch) / ".batch.lock", batch):
        terminal.bind(batch)
        clock = home(root, batch) / "clock.json"
        if not clock.is_file():
            atomic_json(clock, {"started": datetime.now(timezone.utc).isoformat()})
        elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(read_json(clock)["started"])).total_seconds()
        deadline = monotonic() + max(0, contract["max_seconds"] - elapsed)
        if contract["fixture"] and any(not member["scope"]["fixture_boundary"] for member in members):
            from run_ledger import pin_inputs
            pins = pin_inputs(root, app / "config")
            queue = deque(fair([member | {"legacy_pins": pins} for member in members]))
        else:
            queue = deque(fair(members))
        reports, active = {}, {}
        interrupted = False
        with ThreadPoolExecutor(max_workers=contract["workers"]) as pool:
            while queue or active:
                while queue and len(active) < contract["workers"]:
                    member = queue.popleft()
                    scope = member["scope"]
                    key = scope["ulb"], scope["ward"]
                    prior = previous_result(root, batch, member)
                    prior_batch = contract["previous_batch"]
                    previous = previous_result(root, prior_batch, member) if prior_batch else {}
                    previous_bundle = previous.get("bundle", "") or previous.get("previous_bundle", "")
                    remaining = deadline - monotonic()
                    if prior.get("outcome") in TERMINAL:
                        verify_member(prior, root)
                        reports[key] = prior
                    elif member["state"] != "PENDING":
                        reports[key] = outcome(member, member["state"], member["reason"], previous_bundle=previous_bundle)
                    elif terminal.interrupted or remaining <= 0:
                        interrupted |= terminal.interrupted
                        reports[key] = outcome(member, "INTERRUPTED" if terminal.interrupted else "CAPPED",
                                               "BATCH_STOPPED" if terminal.interrupted else "GLOBAL_RUNTIME_EXHAUSTED",
                                               attempt=prior.get("attempt", ""), previous_bundle=previous_bundle)
                    elif shutil.disk_usage(root).free < (member["storage_mib"] + 16) * 1024 ** 2:
                        reports[key] = outcome(member, "CAPPED", "WORKSPACE_FREE_STORAGE_EXHAUSTED",
                                               previous_bundle=previous_bundle)
                    else:
                        future = pool.submit(dispatch_member, root, app, batch, member, prior, previous_bundle,
                                             min(member["ward_timeout"], remaining), run_ward)
                        active[future] = key
                if active:
                    completed, _ = wait(active, timeout=0.2, return_when=FIRST_COMPLETED)
                    for future in completed:
                        key = active.pop(future)
                        reports[key] = future.result()
                        terminal.progress("batch", reports[key]["outcome"], known=len(members), finished=len(reports))
        ordered = [reports[member["scope"]["ulb"], member["scope"]["ward"]] for member in members]
        response = summary(root, batch, contract, ordered, write=True)
        if interrupted or terminal.interrupted:
            raise KeyboardInterrupt
        return response
