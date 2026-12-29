"""Offline vertical slice. Every artifact remains explicitly synthetic."""

from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid4, uuid5

from run_ledger import CONFIG, append_event, dispatch_read, events, pin_inputs, validate_pins
from state_schema import TABLES
from ward_state import commit, current, fingerprint, revisions, select, ward_root

from storage import (
    Busy, InvalidData, atomic_json, digest, local_path, manifest_file, read_csv, read_json, safe_id,
    staged_directory, verify_directory, ward_lock, write_csv, write_json,
)


INPUT_FIELDS = ("task_id", "poi_id", "name", "name_hi", "category")
MASTER_FIELDS = tuple(
    "poi_id ulb_code target_ward_no name name_hi aliases category subcategory "
    "feature_type latitude longitude coordinate_source ward_status field_verification "
    "address source source_id source_url source_record_date retrieved_at maps_lookup_url "
    "remarks import_ready survey_anchor_name survey_anchor_latitude survey_anchor_longitude "
    "survey_anchor_type survey_anchor_ward_status survey_anchor_source_url "
    "survey_anchor_relation_source_url survey_next_action".split()
)
TASK_FILES = {"observation.csv": INPUT_FIELDS}
EXPORT_FILES = {"catalogue.csv": MASTER_FIELDS, "import_ready.csv": MASTER_FIELDS}


def plan_fixture(path):
    rows = read_csv(path, INPUT_FIELDS)
    for field in ("task_id", "poi_id"):
        values = [safe_id(row[field]) for row in rows]
        if not values or len({value.casefold() for value in values}) != len(values):
            raise InvalidData(f"Missing or duplicate fixture {field}")
    return rows


def find_run(root, run_id):
    paths = list((root / "work").glob(f"*/*/{safe_id(run_id)}"))
    if len(paths) != 1:
        raise InvalidData(f"Expected one saved run for {run_id}, found {len(paths)}")
    return local_path(paths[0])


def metadata(run):
    value = read_json(run / "manifest.json")
    expected = {"schema": 1, "kind": "fixture-run", "run_id": run.name,
                "ulb": run.parent.parent.name, "ward": run.parent.name}
    if not isinstance(value, dict) or any(value.get(key) != item for key, item in expected.items()):
        raise InvalidData("Saved run identity does not match its path.")
    if value.get("plan_sha256") != digest(run / "plan.csv"):
        raise InvalidData("Saved plan checksum failed.")
    return value


def create_run(root, ulb, ward, profile, rows, *, pins=None, mode="fixture"):
    pins = pins or pin_inputs(root, CONFIG)
    run = root / "work" / safe_id(ulb) / safe_id(ward) / f"{mode}-{uuid4().hex}"
    with staged_directory(run) as stage:
        (stage / "sessions").mkdir()
        (stage / "scratch").mkdir()
        write_csv(stage / "plan.csv", INPUT_FIELDS, rows)
        write_json(stage / "manifest.json", {
            "schema": 1, "kind": "fixture-run", "run_id": run.name, "ulb": ulb,
            "ward": ward, "profile": profile, "plan_sha256": digest(stage / "plan.csv"),
            "mode": mode, "pins": pins, "created_at": datetime.now(timezone.utc).isoformat(),
        })
    return run


def matching_runs(root, ulb, ward, profile, rows, pins, mode):
    folder = local_path(root / "work" / ulb / ward)
    matches = []
    for candidate in sorted(folder.glob(f"{mode}-*")):
        info = metadata(candidate)
        if (info["profile"] == profile and info.get("pins") == pins
                and not (candidate / "completed.json").exists()
                and read_csv(candidate / "plan.csv", INPUT_FIELDS) == rows):
            matches.append(candidate)
    return matches


def task_result(run, row):
    target = local_path(run / "tasks" / row["task_id"])
    record = verify_directory(target, TASK_FILES, "fixture-task")
    if record.get("task_id") != row["task_id"] or record.get("run_id") != run.name:
        raise InvalidData("Committed task identity disagrees with the plan.")
    if "input_pins" in record and (
        record["input_pins"] != fingerprint(metadata(run).get("pins", {}))
        or record.get("outcome") != "SUCCEEDED"
        or record.get("attempt") not in {event["attempt"] for event in events(run, row["task_id"])
                                         if event["state"] == "RESERVED"}
    ):
        raise InvalidData("Task shard does not match its input revision and reservation.")
    if read_csv(target / "observation.csv", INPUT_FIELDS) != [row]:
        raise InvalidData("Committed observation disagrees with the plan.")


