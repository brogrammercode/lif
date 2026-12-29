"""Compare matched scope evidence and reconcile cross-ward output without guessing identity."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from fixture import MASTER_FIELDS
from location_evidence import distance
from names import comparison_key
from pilot_benchmark import select_sample, verify_benchmark
from shapely.geometry import Point, shape
from storage import (InvalidData, digest, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)
from ward_export import verify
from ward_state import fingerprint


REVIEW = ("cross_ward_id", "source_identity", "state", "reason", "entity_ids", "selected_entity", "selected_scope")
REDIRECT = ("cross_ward_id", "entity_id", "selected_entity")
FILES = {"report.json": None, "reconciliation.csv": REVIEW, "redirects.csv": REDIRECT,
         "import_candidates.csv": MASTER_FIELDS}


def point(row):
    return (float(row["longitude"]), float(row["latitude"])) if row["latitude"] and row["longitude"] else None


def reconcile(records, boundaries, *, official):
    known, reviews, redirects, ready = defaultdict(list), [], [], []
    name_groups = defaultdict(list)
    for scope, row, detail in records:
        identity = row["source_id"]
        if not identity or ":" not in identity:
            identity = "entity:" + row["poi_id"]
        known[identity].append((scope, row, detail))
        if row["name"] and point(row):
            name_groups[comparison_key(row["name"])].append((scope, row))
    ambiguous = set()
    for named in name_groups.values():
        if len({scope for scope, _ in named}) <= 1:
            continue
        # Excessive same-name clusters are held without doing unbounded all-pairs work.
        if len(named) > 100:
            ambiguous.update(row["poi_id"] for _, row in named)
            continue
        for index, (scope, row) in enumerate(named):
            for other_scope, other in named[index + 1:]:
                if (scope != other_scope and row["source_id"] != other["source_id"]
                        and distance(point(row), point(other)) <= 35):
                    ambiguous.update((row["poi_id"], other["poi_id"]))
    for identity, group in sorted(known.items()):
        key = fingerprint(["cross-ward", identity])
        coordinates = [fix for _, row, _ in group if (fix := point(row))]
        owners = {scope for fix in coordinates for scope, polygon in boundaries.items() if polygon.covers(Point(*fix))}
        interiors = [(scope, row) for scope, row, detail in group if point(row) and detail["ward_topology"] == "INSIDE"
                     and detail["ward_status"] == "INSIDE" and scope in boundaries
                     and boundaries[scope].contains(Point(*point(row)))]
        selected = ("", {})
        if len(owners) > 1:
            state, reason = "WITHHELD", "OVERLAP_OR_MULTIPLE_OWNERS"
        elif any(row["poi_id"] in ambiguous for _, row, _ in group):
            state, reason = "WITHHELD", "NEAR_SAME_NAME_DIFFERENT_SOURCE"
        elif len({detail["lifecycle"] for _, _, detail in group if detail["lifecycle"] not in {"", "UNKNOWN"}}) > 1:
            state, reason = "WITHHELD", "CONFLICTING_LIFECYCLE"
        elif len(coordinates) > 1 and any(distance(coordinates[0], fix) > 35 for fix in coordinates[1:]):
            state, reason = "WITHHELD", "CONFLICTING_OBSERVED_COORDINATES"
        elif len(interiors) != 1 or owners != {interiors[0][0]}:
            state, reason = "WITHHELD", "NO_UNIQUE_CONFIRMED_INTERIOR"
        else:
            selected = interiors[0]
            state, reason = "RECONCILED", "UNIQUE_GOVERNED_SOURCE_AND_INTERIOR"
            if official and selected[1]["import_ready"] == "YES":
                ready.append(selected[1])
            if len(group) > 1:
                redirects.extend({"cross_ward_id": key, "entity_id": row["poi_id"], "selected_entity": selected[1]["poi_id"]}
                                 for _, row, _ in group if row["poi_id"] != selected[1]["poi_id"])
        reviews.append({"cross_ward_id": key, "source_identity": identity, "state": state, "reason": reason,
                        "entity_ids": "|".join(sorted({row["poi_id"] for _, row, _ in group})),
                        "selected_entity": selected[1].get("poi_id", ""), "selected_scope": selected[0]})
    if len({row["poi_id"] for row in ready}) != len(ready):
        raise InvalidData("Different source identities produced a duplicate catalogue entity ID.")
    return reviews, redirects, ready


def same_release(engine):
    return {key: engine.get(key) for key in ("version", "checkout", "code", "config", "runtime", "launcher_and_locks")}


def compare(root, config, paths, benchmark_paths, batch, seed):
    from fleet import ASSIGNMENTS, verify_summary
    from quality_jobs import inspect_export
    from survey_queue import CASE

    safe_id(seed)
    if not 2 <= len(paths) <= 101:
        raise InvalidData("Compare two to 101 distinct ward quality bundles, starting with the reference ward.")
    approvals = {}
    for path in benchmark_paths:
        manifest, report = verify_benchmark(local_path(path))
        key = "-".join(report["scope"])
        if key in approvals:
            raise InvalidData("Select one benchmark per ward.")
        approvals[key] = (manifest["revision"], report)
    measurements = {}
    assignments = {"-".join((row["ulb"], row["ward"])): row
                   for row in read_csv(config / "batch_assignments.csv", ASSIGNMENTS)}
    if batch:
        batch = local_path(batch)
        verify_summary(batch, root)
        from fleet import MEMBER
        measurements = {row["ulb"] + "-" + row["ward"]: row for row in read_csv(batch / "batch.csv", MEMBER)}
    records, inputs, boundaries = [], [], {}
    seed_release = None
    release_mismatch = False
    classes = set()
    reports = []
    base_aliases, base_localities = set(), set()
    for path in paths:
        path = local_path(path)
        pack, rows, evidence, quality = verify(path)
        spec = pack["contract"]
        key = safe_id(spec["ulb"]) + "-" + safe_id(spec["ward"])
        if key in {item["scope"] for item in inputs}:
            raise InvalidData("Cross-ward comparison requires a single revision per ward.")
        inspect_export(path, config=config, limit=1)
        engine = same_release(spec["engine"])
        version = engine, spec["inputs"]["taxonomy"], spec["inputs"]["matching_rule"]
        if seed_release is None:
            seed_release = version
        release_mismatch |= seed_release != version
        if key in approvals and approvals[key][1]["export"] != pack["revision"]:
            raise InvalidData("The benchmark refers to a different quality revision.")
        classes.add(spec["scope"])
        geometries = read_json(path / f"ward_{spec['ward']}.geojson")["features"]
        if geometries:
            boundaries[key] = shape(geometries[0]["geometry"])
        records.extend((key, row, detail) for row, detail in zip(rows, evidence, strict=True))
        inputs.append({"scope": key, "revision": pack["revision"], "manifest_sha256": digest(path / "manifest.json"),
                       "boundary": spec["inputs"]["boundary"]})
        alias_set = {comparison_key(alias) for row in rows for alias in json.loads(row["aliases"])}
        survey = read_csv(path / f"ward_{spec['ward']}_survey_queue.csv", CASE)
        locality_set = {comparison_key(row["locality"]) for row in survey if row["locality"]}
        if len(inputs) == 1:
            base_aliases, base_localities = alias_set, locality_set
        assessment = approvals.get(key)
        timing = measurements.get(key, {})
        measured_ms = int(timing["elapsed_ms"]) if timing.get("bundle_sha256") == digest(path / "manifest.json") else None
        sample = select_sample(rows, evidence, f"{seed}-{key}", 16)
        boundary_cases = {item["entity_uuid"] for item in evidence
                          if item["ward_topology"] == "ON_BOUNDARY" or item["ward_status"] == "BOUNDARY_CONFLICT"}
        for item in sample:
            if item["entity_uuid"] in boundary_cases:
                item["challenge"] = "BOUNDARY_REVIEW"
        assignment = assignments.get(key, {})
        character = (assignment.get("character") if spec["scope"] == "OFFICIAL" and assignment.get("approval_id")
                     and assignment.get("boundary_revision") == spec["inputs"]["boundary"] else None)
        reports.append({"scope": key, "profile": spec["profile"], "evidence_class": spec["scope"], "candidates": len(rows),
                        "approved_character": character,
                        "category_counts": quality["category_counts"], "category_coverage": quality["coverage"],
                        "new_observed_alias_count": len(alias_set - base_aliases),
                        "new_survey_locality_count": len(locality_set - base_localities),
                        "survey_cases": len(survey), "survey_minutes": None, "candidate_sample": sample,
                        "scope_gaps": quality["completion"]["required_gaps"], "task_counts": quality["completion"]["task_counts"],
                        "capped_tasks": quality["completion"]["task_counts"].get("CAPPED", 0),
                        "benchmark_revision": assessment[0] if assessment else None,
                        "independent_error": assessment[1]["adjudication"] if assessment else {"state": "UNMEASURED"},
                        "elapsed_ms": measured_ms, "payload_bytes": sum(item["bytes"] for item in pack["files"].values())})
    if "FIXTURE" in classes and len(classes) != 1:
        raise InvalidData("Synthetic and real ward evidence cannot be combined in one reconciliation.")
    if set(approvals) - {item["scope"] for item in inputs}:
        raise InvalidData("A benchmark is outside the supplied cohort.")
    official = classes == {"OFFICIAL"} and not release_mismatch and all(not item["scope_gaps"] for item in reports)
    reviews, redirects, ready = reconcile(records, boundaries, official=official)
    elapsed = [item["elapsed_ms"] for item in reports if item["elapsed_ms"] is not None]
    blockers = []
    if not official:
        blockers.append("AUTHORITATIVE_COHORT_NOT_VERIFIED")
    if release_mismatch or len({item["profile"] for item in reports}) != 1:
        blockers.append("ENGINE_RULE_OR_PROFILE_MISMATCH")
    if not {"COMMERCIAL", "RESIDENTIAL"} <= {item["approved_character"] for item in reports[1:]}:
        blockers.append("COMMERCIAL_AND_RESIDENTIAL_APPROVALS_MISSING")
    if any(item["independent_error"].get("state") != "SCOPED_SAMPLE_ONLY" for item in reports):
        blockers.append("INDEPENDENT_ADJUDICATION_MISSING")
    summary = {"outcome": "INCONCLUSIVE", "inputs": inputs, "same_engine_and_rules": not release_mismatch,
               "gate_blockers": blockers + ["OWNER_ACCEPTANCE_PENDING"],
               "wards": reports, "review_outcomes": dict(Counter(row["state"] for row in reviews)),
               "eligible_cross_ward_rows": len(ready), "independent_survey_effort": "UNMEASURED",
               "elapsed_variance_ms": max(elapsed) - min(elapsed) if len(elapsed) >= 2 else None,
               "projected_sequential_100_ms": round(median(elapsed)*100) if len(elapsed) >= 2 else None,
               "projected_100_payload_bytes": round(median(item["payload_bytes"] for item in reports)*100),
               "projection_basis": "LOCAL_BATCH_ONLY" if elapsed else "NO_MATCHING_MEASURED_BATCH",
               "estimated_provider_spend": 0}
    revision = fingerprint([summary, reviews, redirects, ready])
    target = root / "output" / "ward_cohorts" / revision
    with ward_lock(target.parent / ".cohort.lock"):
        if not target.exists():
            with staged_directory(target) as stage:
                write_json(stage / "report.json", summary)
                for name, rows in (("reconciliation.csv", reviews), ("redirects.csv", redirects), ("import_candidates.csv", ready)):
                    write_csv(stage / name, FILES[name], rows)
                write_json(stage / "manifest.json", {"schema": 1, "kind": "ward-cohort", "revision": revision,
                    "files": {name: manifest_file(stage / name, csv_file=fields is not None) for name, fields in FILES.items()}})
        verify_cohort(target)
    return {**summary, "revision": revision, "bundle": str(target)}


def verify_cohort(path):
    manifest = verify_directory(path, FILES, "ward-cohort")
    report = read_json(path / "report.json")
    tables = [read_csv(path / name, fields) for name, fields in FILES.items() if fields]
    if fingerprint([report, *tables]) != path.name or manifest["revision"] != path.name:
        raise InvalidData("Cohort revision differs from its checked contents.")
    return report
