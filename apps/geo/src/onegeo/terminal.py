"""Progress, structured results, local event history and cooperative Windows interruption."""

import csv
import json
import os
import re
import signal
import sys
from datetime import datetime, timezone
from time import monotonic
from threading import Timer
from uuid import uuid4

from storage import InvalidData, local_path, read_csv, safe_id, staged_directory, write_csv


FIELDS = ("event_id", "utc", "run_id", "stage", "source_id", "task_id", "status", "known_tasks",
          "finished_tasks", "retries", "observations", "unique_observations", "canonical", "elapsed_ms")
LEGACY_FIELDS = tuple(key for key in FIELDS if key != "unique_observations")
ERRORS = {2: ("INVALID_INPUT", "Check command help, scope and pinned paths."),
          3: ("PARTIAL_WITH_GAPS", "Inspect the saved tasks and gates. Resume only eligible work."),
          4: ("SOURCE_BLOCKED", "Check current permissions and availability using source and boundary commands."),
          5: ("ENGINE_FAILURE", "Check local storage and the latest durable checkpoint."),
          130: ("INTERRUPTED", "Resume the saved job ID to reuse committed tasks.")}
ALLOWED_STAGES = {"job", "boundary", "sources", "discovery", "identity", "spatial", "quality", "export", "fixture", "batch"}
active = None
interrupted = False


def control_signal(_signum, _frame):
    global interrupted
    if interrupted:
        os._exit(130)
    interrupted = True
    grace = Timer(8, os._exit, args=(130,))
    grace.daemon = True
    grace.start()


def install_signals():
    global interrupted
    interrupted = False
    signal.signal(signal.SIGINT, control_signal)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, control_signal)


def checkpoint():
    if interrupted:
        raise KeyboardInterrupt


def safe_display(value):
    text = re.sub(r"(?i)\b(authorization|proxy-authorization|cookie|set-cookie)\s*[:=][^\r\n]*",
                  r"\1=[redacted]", str(value))
    text = re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", text)
    text = re.sub(r"(https?://[^\s?]+)\?[^\s]*", r"\1?[redacted]", text, flags=re.I)
    text = re.sub(r"(?i)(authorization|password|token|api[_-]?key|cookie)(\s*[:=]\s*)\S+", r"\1\2[redacted]", text)
    return text[:900]


class Terminal:
    def __init__(self, options, stderr=None):
        self.stderr = stderr if stderr is not None else sys.stderr
        self.mode = options.display_format
        self.quiet = options.quiet
        self.verbose = options.verbose
        self.rich = self.stderr.isatty() and not options.no_color and os.environ.get("TERM") != "dumb"
        self.root = options.root
        self.run_id = None
        self.started = monotonic()
        self.rendered = 0.0
        self.line = False
        self.invocation = uuid4().hex
        self.seq = 0

    def bind(self, run_id):
        self.run_id = safe_id(run_id)
        self.event("job", "STARTED")

    def message(self, message):
        if not self.quiet:
            self.finish_line()
            print(safe_display(message), file=self.stderr, flush=True)

    def finish_line(self):
        if self.line:
            print(file=self.stderr, flush=True)
            self.line = False

    def event(self, stage, status, *, source_id="", task_id="", known="", finished="", retries="", observations="",
              unique="", canonical=""):
        if stage not in ALLOWED_STAGES:
            raise InvalidData("Unknown terminal progress stage.")
        self.seq += 1
        elapsed = int((monotonic() - self.started) * 1000)
        stamp = datetime.now(timezone.utc).isoformat()
        if self.run_id:
            folder = local_path(self.root / "work" / "terminal_events" / self.run_id / self.invocation)
            identifier = f"{self.seq:08d}"
            row = dict(zip(FIELDS, (identifier, stamp, self.run_id, stage, safe_id(source_id) if source_id else "",
                safe_id(task_id) if task_id else "", safe_id(status), str(known), str(finished), str(retries),
                str(observations), str(unique), str(canonical), str(elapsed)), strict=True))
            with staged_directory(folder / identifier) as temporary:
                write_csv(temporary / "event.csv", FIELDS, [row])
        terminal_now = monotonic()
        if self.quiet or (self.rich and terminal_now - self.rendered < 0.2 and status not in {"COMPLETE", "INTERRUPTED"}):
            return
        text = f"{stage} {status.lower()} | {elapsed / 1000:.1f}s"
        if known != "":
            text += f" | {finished}/{known} known tasks"
            if stage == "discovery":
                text += " (dynamic)"
        if retries != "":
            text += f" | {retries} retries"
        if observations != "":
            text += f" | {observations} observations"
        if unique != "":
            text += f" | {unique} unique source observations"
        if canonical != "":
            text += f" | {canonical} canonical"
        if self.verbose and task_id:
            text += f" | {task_id}"
        if self.rich:
            print("\r\x1b[2K" + text, end="", file=self.stderr, flush=True)
            self.line = True
        else:
            self.message(text)
        self.rendered = terminal_now


def progress(stage, status, **values):
    if active is not None:
        active.event(stage, status, **values)


def bind(run_id):
    if active is not None:
        active.bind(run_id)


def instant(value):
    try:
        stamp = datetime.fromisoformat(value)
        if stamp.tzinfo is None:
            raise ValueError
        return stamp.astimezone(timezone.utc)
    except (ValueError, TypeError) as error:
        raise InvalidData("Filter time requires an ISO 8601 timestamp with a timezone.") from error


def history(root, run, *, stage=None, source=None, status=None, since=None, limit=50, offset=0, tail=False):
    if not 1 <= limit <= 500 or not 0 <= offset <= 100_000:
        raise InvalidData("Use a log page limit from 1 to 500 and a bounded offset.")
    for value in (source, status):
        if value:
            safe_id(value)
    after = instant(since) if since else None
    folder = local_path(root / "work" / "terminal_events" / safe_id(run))
    if not folder.is_dir():
        raise InvalidData("No terminal events are saved for this run ID.")
    selected = []
    for leaf in folder.glob("*/*/event.csv"):
        row, = read_csv(leaf)
        if tuple(row) not in {FIELDS, LEGACY_FIELDS}:
            raise InvalidData("Terminal event schema changed.")
        row.setdefault("unique_observations", "")
        if row["run_id"] != run or row["event_id"] != leaf.parent.name:
            raise InvalidData("Terminal event has a mismatched identity.")
        if ((not stage or row["stage"] == stage) and (not source or row["source_id"] == source)
                and (not status or row["status"] == status) and (not after or instant(row["utc"]) >= after)):
            selected.append(row)
    selected.sort(key=lambda row: (row["utc"], row["event_id"]))
    if tail:
        selected.reverse()
    return {"outcome": "LOGS_READ", "run_id": run, "total": len(selected), "offset": offset,
            "events": selected[offset:offset + limit]}


def emit(result, mode):
    if mode == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["events"])
    elif mode == "text":
        print(result.get("outcome", "RESULT"))
        for key, value in result.items():
            if key != "outcome":
                print(f"{key}\t{json.dumps(value, ensure_ascii=True, sort_keys=True)}")
    elif mode == "jsonl" and "events" in result:
        print(json.dumps({key: value for key, value in result.items() if key != "events"}, ensure_ascii=True, sort_keys=True))
        for row in result["events"]:
            print(json.dumps(row, ensure_ascii=True, sort_keys=True))
    else:
        print(json.dumps(result, ensure_ascii=True, sort_keys=True))