def export_run(root, run, info, rows):
    target = local_path(root / "output" / info["ulb"] / info["ward"] / run.name)
    master = [{
        "poi_id": row["poi_id"], "ulb_code": info["ulb"], "target_ward_no": info["ward"],
        "name": row["name"], "name_hi": row["name_hi"], "category": row["category"],
        "ward_status": "UNVERIFIED", "field_verification": "PENDING", "source": "SYNTHETIC",
        "source_id": row["task_id"], "remarks": "Offline fixture", "import_ready": "NO",
    } for row in rows]
    if not target.exists():
        with staged_directory(target) as stage:
            write_csv(stage / "catalogue.csv", MASTER_FIELDS, master)
            write_csv(stage / "import_ready.csv", MASTER_FIELDS, [])
            write_json(stage / "manifest.json", {
                "schema": 1, "kind": "fixture-export", "run_id": run.name,
                "synthetic": True, "plan_sha256": info["plan_sha256"],
                "files": {name: manifest_file(stage / name, csv_file=True) for name in EXPORT_FILES},
            })
    verify_bundle(target, run_id=run.name, plan_hash=info["plan_sha256"])
    expected = [{field: row.get(field, "") for field in MASTER_FIELDS} for row in master]
    if read_csv(target / "catalogue.csv", MASTER_FIELDS) != expected:
        raise InvalidData("Committed export disagrees with the verified tasks.")
    return target


def verify_bundle(path, *, run_id=None, plan_hash=None):
    info = verify_directory(path, EXPORT_FILES, "fixture-export")
    if (info.get("synthetic") is not True
            or (run_id is not None and info.get("run_id") != run_id)
            or (plan_hash is not None and info.get("plan_sha256") != plan_hash)
            or info["files"]["import_ready.csv"]["rows"] != 0):
        raise InvalidData("Invalid fixture export eligibility or provenance.")
    if any(row["import_ready"] != "NO" or row["source"] != "SYNTHETIC"
           for row in read_csv(path / "catalogue.csv", MASTER_FIELDS)):
        raise InvalidData("Missing synthetic or ineligible label on exported fixture row.")
    return info


def commit_fixture_snapshot(root, run, info, rows):
    folder = ward_root(root, info["ulb"], info["ward"])
    with ward_lock(folder / ".coordinator.lock", run.name):
        quarantine_pending(root, folder / "revisions", run.name + "-state")
        head = current(folder)
        matches = {revision: manifest for revision, manifest in revisions(folder).items()
                   if manifest["run_id"] == run.name}
        if len(matches) > 1:
            raise InvalidData("Several state revisions claim the same run.")
        if matches:
            revision, manifest = next(iter(matches.items()))
            if head == manifest["parent"] and not (run / "completed.json").exists():
                select(folder, revision)
            return revision
        tables = {name: [] for name in TABLES}
        source_revision = info["plan_sha256"]
        seen_at = info.get("created_at", "2000-01-01T00:00:00Z")
        for row in rows:
            task = row["task_id"]
            entity = str(uuid5(NAMESPACE_URL, f"onegeo-fixture:{info['ulb']}:{row['poi_id']}"))
            tables["entities.csv"].append({"entity_id": entity, "ulb": info["ulb"],
                "ward": info["ward"], "name": row["name"], "category": row["category"], "status": "ACTIVE"})
            tables["aliases.csv"].append({"namespace": "fixture", "external_id": row["poi_id"], "entity_id": entity})
            tables["evidence.csv"].append({"evidence_id": task, "source_id": "fixture",
                "source_revision": source_revision, "source_url": "", "retrieved_at": seen_at,
                "policy_revision": "synthetic", "expires_at": "",
                "payload_sha256": digest(run / "tasks" / task / "observation.csv")})
            tables["observations.csv"].append({"observation_id": task, "entity_id": entity,
                "evidence_id": task, "external_id": row["poi_id"], "observed_name": row["name"],
                "observed_name_hi": row["name_hi"], "field_lineage": task})
            tables["plan.csv"].append({"task_id": task, "ulb": info["ulb"], "ward": info["ward"],
                "cell": "fixture", "category": row["category"], "source_id": "fixture",
                "query": "read-fixture", "input_revision": source_revision})
            tables["coverage.csv"].append({"task_id": task, "state": "SUCCEEDED", "result_count": "1"})
            tables["task_events.csv"].extend(
                {**event, "event_id": f"{task}-{event['sequence']}"} for event in events(run, task)
            )
        return commit(folder, run.name, tables, info.get("pins", {}), synthetic=True)


