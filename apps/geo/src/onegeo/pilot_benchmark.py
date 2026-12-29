"""Read-only historical admission, deterministic review sampling and pilot evidence."""

import csv
from collections import Counter, defaultdict
from datetime import date
from math import sqrt
from pathlib import Path

from boundary_policy import SourceBlocked
from fixture import MASTER_FIELDS
from source_policy import authorize
from storage import (InvalidData, digest, local_path, manifest_file, read_csv, read_json, safe_id,
                     staged_directory, verify_directory, ward_lock, write_csv, write_json)
from ward_export import verify
from ward_state import fingerprint


ADMISSIONS = ("poi_id", "source_id", "field", "record_id", "comparison_evidence")
ADJUDICATIONS = ("case_id", "metric", "partition", "predicted", "truth", "reviewer", "evidence_id")
SAMPLE = ("case_id", "entity_uuid", "category", "ward_scope", "coordinate_evidence", "cell", "density",
          "challenge", "partition", "state")
MATCH = ("baseline_id", "outcome", "entity_uuid", "reason")
FILES = {"report.json": None, "candidate_review.csv": SAMPLE, "baseline_matches.csv": MATCH}
HISTORICAL_INSIDE = {"INSIDE_OFFICIAL_POLYGON", "MAP_PIN_INSIDE_OFFICIAL_POLYGON", "INSIDE"}


def checked(path, expected):
    path = local_path(path)
    if path.stat().st_size > 16 * 1024 * 1024 or not expected or digest(path) != expected.lower():
        raise InvalidData("Comparison input needs its expected SHA-256 and must be within 16 MiB.")
    return path


def history(config, scope, path, checksum, review, review_checksum):
    if path is None:
        return {"state": "BASELINE_NOT_SUPPLIED", "rows": None, "eligible": 0, "exclusions": {}}, {}
    path = checked(path, checksum)
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if tuple(reader.fieldnames or ()) != MASTER_FIELDS:
            raise InvalidData("Historical baseline must use the exact 31-column header.")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise InvalidData("Historical baseline contains malformed CSV rows.")
    if review:
        reviewed = read_csv(checked(review, review_checksum), ADMISSIONS)
    else:
        reviewed = []
    approvals = {entry["poi_id"]: entry for entry in reviewed}
    if len(approvals) != len(reviewed) or set(approvals) - {row["poi_id"] for row in rows}:
        raise InvalidData("Baseline admissions require distinct historical IDs.")
    seen, eligible, counts = set(), {}, Counter()
    for row in rows:
        key = safe_id(row["poi_id"])
        if key in seen or (row["ulb_code"], row["target_ward_no"]) != (scope["ulb"], scope["ward"]):
            raise InvalidData("Baseline has duplicate IDs or a different ward scope.")
        seen.add(key)
        status = row["ward_status"]
        if "CONFLICT" in status:
            outcome = "COORDINATE_CONFLICT"
        elif "OUTSIDE" in status:
            outcome = "HISTORICAL_OUTSIDE"
        elif status == "FEATURE_REFERENCE_INSIDE_POLYGON":
            outcome = "GEOGRAPHIC_REFERENCE"
        elif status not in HISTORICAL_INSIDE:
            outcome = "UNRESOLVED_OR_REFERENCE"
        elif status == "MAP_PIN_INSIDE_OFFICIAL_POLYGON":
            outcome = "MAP_REUSE_NOT_APPROVED"
        elif key not in approvals:
            outcome = "NO_SOURCE_AND_BOUNDARY_ADJUDICATION"
        elif scope["scope"] != "OFFICIAL":
            outcome = "CURRENT_BOUNDARY_UNAVAILABLE"
        else:
            entry = approvals[key]
            safe_id(entry["comparison_evidence"])
            safe_id(entry["record_id"])
            try:
                for operation in ("process", "derive", "export"):
                    authorize(entry["source_id"], entry["field"], operation, config=config)
            except SourceBlocked:
                outcome = "SOURCE_REUSE_BLOCKED"
            else:
                if row["source_id"] != f"{entry['source_id']}:{entry['record_id']}":
                    raise InvalidData("An admitted row must carry the same approved stable source identity.")
                eligible[key] = row["source_id"]
                continue
        counts[outcome] += 1
    return {"state": "SCHEMA_VERIFIED", "rows": len(rows), "columns": len(MASTER_FIELDS), "sha256": digest(path),
            "review_sha256": digest(review) if review else "", "eligible": len(eligible),
            "exclusions": dict(sorted(counts.items()))}, eligible


