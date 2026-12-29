"""Eligibility and input identity for local boundary import."""

import re
from datetime import date, datetime, timezone
from urllib.parse import urlsplit

from registry import source_rows, ward_rows
from storage import InvalidData, read_csv, safe_id


POLICY_FIELDS = ("source_id", "ulb_code", "ward_no", "disposition", "expires_on",
                 "evidence_url", "attribution")
INPUT_FIELDS = ("source_id", "ulb_code", "ward_no", "source_revision", "effective_on",
                "file_sha256")


class SourceBlocked(ValueError):
    pass


class BoundaryConflict(SourceBlocked):
    def __init__(self, records):
        super().__init__("Official layer reports competing ward identities.")
        self.records = records


def eligible_input(config, source_id, ulb, ward, source_revision):
    for value in (source_id, ulb, ward, source_revision):
        safe_id(value)
    if not any(row["source_id"] == source_id for row in source_rows(config)):
        raise SourceBlocked("Source is absent from the local source register.")
    if not any((row["ulb_code"], row["ward_no"]) == (ulb, ward) for row in ward_rows(config)):
        raise SourceBlocked("Ward is absent from the local registry.")
    key = source_id, ulb, ward
    policies = [row for row in read_csv(config / "boundary_policies.csv", POLICY_FIELDS)
                if (row["source_id"], row["ulb_code"], row["ward_no"]) == key]
    if len(policies) != 1 or policies[0]["disposition"] != "ALLOW_LOCAL_BOUNDARY":
        raise SourceBlocked("No unique allowance for retaining this ward boundary.")
    policy = policies[0]
    today = datetime.now(timezone.utc).date()
    if not policy["expires_on"] or date.fromisoformat(policy["expires_on"]) < today:
        raise SourceBlocked("Boundary policy is expired or has no review date.")
    evidence = urlsplit(policy["evidence_url"])
    if (evidence.scheme != "https" or not evidence.hostname or evidence.username
            or evidence.password or evidence.query or evidence.fragment or not policy["attribution"].strip()):
        raise InvalidData("Boundary policy lacks a safe evidence URL or attribution.")
    inputs = [row for row in read_csv(config / "boundary_inputs.csv", INPUT_FIELDS)
              if (row["source_id"], row["ulb_code"], row["ward_no"], row["source_revision"]) == (*key, source_revision)]
    if len(inputs) != 1:
        raise SourceBlocked("No unique registered boundary file for this source revision.")
    selected = inputs[0]
    if not re.fullmatch(r"[a-f0-9]{64}", selected["file_sha256"]):
        raise InvalidData("Registered boundary file has an invalid SHA-256.")
    if date.fromisoformat(selected["effective_on"]) > today:
        raise SourceBlocked("Registered boundary revision is not effective yet.")
    return policy, selected
