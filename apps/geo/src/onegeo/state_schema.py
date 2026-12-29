"""Versioned CSV contracts for ward snapshots."""

import re
from datetime import datetime
from uuid import UUID

from storage import InvalidData, read_csv, safe_id


TABLES = {
    "entities": "entity_id ulb ward name category status",
    "aliases": "namespace external_id entity_id",
    "evidence": "evidence_id source_id source_revision source_url retrieved_at policy_revision expires_at payload_sha256",
    "observations": "observation_id entity_id evidence_id external_id observed_name observed_name_hi field_lineage",
    "coordinates": "coordinate_id observation_id role original_crs latitude longitude accuracy_m boundary_revision eligible",
    "geometries": "geometry_id entity_id evidence_id role original_crs boundary_revision sidecar eligible",
    "access_points": "access_id entity_id coordinate_id evidence_id status",
    "decisions": "decision_id entity_id evidence_id actor reason supersedes redirect_entity_id",
    "issues": "issue_id entity_id evidence_id status reason",
    "survey_tasks": "survey_id issue_id input_revision status",
    "plan": "task_id ulb ward cell category source_id query input_revision",
    "task_events": "event_id task_id attempt sequence state reason shard next_retry requests bytes",
    "coverage": "task_id state result_count",
    "comparisons": "comparison_id left_revision right_revision entity_id reason",
    "batch": "member_id run_id manifest_sha256 outcome resume_target",
}
TABLES = {f"{name}.csv": tuple(fields.split()) for name, fields in TABLES.items()}
KEYS = {"aliases.csv": ("namespace", "external_id")}
REFERENCES = {
    "aliases.csv": {"entity_id": "entities"},
    "observations.csv": {"entity_id": "entities", "evidence_id": "evidence", "field_lineage": "evidence"},
    "coordinates.csv": {"observation_id": "observations"},
    "geometries.csv": {"entity_id": "entities", "evidence_id": "evidence"},
    "access_points.csv": {"entity_id": "entities", "coordinate_id": "coordinates", "evidence_id": "evidence"},
    "decisions.csv": {"entity_id": "entities", "evidence_id": "evidence",
                      "supersedes": "decisions", "redirect_entity_id": "entities"},
    "issues.csv": {"entity_id": "entities", "evidence_id": "evidence"},
    "survey_tasks.csv": {"issue_id": "issues"},
    "task_events.csv": {"task_id": "plan"},
    "coverage.csv": {"task_id": "plan"},
    "comparisons.csv": {"entity_id": "entities"},
}
OPTIONAL = {
    "evidence.csv": {"source_url", "expires_at"}, "observations.csv": {"observed_name_hi"},
    "coordinates.csv": {"accuracy_m"}, "decisions.csv": {"supersedes", "redirect_entity_id"},
    "task_events.csv": {"reason", "shard", "next_retry"}, "batch.csv": {"manifest_sha256", "resume_target"},
}
EVENTS = {"RESERVED", "SUCCEEDED", "EMPTY_VERIFIED", "BLOCKED_POLICY", "FAILED_SCHEMA", "RETRYABLE", "UNCERTAIN"}
ENUMS = {
    ("entities.csv", "status"): {"ACTIVE", "REDIRECTED", "REVIEW"},
    ("coordinates.csv", "role"): {"ACTUAL", "REPRESENTATIVE", "ACCESS", "ANCHOR"},
    ("geometries.csv", "role"): {"ACTUAL", "REPRESENTATIVE", "ACCESS", "ANCHOR"},
    ("access_points.csv", "status"): {"PENDING", "VERIFIED", "REJECTED"},
    ("issues.csv", "status"): {"OPEN", "RESOLVED"},
    ("survey_tasks.csv", "status"): {"PENDING", "VERIFIED", "REJECTED"},
    ("task_events.csv", "state"): EVENTS,
    ("coverage.csv", "state"): EVENTS - {"RESERVED"} | {"PENDING", "SKIPPED_BUDGET"},
    ("batch.csv", "outcome"): {"COMPLETE", "PARTIAL", "BLOCKED"},
}


