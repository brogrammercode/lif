"""Local fixture batch plans and per-member durable outcomes."""

from uuid import uuid4

from fixture import create_run, execute, find_run, plan_fixture
from run_ledger import CONFIG, pin_inputs
from storage import (Busy, InvalidData, atomic_json, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)


PLAN = ("ulb", "ward", "run_id")
RESULT = (*PLAN, "outcome", "bundle", "resume_target", "reason")


def plan_batch(root, ulb, wards, profile, fixture):
    batch_id = f"fixture-batch-{uuid4().hex}"
    folder = root / "work" / "batches" / batch_id
    pins = pin_inputs(root, CONFIG)
    members = [{"ulb": ulb, "ward": ward,
                "run_id": create_run(root, ulb, ward, profile, fixture, pins=pins).name}
               for ward in wards]
    with staged_directory(folder) as stage:
        write_csv(stage / "plan.csv", PLAN, members)
        write_json(stage / "manifest.json", {
            "schema": 1, "kind": "fixture-batch-plan", "batch_id": batch_id,
            "files": {"plan.csv": manifest_file(stage / "plan.csv", csv_file=True)},
        })
    return batch_id


def run_batch(root, batch_id, progress):
    safe_id(batch_id)
    folder = local_path(root / "work" / "batches" / batch_id)
    with ward_lock(root / "work" / "batches" / f"{batch_id}.lock", batch_id):
        manifest = verify_directory(folder, {"plan.csv": PLAN}, "fixture-batch-plan")
        if manifest.get("batch_id") != batch_id:
            raise InvalidData("Batch plan has a mismatched identity.")
        results = []
        for member in read_csv(folder / "plan.csv", PLAN):
            path = folder.parent / f"{batch_id}-results" / f"{safe_id(member['run_id'])}.json"
            path.parent.mkdir(exist_ok=True)
            if path.exists():
                outcome = read_json(path)
                if any(outcome.get(key) != value for key, value in member.items()):
                    raise InvalidData("Stored batch outcome differs from its member plan.")
            else:
                run = find_run(root, member["run_id"])
                if (run.parent.parent.name, run.parent.name) != (member["ulb"], member["ward"]):
                    raise InvalidData("Batch member points to another ward.")
                progress(f"Running {batch_id} member {run.name}")
                try:
                    result = execute(root, run, progress)
                    outcome = {**member, "outcome": result["outcome"], "bundle": result["bundle"],
                               "resume_target": "", "reason": ""}
                    atomic_json(path, outcome)
                except (OSError, InvalidData, Busy) as error:
                    outcome = {**member, "outcome": "PARTIAL", "bundle": "",
                               "resume_target": run.name, "reason": str(error)}
            results.append(outcome)
        clean = all(result["outcome"] == "FIXTURE_COMPLETE" for result in results)
        summary = root / "output" / "batches" / batch_id
        if clean and not summary.exists():
            with staged_directory(summary) as stage:
                write_csv(stage / "batch.csv", RESULT, results)
                write_json(stage / "manifest.json", {"schema": 1, "kind": "fixture-batch-export",
                    "batch_id": batch_id, "files": {"batch.csv": manifest_file(stage / "batch.csv", csv_file=True)}})
        if clean:
            verify_directory(summary, {"batch.csv": RESULT}, "fixture-batch-export")
            if read_csv(summary / "batch.csv", RESULT) != results:
                raise InvalidData("Batch export differs from its stored member results.")
    return {"outcome": "FIXTURE_COMPLETE" if clean else "PARTIAL", "batch_id": batch_id,
            "summary": str(summary / "batch.csv") if clean else None, "members": results}