def boundary_history(path, checksum, scope):
    if path is None:
        return {"state": "NOT_SUPPLIED"}
    asset = checked(path, checksum)
    data = read_json(asset)
    items = data.get("features", [data])
    if not isinstance(items, list) or len(items) != 1:
        raise InvalidData("Historical boundary metadata needs one scoped feature.")
    props = items[0].get("properties", {})
    if str(props.get("ULB_CODE")) != scope["ulb"] or props.get("WARD_NO") != scope["ward"]:
        raise InvalidData("Historical boundary metadata differs from the requested ward.")
    return {"state": "HISTORICAL_METADATA_ONLY", "sha256": digest(asset), "object_id": int(props["OBJECTID"]),
            "district_code": int(props["DIST_CODE"]), "booths": int(props["BOOTH"]),
            "current_revision": scope["inputs"]["boundary"], "geometry_compared": False}


def select_sample(rows, evidence, seed, limit):
    names, grouped = Counter(row["name"].casefold() for row in rows), defaultdict(list)
    density = Counter()
    for row, item in zip(rows, evidence, strict=True):
        if item["quantity_basis"] == "NON_POINT":
            continue
        if row["latitude"]:
            lat, lon, kind = row["latitude"], row["longitude"], "ACTUAL"
        elif row["survey_anchor_latitude"]:
            lat, lon, kind = row["survey_anchor_latitude"], row["survey_anchor_longitude"], "ANCHOR_ONLY"
        else:
            lat, lon, kind = "", "", "UNLOCATED"
        cell = f"{int(float(lat)*500)}-{int(float(lon)*500)}" if lat and lon else "UNKNOWN"
        challenge = ("SAME_NAME_REVIEW" if names[row["name"].casefold()] > 1 else
                     "MISSING_ACTUAL" if kind != "ACTUAL" else "LOCATION_REVIEW")
        grouped[(row["category"], kind, cell, challenge)].append(row["poi_id"])
        density[cell] += 1
    buckets = [sorted(ids, key=lambda item: fingerprint([seed, item])) for _, ids in sorted(grouped.items())]
    groups = list(zip(sorted(grouped), buckets, strict=True))
    selected = []
    for index in range(max(map(len, buckets), default=0)):
        for (category, kind, cell, challenge), ids in groups:
            if index >= len(ids):
                continue
            entity = ids[index]
            case = fingerprint([seed, "candidate-review", entity])
            selected.append({"case_id": case, "entity_uuid": entity, "category": category, "ward_scope": rows[0]["target_ward_no"],
                "coordinate_evidence": kind, "cell": cell, "density": "UNKNOWN" if cell == "UNKNOWN" else
                "DENSE_WITHIN_CANDIDATES" if density[cell] >= 3 else "SPARSE_WITHIN_CANDIDATES",
                "challenge": challenge, "partition": "HOLDOUT" if int(case[:8], 16) % 3 == 0 else "CALIBRATION",
                "state": "UNASSIGNED_CANDIDATE_AUDIT"})
            if len(selected) == limit:
                return selected
    return selected


def ratio(top, bottom):
    if not bottom:
        return {"numerator": top, "denominator": bottom, "estimate": None, "wilson_95": None}
    p, z = top / bottom, 1.95996398454
    center = (p + z*z/(2*bottom)) / (1 + z*z/bottom)
    half = z*sqrt(p*(1-p)/bottom + z*z/(4*bottom*bottom))/(1 + z*z/bottom)
    return {"numerator": top, "denominator": bottom, "estimate": round(p, 6),
            "wilson_95": [round(max(0, center-half), 6), round(min(1, center+half), 6)]}


