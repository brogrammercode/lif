"""Read-only source and jurisdiction candidates for the foundation milestone."""

from urllib.parse import urlsplit

from storage import InvalidData, read_csv, safe_id


WARD_FIELDS = ("ulb_code", "ward_no", "district", "jurisdiction", "jurisdiction_status", "authority_status",
               "source_id", "boundary_revision")
SOURCE_FIELDS = ("source_id", "reference_url", "access", "policy", "collection_status",
                 "reason")


def source_rows(config):
    rows = read_csv(config / "sources.csv", SOURCE_FIELDS)
    seen = set()
    for row in rows:
        source_id = safe_id(row["source_id"])
        url = urlsplit(row["reference_url"])
        if (source_id in seen or url.scheme != "https" or not url.hostname or url.username
                or url.password or url.query or url.fragment
                or row["access"] != "PUBLIC_REFERENCE" or row["policy"] != "REVIEW_REQUIRED"
                or row["collection_status"] != "BLOCKED"):
            raise InvalidData("Invalid source candidate or unverified collection activation.")
        seen.add(source_id)
    return rows


def ward_rows(config):
    rows = read_csv(config / "wards.csv", WARD_FIELDS)
    sources = {row["source_id"] for row in source_rows(config)}
    seen = set()
    for row in rows:
        key = safe_id(row["ulb_code"]), safe_id(row["ward_no"])
        if (key in seen or row["source_id"] not in sources
                or row["jurisdiction_status"] not in {"CANDIDATE", "OFFICIAL_CODE_OBSERVED"}
                or row["authority_status"] not in {"CANDIDATE", "OFFICIAL_RECORD_OBSERVED"}
                or row["boundary_revision"]):
            raise InvalidData("Invalid ward candidate or unverified authority promotion.")
        seen.add(key)
    return rows
