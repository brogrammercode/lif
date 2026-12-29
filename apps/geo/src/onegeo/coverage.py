"""Deterministic offline task frontier and coverage accounting."""

import hashlib
import json
from collections import Counter

from grid import make_grid
from storage import (InvalidData, local_path, manifest_file, read_csv, staged_directory,
                     verify_directory, ward_lock, write_csv, write_json)
from taxonomy import load_taxonomy


FIELDS = ("task_id", "cell_id", "category", "source_id", "longitude", "latitude", "plan_status")
RESULT_FIELDS = ("task_id", "status", "result_count")
PLAN_FILES = {"tasks.csv": FIELDS}
OUTCOMES = {"SUCCEEDED", "EMPTY_VERIFIED", "RETRY_WAIT", "FAILED", "BLOCKED", "TRUNCATED"}


def plan_coverage(root, boundary, taxonomy, cell_m, max_cells, budget, categories):
    known = {row["category"] for row in load_taxonomy(taxonomy)[0]}
    requested = sorted(set(categories))
    if not requested or len(requested) != len(categories) or set(requested) - known:
        raise InvalidData("Choose distinct categories from the current taxonomy.")
    if not 1 <= budget <= 10_000:
        raise InvalidData("Fixture request budget is outside the supported range.")
    grid = make_grid(boundary, cell_m, max_cells)
    cells = grid["cells"]
    if len(cells) * len(requested) > 10_000:
        raise InvalidData("Fixture scope exceeds the task limit. Reduce cells or categories.")
    pins = {"kind": "fixture-coverage", "geometry_sha256": grid["geometry_sha256"],
            "projection": grid["projection"], "cell_m": cell_m, "grid_schema": 1, "budget": budget,
            "categories": requested, "taxonomy_sha256": manifest_file(taxonomy)["sha256"]}
    plan_id = hashlib.sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest()
    scope = {key: value for key, value in pins.items() if key not in {"budget", "categories"}}
    seed = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()
    tasks = []
    for offset in range(len(requested)):
        for cell_index, cell in enumerate(cells):
            category = requested[(cell_index + offset) % len(requested)]
            key = f"{seed}/{cell['cell_id']}/{category}"
            tasks.append({"task_id": hashlib.sha256(key.encode()).hexdigest(),
                          "cell_id": cell["cell_id"], "category": category, "source_id": "fixture",
                          "longitude": cell["longitude"], "latitude": cell["latitude"],
                          "plan_status": "PLANNED" if len(tasks) < budget else "SKIPPED_BUDGET"})
    target = local_path(root / "work" / "coverage" / plan_id)
    with ward_lock(target.parent / ".coordinator.lock"):
        if not target.is_dir():
            with staged_directory(target) as stage:
                write_csv(stage / "tasks.csv", FIELDS, tasks)
                write_json(stage / "manifest.json", {
                    **pins, "schema": 1, "plan_id": plan_id,
                    "files": {"tasks.csv": manifest_file(stage / "tasks.csv", csv_file=True)},
                })
        info = verify_directory(target, PLAN_FILES, "fixture-coverage")
        if info.get("plan_id") != plan_id or any(info.get(key) != value for key, value in pins.items()):
            raise InvalidData("Committed fixture frontier does not match the requested plan.")
        expected = [{key: str(value) for key, value in row.items()} for row in tasks]
        if read_csv(target / "tasks.csv", FIELDS) != expected:
            raise InvalidData("Committed fixture frontier rows do not match the deterministic plan.")
    return {"outcome": "FIXTURE_PLAN", "bundle": str(target), "plan_id": plan_id,
            "cells": len(cells), "planned": min(budget, len(tasks)),
            "skipped_budget": max(0, len(tasks) - budget)}


def audit_coverage(bundle, results=None):
    verify_directory(bundle, PLAN_FILES, "fixture-coverage")
    rows = read_csv(bundle / "tasks.csv", FIELDS)
    planned = {row["task_id"]: row["plan_status"] for row in rows}
    if len(planned) != len(rows) or set(planned.values()) - {"PLANNED", "SKIPPED_BUDGET"}:
        raise InvalidData("Fixture frontier has duplicate tasks or an unknown plan state.")
    outcomes = {}
    for result in read_csv(results, RESULT_FIELDS) if results else []:
        task = result["task_id"]
        status = result["status"]
        count = result["result_count"]
        if task in outcomes or planned.get(task) != "PLANNED" or status not in OUTCOMES:
            raise InvalidData("Fixture coverage result is duplicate, unplanned or invalid.")
        if (status == "EMPTY_VERIFIED" and count != "0"
                or status == "SUCCEEDED" and (not count.isascii() or not count.isdecimal() or int(count) < 1)
                or status not in {"EMPTY_VERIFIED", "SUCCEEDED"} and count):
            raise InvalidData("Result count disagrees with the task outcome.")
        outcomes[task] = status
    summary = Counter(outcomes.get(task, "PENDING" if state == "PLANNED" else state)
                      for task, state in planned.items())
    verified = summary["SUCCEEDED"] + summary["EMPTY_VERIFIED"]
    return {"outcome": "FIXTURE_COVERAGE", "candidate_tasks": len(rows), "verified_tasks": verified,
            "counts": dict(summary), "frontier_complete": bool(rows) and verified == len(rows)}