def quarantine_pending(root, folder, label):
    for partial in local_path(folder).glob(".pending-*"):
        target = local_path(root / "quarantine" / f"{label}-{partial.name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        local_path(partial).rename(target)


def quarantine_task(root, run, target):
    quarantine = local_path(root / "quarantine" / f"{run.name}-{target.name}")
    quarantine.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.rename(quarantine)
    return quarantine


def execute(root, run, progress, *, export_only=False):
    with ward_lock(run.parent / ".coordinator.lock", run.name):
        session = run / "sessions" / f"{uuid4().hex}.json"
        session.parent.mkdir(exist_ok=True)
        write_json(session, {"run_id": run.name, "started_at": datetime.now(timezone.utc).isoformat(),
                             "operation": "export" if export_only else "execute"})
        try:
            return execute_locked(root, run, progress, export_only=export_only)
        except KeyboardInterrupt:
            atomic_json(run / "interrupt.json", {
                "run_id": run.name, "recorded_at": datetime.now(timezone.utc).isoformat(),
                "resume": f"resume --run {run.name}",
            })
            raise


def execute_locked(root, run, progress, *, export_only):
    from terminal import checkpoint, progress as terminal_progress

    info = metadata(run)
    if "pins" in info:
        validate_pins(root, info["pins"])
    if info.get("mode") == "live":
        if export_only:
            raise Busy("The live run is blocked before an eligible boundary is available.")
        if not (run / "blocked.json").exists():
            atomic_json(run / "blocked.json", {"reason": "OFFICIAL_BOUNDARY_OR_SOURCE_POLICY_UNVERIFIED"})
        return {"run_id": run.name, "outcome": "SOURCE_BLOCKED", "ulb": info["ulb"],
                "ward": info["ward"], "reason": "Official polygon and source rights are unverified."}
    rows = plan_fixture(run / "plan.csv")
    if not export_only:
        quarantine_pending(root, run / "tasks", run.name)
        quarantine_pending(root, root / "output" / info["ulb"] / info["ward"], run.name + "-export")
    committed = 0
    accounted = 0
    for row in rows:
        checkpoint()
        target = local_path(run / "tasks" / row["task_id"])
        ledger = events(run, row["task_id"])
        if ledger and ledger[-1]["state"] == "FAILED_SCHEMA":
            quarantine_task(root, run, target)
            raise InvalidData("Task contains a quarantined terminal schema failure.")
        if target.exists():
            try:
                task_result(run, row)
            except (FileNotFoundError, ValueError) as error:
                append_event(run, row["task_id"], "FAILED_SCHEMA", reason="QUARANTINED_SHARD")
                quarantine = quarantine_task(root, run, target)
                raise InvalidData(f"Invalid synthetic task moved to {quarantine}") from error
            if not ledger or ledger[-1]["state"] != "SUCCEEDED":
                append_event(run, row["task_id"], "SUCCEEDED", shard=row["task_id"])
            accounted += 1
            continue
        if export_only:
            raise Busy(f"Run has pending tasks. Resume {run.name} before export.")
        outcome = dispatch_read(run, row["task_id"], lambda: row,
                                lambda observation, reservation: commit_fixture_task(
                                    run, target, info, observation, reservation),
                                eligible=True, requests=0, request_limit=0,
                                size=65536, disk_floor=1048576)
        if outcome != "SUCCEEDED":
            raise InvalidData(f"Fixture task {row['task_id']} ended with {outcome}.")
        committed += 1
        accounted += 1
        progress(f"Committed {row['task_id']} ({run.name})")
        terminal_progress("fixture", "COMMITTED", task_id=row["task_id"], known=len(rows), finished=accounted,
                          retries=max(0, sum(event["state"] == "RESERVED" for event in ledger)),
                          observations=accounted)
    checkpoint()
    revision = commit_fixture_snapshot(root, run, info, rows)
    bundle = export_run(root, run, info, rows)
    if not (run / "completed.json").exists():
        atomic_json(run / "completed.json", {"revision": revision, "export_sha256": digest(bundle / "manifest.json")})
    terminal_progress("export", "COMPLETE", known=len(rows), finished=accounted, observations=accounted, canonical=len(rows))
    return {"run_id": run.name, "outcome": "FIXTURE_COMPLETE", "bundle": str(bundle),
            "tasks": len(rows), "new_commits": committed, "revision": revision, "import_ready": 0}


def commit_fixture_task(run, target, info, row, reservation):
    with staged_directory(target) as stage:
        write_csv(stage / "observation.csv", INPUT_FIELDS, [row])
        write_json(stage / "manifest.json", {
            "schema": 1, "kind": "fixture-task", "task_id": row["task_id"], "run_id": run.name,
            "attempt": reservation["attempt"], "outcome": "SUCCEEDED",
            "input_pins": fingerprint(info.get("pins", {})),
            "files": {"observation.csv": manifest_file(stage / "observation.csv", csv_file=True)},
        })
    task_result(run, row)
    return row["task_id"]


def status(root, run):
    info = metadata(run)
    if info.get("mode") == "live":
        return {**info, "outcome": "SOURCE_BLOCKED" if (run / "blocked.json").exists() else "PLANNED",
                "bundle": None}
    rows = plan_fixture(run / "plan.csv")
    committed = []
    for row in rows:
        if local_path(run / "tasks" / row["task_id"]).is_dir():
            task_result(run, row)
            committed.append(row["task_id"])
    bundle = local_path(root / "output" / info["ulb"] / info["ward"] / run.name)
    exported = bundle.is_dir()
    if exported:
        verify_bundle(bundle, run_id=run.name, plan_hash=info["plan_sha256"])
    return {**info, "tasks": len(rows), "committed_tasks": committed,
            "pending_tasks": [row["task_id"] for row in rows if row["task_id"] not in committed],
            "bundle": str(bundle) if exported else None,
            "task_events": [event for row in rows for event in events(run, row["task_id"])]}