def adjudicate(config, scope, sample, path, sha256):
    if not path:
        return {"state": "UNMEASURED", "reason": "NO_INDEPENDENT_ADJUDICATION", "partitions": {}}
    from survey_state import field_policy, roster
    ward = scope["ulb"], scope["ward"]
    field_policy(config, ward)
    reviewers = roster(config, ward)
    data = read_csv(checked(path, sha256), ADJUDICATIONS)
    partition = {row["case_id"]: row["partition"] for row in sample}
    seen, values = set(), defaultdict(Counter)
    for row in data:
        identity = (row["case_id"], row["metric"])
        if (identity in seen or partition.get(row["case_id"]) != row["partition"]
                or row["metric"] not in {"IDENTITY", "POI", "DUPLICATE"}
                or reviewers.get(row["reviewer"], {}).get("role") != "REVIEWER"
                or row["predicted"] not in {"YES", "NO"} or row["truth"] not in {"YES", "NO"}):
            raise InvalidData("Adjudications require unique frozen cases and a scoped reviewer.")
        safe_id(row["evidence_id"])
        seen.add(identity)
        values[row["partition"], row["metric"]][row["predicted"], row["truth"]] += 1
    results = defaultdict(dict)
    for (part, metric), counts in sorted(values.items()):
        tp, fp, fn, tn = (counts[hit, actual] for hit, actual in (("YES", "YES"), ("YES", "NO"), ("NO", "YES"), ("NO", "NO")))
        results[part][metric] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn), "false_positive_rate": ratio(fp, fp + tn)}
    return {"state": "SCOPED_SAMPLE_ONLY" if seen else "UNMEASURED", "sha256": digest(path), "partitions": dict(results)}


def paired_location_summary(config, scope):
    from survey_state import field_policy, sample, verify as verify_survey

    source = scope["inputs"].get("survey_path")
    if not source:
        return {"state": "UNMEASURED", "pairs": 0}
    policy = field_policy(config, (scope["ulb"], scope["ward"]), required=False)
    if not policy.get("independent_sample_authorized") or scope["scope"] == "FIXTURE":
        return {"state": "UNMEASURED", "pairs": 0}
    path = local_path(Path(source))
    if digest(path / "manifest.json") != scope["inputs"]["survey_manifest"]:
        raise InvalidData("Survey lineage differs from the frozen export.")
    _, tables = verify_survey(path)
    measured = sample(tables, policy, False)
    distances = sorted(row["horizontal_separation_m"] for row in measured.get("observations", []))
    if not distances:
        return {"state": "UNMEASURED", "pairs": 0}
    return {"state": "SAME_ROLE_FIELD_SEPARATION", "pairs": len(distances),
            "median_m": percentile(distances, 0.5), "p90_m": percentile(distances, 0.90),
            "p95_m": percentile(distances, 0.95), "max_m": max(distances),
            "physical_error_to_ground_truth": "UNMEASURED"}