def fields_for(version):
    if version == 2:
        return TABLES
    if version == 1:
        return {**TABLES, "entities.csv": TABLES["entities.csv"][:-1]}
    raise InvalidData(f"Unsupported CSV state version: {version}")


def timestamp(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|\+00:00)", value):
        raise InvalidData("Expected UTC ISO 8601 timestamp.")
    return datetime.fromisoformat(value)


def validate(tables, ulb, ward, sidecars=()):
    if set(tables) != set(TABLES):
        raise InvalidData("Incomplete ward snapshot tables.")
    indices = {}
    for name, fields in TABLES.items():
        indices[name] = set()
        for row in tables[name]:
            if set(row) != set(fields):
                raise InvalidData(f"Unexpected columns in {name}")
            for field in fields:
                value = row[field]
                if not isinstance(value, str) or len(value) > 4096 or "\0" in value:
                    raise InvalidData(f"Invalid {name} field {field}")
                if not value and field in OPTIONAL.get(name, ()):
                    continue
                if not value.strip() or (field not in {"longitude", "latitude"} and value.lstrip().startswith(("=", "+", "-", "@"))):
                    raise InvalidData(f"Blank or unsafe text in {name} field {field}")
                if (name, field) in ENUMS and value not in ENUMS[name, field]:
                    raise InvalidData(f"Unknown {name} state {value}")
                if field in {"retrieved_at", "expires_at", "next_retry"}:
                    timestamp(value)
                if field in {"requests", "bytes", "attempt", "sequence", "result_count"} and not re.fullmatch(r"[0-9]{1,15}", value):
                    raise InvalidData(f"Invalid counter in {name}")
                if (field.endswith("_sha256") and not re.fullmatch(r"[a-f0-9]{64}", value)) or (
                    field == "eligible" and value not in {"YES", "NO"}
                ):
                    raise InvalidData(f"Invalid {name} field {field}")
            key = tuple(row[field] for field in KEYS.get(name, fields[:1]))
            if key in indices[name]:
                raise InvalidData(f"Duplicate primary key in {name}")
            indices[name].add(key)
            if "ulb" in row and (row["ulb"], row["ward"]) != (ulb, ward):
                raise InvalidData("Cross-ward row in snapshot.")
            if "entity_id" in row:
                if str(UUID(row["entity_id"])) != row["entity_id"]:
                    raise InvalidData("Canonical entity ID must be a lowercase UUID.")
            if "latitude" in row and not (-90 <= float(row["latitude"]) <= 90 and -180 <= float(row["longitude"]) <= 180):
                raise InvalidData("Coordinate is outside WGS84.")
            if row.get("accuracy_m") and not 0 <= float(row["accuracy_m"]) < float("inf"):
                raise InvalidData("Invalid coordinate accuracy.")
            if "sidecar" in row and row["sidecar"] not in sidecars:
                raise InvalidData("Missing geometry sidecar.")
    for name, refs in REFERENCES.items():
        for row in tables[name]:
            for field, target in refs.items():
                if row[field] and (row[field],) not in indices[f"{target}.csv"]:
                    raise InvalidData(f"Missing {field} reference in {name}")
    for row in tables["plan.csv"]:
        safe_id(row["task_id"])
    observations = {row["observation_id"]: row for row in tables["observations.csv"]}
    coordinates = {row["coordinate_id"]: row for row in tables["coordinates.csv"]}
    for row in tables["access_points.csv"]:
        coordinate = coordinates[row["coordinate_id"]]
        if coordinate["role"] != "ACCESS" or observations[coordinate["observation_id"]]["entity_id"] != row["entity_id"]:
            raise InvalidData("Access point references an incompatible coordinate role or entity.")
    return tables


def read_tables(path, version, ulb, ward, sidecars=()):
    tables = {name: read_csv(path / name, fields) for name, fields in fields_for(version).items()}
    if version == 1:
        for row in tables["entities.csv"]:
            row["status"] = "ACTIVE"
    return validate(tables, ulb, ward, sidecars)
