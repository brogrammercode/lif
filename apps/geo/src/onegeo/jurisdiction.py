"""Verified administrative identities and immutable attribute-only observations."""

from datetime import date, datetime, timezone

from arcgis import REGISTRY_FIELDS, SOURCE_ID, enumerate_wards
from boundary_policy import SourceBlocked
from source_policy import authorize, capabilities, https_url
from storage import (InvalidData, atomic_json, read_csv, read_json, safe_id, staged_directory,
                     verify_directory, manifest_file, ward_lock, write_csv, write_json)
from ward_state import fingerprint


FIELDS = ("state_code", "state_code_system", "district_code", "district_code_system", "ulb_code",
          "ulb_code_system", "district", "name", "ulb_type", "aliases", "effective_from",
          "effective_to", "observed_on", "source_id", "source_url")
FILES = {"wards.csv": tuple(REGISTRY_FIELDS)}


def jurisdiction_rows(config):
    rows = read_csv(config / "jurisdictions.csv", FIELDS)
    used = set()
    registered = capabilities(config)
    for row in rows:
        key = safe_id(row["ulb_code"])
        dates = {name: date.fromisoformat(row[name]) if row[name] else None
                 for name in ("effective_from", "effective_to", "observed_on")}
        https_url(row["source_url"])
        if (key in used or not key.isascii() or not key.isdigit() or not row["district_code"].isdigit()
                or not dates["observed_on"] or row["source_id"] not in registered
                or registered[row["source_id"]]["url"] != row["source_url"]
                or (dates["effective_from"] and dates["effective_to"]
                    and dates["effective_from"] > dates["effective_to"])
                or any(not row[column] for column in ("state_code", "state_code_system", "district_code_system",
                                                       "ulb_code_system", "district", "name", "ulb_type"))):
            raise InvalidData("Jurisdiction registry contains incomplete or ambiguous evidence.")
        used.add(key)
    return rows


def saved_wards(root, config, ulb):
    parent = root / "registry" / "official_wards" / safe_id(ulb)
    current = parent / "current.json"
    if not current.exists():
        return None
    authorize(SOURCE_ID, "identity", "retain", config=config)
    authorize(SOURCE_ID, "identity", "export", purpose="reference", config=config)
    revision = safe_id(read_json(current)["revision"])
    target = parent / revision
    manifest = verify_directory(target, FILES, "official-ward-identities")
    rows = read_csv(target / "wards.csv", FILES["wards.csv"])
    record = manifest["record"]
    if record["ulb_code"] != ulb or fingerprint({"record": record, "wards": rows}) != revision:
        raise InvalidData("Official ward registry revision disagrees with its saved scope.")
    return {**record, "revision": revision, "wards": rows}


def sync_wards(root, config, ulb):
    jurisdiction, = [row for row in jurisdiction_rows(config) if row["ulb_code"] == ulb]
    authorize(SOURCE_ID, "identity", "retain", config=config)
    authorize(SOURCE_ID, "identity", "export", purpose="reference", config=config)
    if jurisdiction["source_id"] != SOURCE_ID:
        raise SourceBlocked("Selected jurisdiction has no implemented enumeration adapter.")
    parent = root / "registry" / "official_wards" / ulb
    with ward_lock(parent / ".sync.lock"):
        previous = saved_wards(root, config, ulb)
        result = enumerate_wards(ulb)
        if result["outcome"] != "OFFICIAL_WARDS_OBSERVED":
            return result
        rows = result.pop("wards")
        names = {jurisdiction["name"].casefold(), *(item.casefold() for item in jurisdiction["aliases"].split("|"))}
        conflicts = [row for row in rows if str(row["DIST_CODE"]) != jurisdiction["district_code"]
                     or row["DIST_NAME"].casefold() != jurisdiction["district"].casefold()
                     or row["ULB_TYPE"].casefold() != jurisdiction["ulb_type"].casefold()
                     or row["ULB"].casefold() not in names]
        if conflicts:
            return {"outcome": "BOUNDARY_CONFLICT", "registered": jurisdiction, "competing_records": conflicts}
        if previous and previous["schema_sha256"] != result["schema_sha256"]:
            return {"outcome": "SOURCE_SCHEMA_CHANGED", "old": previous["schema_sha256"],
                    "new": result["schema_sha256"]}
        record = {**result, "ulb_code": ulb, "geometry_status": "BOUNDARY_UNAVAILABLE",
                  "observed_on": datetime.now(timezone.utc).date().isoformat()}
        rows = [{key: str(value) for key, value in row.items()} for row in rows]
        revision = fingerprint({"record": record, "wards": rows})
        target = parent / revision
        if not target.exists():
            with staged_directory(target) as stage:
                write_csv(stage / "wards.csv", FILES["wards.csv"], rows)
                write_json(stage / "manifest.json", {"kind": "official-ward-identities", "schema": 1,
                           "record": record, "files": {"wards.csv": manifest_file(stage / "wards.csv", csv_file=True)}})
        verify_directory(target, FILES, "official-ward-identities")
        atomic_json(parent / "current.json", {"revision": revision})
    return saved_wards(root, config, ulb)
