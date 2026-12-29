"""Immutable per-attempt CSV events and input snapshots."""

import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from state_schema import EVENTS, TABLES, timestamp
from storage import InvalidData, copy_sync, digest, manifest_file, read_csv, safe_id, staged_directory, ward_lock, write_csv, write_json
from ward_state import fingerprint


EVENT_FIELDS = TABLES["task_events.csv"]
CONFIG = Path(__file__).resolve().parents[2] / "config"


class DiskBudget(OSError):
    """The managed drive cannot accommodate a task reservation."""


def pin_inputs(root, config, defaults=None):
    groups = {
        "registry": {name: config / name for name in
                     ("wards.csv", "boundary_inputs.csv", "jurisdictions.csv", "boundary_provenance.csv",
                      "discovery_inputs.csv")},
        "sources": {name: config / name for name in
                    ("sources.csv", "boundary_policies.csv", "source_capabilities.csv", "field_policies.csv",
                     "source_schemas.json", "government_layers.csv", "browser_flows.csv", "civic_documents.csv",
                     "supplemental_sources.csv", "supplemental_documents.csv", "search_sources.csv",
                     "search_profiles.json")},
        "inputs": {"taxonomy.csv": config / "taxonomy.csv", "default.json": defaults or config / "default.json"},
    }
    pins = {"csv_schema": 2}
    for group, files in groups.items():
        records = {name: manifest_file(path, csv_file=name.endswith(".csv")) for name, path in files.items()}
        revision = fingerprint(records)
        parent = root / group if group != "inputs" else root / "sources"
        target = parent / revision
        with ward_lock(parent / ".input.lock", group):
            if not target.exists():
                with staged_directory(target) as stage:
                    for name, path in files.items():
                        if digest(path) != records[name]["sha256"]:
                            raise InvalidData("Input changed while pinning revisions.")
                        copy_sync(path, stage / name)
                    if any(manifest_file(stage / name, csv_file=name.endswith(".csv")) != records[name]
                           for name in files):
                        raise InvalidData("Input changed during snapshot copy.")
                    write_json(stage / "manifest.json", {"kind": "run-inputs", "schema": 1, "files": records})
        pins[group] = {"revision": revision, "files": records}
    validate_pins(root, pins)
    return pins


def validate_pins(root, pins):
    if pins.get("csv_schema") != 2:
        raise InvalidData("Saved run uses an unsupported state contract.")
    for group in ("registry", "sources", "inputs"):
        pin = pins[group]
        target = root / ("sources" if group == "inputs" else group) / safe_id(pin["revision"])
        from storage import read_json

        manifest = read_json(target / "manifest.json")
        if (manifest.get("kind") != "run-inputs" or manifest.get("schema") != 1
                or manifest.get("files") != pin["files"] or fingerprint(pin["files"]) != pin["revision"]):
            raise InvalidData("Saved input snapshot has changed.")
        if {item.name for item in target.iterdir()} != {*pin["files"], "manifest.json"}:
            raise InvalidData("Saved input snapshot has unexpected files.")
        for name, record in pin["files"].items():
            safe_id(name.rsplit(".", 1)[0])
            if digest(target / name) != record["sha256"]:
                raise InvalidData("Saved input snapshot hash mismatch.")


def events(run, task_id):
    folder = run / "events" / safe_id(task_id)
    rows = []
    for path in sorted(folder.glob("event-*.csv")):
        row, = read_csv(path, EVENT_FIELDS)
        if row["task_id"] != task_id or row["sequence"] != str(len(rows) + 1) or path.stem != row["event_id"]:
            raise InvalidData("Task event has broken identity or sequence.")
        rows.append(row)
    return rows


def append_event(run, task_id, state, *, reason="", shard="", requests=0, size=0, next_retry=""):
    if state not in EVENTS or (next_retry and state != "RETRYABLE"):
        raise InvalidData("Invalid task event state.")
    if next_retry:
        timestamp(next_retry)
    previous = events(run, task_id)
    sequence = len(previous) + 1
    attempt = sum(row["state"] == "RESERVED" for row in previous) + int(state == "RESERVED")
    event_id = f"event-{sequence:08d}"
    folder = run / "events" / safe_id(task_id)
    folder.mkdir(parents=True, exist_ok=True)
    temporary = folder / ".event.tmp"
    temporary.unlink(missing_ok=True)
    row = {"event_id": event_id, "task_id": task_id, "attempt": str(attempt),
           "sequence": str(sequence), "state": state, "reason": reason, "shard": shard,
           "next_retry": next_retry, "requests": str(requests), "bytes": str(size)}
    write_csv(temporary, EVENT_FIELDS, [row])
    temporary.rename(folder / f"{event_id}.csv")
    return row


def reserve(run, task_id, *, requests, size, request_limit, disk_floor, attempts_limit=3, reserved_total=None):
    if (any(type(value) is not int or value < 0 for value in (requests, size, request_limit, disk_floor))
            or (reserved_total is not None and (type(reserved_total) is not int or reserved_total < 0))
            or not isinstance(attempts_limit, int) or attempts_limit < 1):
        raise InvalidData("Resource limits and reservation sizes must be nonnegative integers.")
    previous = events(run, task_id)
    if previous and previous[-1]["state"] == "RESERVED":
        append_event(run, task_id, "UNCERTAIN", reason="STOPPED_AFTER_RESERVATION")
    if previous and previous[-1]["state"] in {"SUCCEEDED", "EMPTY_VERIFIED", "BLOCKED_POLICY", "FAILED_SCHEMA"}:
        raise InvalidData("Terminal task cannot be replayed.")
    if previous and previous[-1]["next_retry"] and timestamp(previous[-1]["next_retry"]) > datetime.now(timezone.utc):
        raise InvalidData("Task retry is not due.")
    if reserved_total is None:
        all_rows = [row for folder in (run / "events").glob("*") for row in events(run, folder.name)]
        reserved_total = sum(int(row["requests"]) for row in all_rows if row["state"] == "RESERVED")
    if (reserved_total + requests > request_limit
            or sum(row["state"] == "RESERVED" for row in previous) >= attempts_limit):
        raise InvalidData("Task cannot dispatch within its saved request or attempt budget.")
    if shutil.disk_usage(run).free < disk_floor + size:
        raise DiskBudget("Insufficient managed disk space for the reserved task.")
    return append_event(run, task_id, "RESERVED", requests=requests, size=size)


def dispatch_read(run, task_id, read, persist, *, eligible, size, request_limit, disk_floor, requests=1):
    """Call an eligible repeatable read after reservation, then commit its outcome."""
    if not eligible:
        append_event(run, task_id, "BLOCKED_POLICY", reason="SOURCE_POLICY_DENIED")
        return "BLOCKED_POLICY"
    reservation = reserve(run, task_id, requests=requests, size=size,
                          request_limit=request_limit, disk_floor=disk_floor)
    try:
        result = read()
    except (TimeoutError, ConnectionError):
        retry_at = (datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat()
        append_event(run, task_id, "RETRYABLE", reason="TRANSIENT_READ_FAILURE", next_retry=retry_at)
        return "RETRYABLE"
    try:
        shard = persist(result, reservation)
    except InvalidData:
        append_event(run, task_id, "FAILED_SCHEMA", reason="REJECTED_SOURCE_RESPONSE")
        return "FAILED_SCHEMA"
    state = "SUCCEEDED" if shard else "EMPTY_VERIFIED"
    append_event(run, task_id, state, shard=shard or "")
    return state