def percentile(sorted_values, fraction):
    position = (len(sorted_values) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    return round(sorted_values[lower] + (position - lower) * (sorted_values[upper] - sorted_values[lower]), 3)


def run(root, config, bundle, args):
    manifest, rows, details, quality = verify(bundle)
    scope = manifest["contract"]
    from quality_jobs import inspect_export
    inspect_export(bundle, config=config, limit=1)
    if scope["scope"] == "FIXTURE" and (args.baseline or args.adjudications):
        raise InvalidData("Synthetic exports cannot be compared with historical or field records.")
    baseline, eligible = history(config, scope, args.baseline, args.baseline_sha256, args.baseline_review, args.review_sha256)
    boundary = boundary_history(args.historical_boundary, args.boundary_sha256, scope)
    stable = defaultdict(list)
    for row, item in zip(rows, details, strict=True):
        if item["quantity_basis"] == "ACTUAL_INSIDE" and item["identity_status"] == "IDENTITY_RESOLVED":
            stable[row["source_id"]].append(row["poi_id"])
    matches = []
    for key, source in sorted(eligible.items()):
        candidates = stable[source]
        state = "MATCHED" if len(candidates) == 1 else "AMBIGUOUS" if candidates else "MISSING"
        matches.append({"baseline_id": key, "outcome": state, "entity_uuid": candidates[0] if state == "MATCHED" else "",
                        "reason": "EXACT_SCOPED_SOURCE_ID" if state == "MATCHED" else "NO_UNIQUE_VERIFIED_SOURCE_ID"})
    seed = safe_id(args.seed)
    if not 1 <= args.sample_size <= 250:
        raise InvalidData("Sample size must be between 1 and 250.")
    sample = select_sample(rows, details, seed, args.sample_size)
    adjudication = adjudicate(config, scope, sample, args.adjudications, args.adjudications_sha256)
    blockers = list(quality["completion"]["required_gaps"])
    if not eligible:
        blockers.append("NO_ADMITTED_HISTORICAL_POSITIVES")
    if not adjudication["partitions"].get("HOLDOUT"):
        blockers.append("NO_INDEPENDENT_HOLDOUT_LABELS")
    blockers.append("OWNER_REVIEW_PENDING")
    actual_matched = sum(row["outcome"] == "MATCHED" for row in matches)
    report = {"outcome": "INCONCLUSIVE", "date": date.today().isoformat(), "scope": [scope["ulb"], scope["ward"]],
              "export": manifest["revision"], "engine": scope["engine"], "inputs": scope["inputs"],
              "baseline": baseline, "historical_boundary": boundary, "historical_recovery": ratio(actual_matched, len(eligible)),
              "match_counts": dict(Counter(row["outcome"] for row in matches)),
              "review_only_entity_count": len(rows) - sum(len(group) for group in stable.values()),
              "unmatched_verified_entity_count": (sum(len(group) for group in stable.values()) - actual_matched
                                                  if eligible else None),
              "physical_accuracy": quality["physical_accuracy"], "physical_comparison": quality.get("independent_comparison"),
              "paired_location": paired_location_summary(config, scope),
              "quality": quality, "blockers": blockers, "adjudication": adjudication,
              "candidate_review": {"seed": seed, "frame": "DISCOVERY_CANDIDATES_ONLY", "requested": args.sample_size,
                                   "selected": len(sample), "partition": dict(Counter(row["partition"] for row in sample)),
                                   "assigned": 0, "represents_census": False}}
    revision = fingerprint([report, sample, matches])
    target = root / "output" / "pilot_benchmarks" / scope["ulb"] / scope["ward"] / revision
    with ward_lock(target.parent / ".benchmark.lock"):
        if not target.exists():
            with staged_directory(target) as stage:
                write_json(stage / "report.json", report)
                write_csv(stage / "candidate_review.csv", SAMPLE, sample)
                write_csv(stage / "baseline_matches.csv", MATCH, matches)
                write_json(stage / "manifest.json", {"kind": "pilot-benchmark", "schema": 1, "revision": revision,
                           "files": {name: manifest_file(stage / name, csv_file=bool(fields)) for name, fields in FILES.items()}})
        verify_benchmark(target)
    return {**report, "revision": revision, "bundle": str(target)}


def verify_benchmark(target):
    manifest = verify_directory(target, FILES, "pilot-benchmark")
    report = read_json(target / "report.json")
    sample = read_csv(target / "candidate_review.csv", SAMPLE)
    matches = read_csv(target / "baseline_matches.csv", MATCH)
    if manifest["revision"] != target.name or fingerprint([report, sample, matches]) != target.name:
        raise InvalidData("Benchmark revision failed its content check.")
    return manifest, report
