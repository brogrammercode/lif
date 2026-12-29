"""Validated public capabilities and operation-specific data permissions."""

from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from boundary_policy import SourceBlocked
from storage import InvalidData, read_csv, safe_id


CONFIG = Path(__file__).resolve().parents[2] / "config"
OPERATIONS = ("acquire", "process", "retain", "export", "derive")
RIGHTS = {"ALLOW", "REFERENCE_ONLY", "TEMPORARY", "DENY", "REVIEW_REQUIRED"}
MODES = {"PUBLIC_HTTPS", "PUBLIC_BROWSER", "LOCAL_FILE"}
CAP_FIELDS = ("source_id", "adapter", "url", "mode", "format", "pagination", "filters",
              "categories", "status", "as_of", "max_bytes", "interval_ms", "request_limit")
POLICY_FIELDS = ("source_id", "field", *OPERATIONS, "expires_on", "evidence_url",
                 "revision", "attribution")


def https_url(value):
    if not value.isascii() or any(ord(character) < 33 for character in value):
        raise InvalidData("Source URL contains invalid characters.")
    parts = urlsplit(value)
    if (parts.scheme != "https" or not parts.hostname or parts.netloc != parts.hostname
            or "." not in parts.hostname or parts.query or parts.fragment
            or any(character in parts.path for character in ("%", "\\"))
            or any(segment in {".", ".."} for segment in parts.path.split("/"))):
        raise InvalidData("Source URL must be an exact, public HTTPS endpoint.")
    return parts


def capabilities(config=CONFIG):
    result = {}
    for row in read_csv(config / "source_capabilities.csv", CAP_FIELDS):
        key = safe_id(row["source_id"])
        https_url(row["url"])
        limits = tuple(int(row[column]) for column in ("max_bytes", "interval_ms", "request_limit"))
        date.fromisoformat(row["as_of"])
        if (key in result or row["mode"] not in MODES
                or row["status"] not in {"LIVE_REFERENCE", "LIVE_APPROVED", "REFERENCE_ONLY", "VERIFIED_LOCAL_EXTRACT",
                                        "UNAVAILABLE", "DISABLED", "UNKNOWN", "FIXTURE_ONLY"}
                or row["format"] not in {"application/json", "text/html", "text/csv", "text/plain",
                                         "application/pdf", "application/octet-stream"}
                or row["pagination"] not in {"OBJECT_IDS", "NONE"}
                or not (0 <= limits[0] <= 64 * 1024 * 1024 and 0 <= limits[1] <= 60_000
                        and 0 <= limits[2] <= 1_000)
                or (row["mode"] == "PUBLIC_HTTPS" and not all(limits))):
            raise InvalidData("Invalid or unsupported source capability.")
        result[key] = row
    return result


def authorize(source, field, operation, *, purpose="canonical", config=CONFIG, today=None):
    if operation not in OPERATIONS or purpose not in {"canonical", "reference", "memory", "expiring"}:
        raise InvalidData("Unsupported policy operation or purpose.")
    if source not in capabilities(config):
        raise SourceBlocked("Source capability is not registered.")
    rules = {}
    for row in read_csv(config / "field_policies.csv", POLICY_FIELDS):
        key = safe_id(row["source_id"]), safe_id(row["field"])
        https_url(row["evidence_url"])
        if (key in rules or any(row[name] not in RIGHTS for name in OPERATIONS)
                or not row["revision"] or not row["attribution"]):
            raise InvalidData("Malformed or ambiguous field policy.")
        rules[key] = row
    rule = rules.get((source, field))
    day = today or datetime.now(timezone.utc).date()
    if not rule or not rule["expires_on"] or date.fromisoformat(rule["expires_on"]) < day:
        raise SourceBlocked("Source field lacks a current permission.")
    decision = rule[operation]
    if decision == "ALLOW":
        return rule
    if decision == "REFERENCE_ONLY" and purpose == "reference" and operation != "retain":
        return rule
    if decision == "TEMPORARY" and ((purpose == "memory" and operation in {"acquire", "process"})
                                     or (purpose == "expiring" and operation in {"acquire", "process", "retain"})):
        return rule
    raise SourceBlocked(f"Source field policy blocks {operation}.")
