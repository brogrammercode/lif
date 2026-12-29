"""Scoped supplemental evidence intake with source-specific provenance."""

import csv
import hashlib
import io
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, datetime, timezone

from boundary_policy import SourceBlocked
from civic_documents import CivicTable
from document_pdf import PDF_LIMIT, pdf_pages
from locality_graph import name_key, text_value
from overture_candidates import verify_overture
from source_policy import authorize, capabilities, https_url
from source_transport import json_object
from storage import (InvalidData, digest, local_path, manifest_file, read_csv, safe_id, staged_directory,
                     verify_directory, ward_lock, write_csv, write_json)
from ward_state import fingerprint


REGISTRY = ("source_id", "priority", "class", "format", "status", "evidence_url", "reason")
DOCUMENTS = ("document_id", "source_id", "kind", "url", "filename", "sha256", "format", "ulb_code",
             "ward_no", "published_on", "observed_on", "business_name", "branch_address")
DIRECTORY = ("external_id", "name", "address", "locality", "category", "website")
SURVEY = ("external_id", "name", "latitude", "longitude", "observed_at", "accuracy_m")
FIELDS = ("observation_id", "source_id", "source_group", "document_id", "source_url", "publication_date",
          "observed_on", "source_hash", "policy_revision", "attribution", "page", "row", "external_id",
          "name", "address", "locality", "category", "latitude", "longitude", "coordinate_role",
          "branch_status", "freshness", "duplicate_status", "source_independence", "import_ready")
LEADS = ("observation_id", "source_id", "document_id", "kind", "value", "status", "page", "row",
         "source_hash", "source_url", "publication_date", "confidence")
REPORT = ("source_id", "document_id", "status", "observations", "leads", "rejected", "evidence")
FILES = {"observations.csv": FIELDS, "leads.csv": LEADS, "source_report.csv": REPORT}


def registry(config):
    stored = read_csv(config / "supplemental_sources.csv", REGISTRY)
    seen = set()
    for row in stored:
        key = safe_id(row["source_id"])
        if key in seen or not row["priority"].isdigit():
            raise InvalidData("Supplemental source catalogue is ambiguous.")
        if row["evidence_url"]:
            https_url(row["evidence_url"])
        seen.add(key)
    return sorted(stored, key=lambda row: (int(row["priority"]), row["source_id"]))


def checked_bytes(path, checksum, limit=PDF_LIMIT):
    if not re.fullmatch(r"[a-f0-9]{64}", checksum):
        raise InvalidData("Supplemental input needs its exact SHA-256.")
    with local_path(path).open("rb") as stream:
        body = stream.read(limit + 1)
    if len(body) > limit or hashlib.sha256(body).hexdigest() != checksum:
        raise InvalidData("Supplemental input differs from its registered checksum or exceeds its limit.")
    return body


def decoded(body):
    value = body.decode("utf-8-sig")
    if "\0" in value:
        raise InvalidData("Document contains unsupported control characters.")
    return value


def csv_records(body, fields):
    reader = csv.DictReader(io.StringIO(decoded(body)), strict=True)
    if tuple(reader.fieldnames or ()) != fields:
        raise InvalidData("Supplemental CSV header changed or is ambiguous.")
    return [(1, row_number, row) for row_number, row in enumerate(reader, 2)]


def directory_rows(body, fmt, *, extract=pdf_pages):
    if fmt == "csv":
        return csv_records(body, DIRECTORY)
    if fmt == "json":
        document = json_object(body)
        if set(document) != {"records"} or not isinstance(document["records"], list):
            raise InvalidData("Supplemental JSON lacks the registered records envelope.")
        return [(1, index, row) for index, row in enumerate(document["records"], 1)]
    if fmt == "html":
        parser = CivicTable()
        parser.feed(decoded(body))
        parser.close()
        tables = [table for table in parser.tables if table and tuple(table[0][:len(DIRECTORY)]) == DIRECTORY]
        if len(tables) != 1:
            raise InvalidData("Supplemental HTML table schema is ambiguous or unavailable.")
        return [(1, index, dict(zip(DIRECTORY, row[:len(DIRECTORY)], strict=True)) if len(row) >= len(DIRECTORY) else {})
                for index, row in enumerate(tables[0][1:], 2)]
    if fmt == "pdf":
        records = []
        for page, content in enumerate(extract(body), 1):
            header = False
            for line, text in enumerate(content.splitlines(), 1):
                columns = re.split(r"\s*\|\s*|\s{2,}", text.strip())
                if tuple(columns) == DIRECTORY:
                    header = True
                elif header and text.strip():
                    records.append((page, line, dict(zip(DIRECTORY, columns, strict=True)) if len(columns) == len(DIRECTORY) else {}))
            if not header:
                raise InvalidData("A supplemental PDF page lacks its registered table heading.")
        return records
    raise InvalidData("Unsupported supplemental document format.")


LEAD_RULES = {
    "locality": re.compile(r"(?i)\b(?:locality|mohalla|colony|tola)\s*[:–]\s*([^;\n]{2,100})"),
    "road": re.compile(r"(?i)\b(?:road|street|gali|lane)\s*[:–]\s*([^;\n]{2,100})"),
    "type": re.compile(r"(?i)\b(?:institution type|business type|category)\s*[:–]\s*([^;\n]{2,100})"),
    "address": re.compile(r"(?i)\baddress\s*[:–]\s*([^;\n]{2,100})"),
    "landmark": re.compile(r"(?i)\b(?:landmark|near)\s*[:–]\s*([^;\n]{2,100})"),
}


def text_leads(body):
    lines = decoded(body).splitlines()
    if len(lines) > 1000:
        raise InvalidData("Text document has too many lines.")
    result = []
    for line, text in enumerate(lines, 1):
        if not text.strip():
            continue
        found = [(kind, text_value(match[1]), "ADDRESS_REVIEW") for kind, pattern in LEAD_RULES.items()
                 for match in pattern.finditer(text)]
        result.extend((1, line, kind, value, status) for kind, value, status in found
                      if value and not re.search(r"@|\b[0-9]{7,}\b", value))
        if not found:
            result.append((1, line, "narrative", "", "AMBIGUOUS_NARRATIVE"))
    return result


def merchant_status(row, entry, today):
    observed = date.fromisoformat(entry["observed_on"])
    if (today - observed).days > 180:
        return "STALE_BRANCH_EVIDENCE"
    if not all(entry.get(name) for name in ("business_name", "branch_address", "url")) or not row.get("website"):
        return "BRANCH_UNVERIFIED"
    site = https_url(row["website"]).hostname
    expected = https_url(entry["url"]).hostname
    if (site != expected or name_key(row["name"]) != name_key(entry["business_name"])
            or name_key(row["address"]) != name_key(entry["branch_address"])
            or not row.get("locality")
            or not re.search(rf"\b{re.escape(name_key(row['locality']))}\b", name_key(row["address"]))):
        return "BRANCH_MISMATCH"
    return "BRANCH_CORROBORATED"


def evidence_row(entry, rule, page, line, values):
    values = {key: str(value) for key, value in values.items()}
    entry_key = {key: entry[key] for key in ("source_id", "document_id", "sha256")}
    extras = {"observation_id": fingerprint({**entry_key, "page": page, "row": line, "values": values}),
              "source_id": entry["source_id"], "source_group": entry.get("source_group", entry["source_id"]),
              "document_id": entry["document_id"], "source_url": entry.get("url", ""),
              "publication_date": entry.get("published_on", ""), "observed_on": entry["observed_on"],
              "source_hash": entry["sha256"], "policy_revision": rule["revision"],
              "attribution": rule["attribution"], "page": str(page), "row": str(line), "import_ready": "NO"}
    return {key: extras.get(key, values.get(key, "")) for key in FIELDS}


def parse_directory(body, entry, rule, *, today=None, extract=pdf_pages):
    today = today or datetime.now(timezone.utc).date()
    observed = date.fromisoformat(entry["observed_on"])
    published = date.fromisoformat(entry["published_on"]) if entry.get("published_on") else None
    if observed > today or (published and published > observed):
        raise InvalidData("Supplemental source has inconsistent publication dates.")
    rows = directory_rows(body, entry["format"], extract=extract)
    if len(rows) > 5000:
        raise InvalidData("Supplemental document exceeds the row cap.")
    output, rejected = [], 0
    for page, line, supplied in rows:
        try:
            if not isinstance(supplied, dict) or None in supplied or not set(DIRECTORY) <= set(supplied):
                raise InvalidData("Incomplete establishment row.")
            row = {key: text_value(supplied[key]) for key in DIRECTORY}
            if not row["external_id"] or not row["name"] or any(
                    "@" in row[key] or re.search(r"\b\d{7,}\b", row[key]) for key in ("name", "address", "locality")):
                raise InvalidData("Establishment row is missing a key or contains unapproved contact text.")
            row["branch_status"] = merchant_status(row, entry, today) if entry["kind"] == "merchant" else "NOT_APPLICABLE"
            row["freshness"] = ("PUBLICATION_UNKNOWN" if not published else
                                "STALE" if (today - published).days > 365 else "RECENT_PUBLICATION")
            row["coordinate_role"] = "ADDRESS_ONLY"
            output.append(evidence_row(entry, rule, page, line, row))
        except (InvalidData, TypeError):
            rejected += 1
    return output, rejected


def mark_duplicates(rows):
    versions = defaultdict(list)
    fingerprints = defaultdict(list)
    for row in rows:
        versions[row["source_id"], row["external_id"]].append(row)
        if row["address"]:
            fingerprints[name_key(row["name"]), name_key(row["address"])].append(row)
        row["source_independence"] = "UNASSESSED"
    for candidates in versions.values():
        for row in candidates:
            row["duplicate_status"] = "DUPLICATE_ID_VERSION_PRESERVED" if len(candidates) > 1 else "UNIQUE_SOURCE_ID"
    for candidates in fingerprints.values():
        sources = {item["source_id"] for item in candidates}
        groups = {item["source_group"] for item in candidates}
        if len(sources) > 1:
            label = "SHARED_ORIGIN" if len(groups) == 1 else "POSSIBLY_SYNDICATED"
            for row in candidates:
                row["source_independence"] = label


def status_report(source, status, *, document="", count=0, leads=0, rejected=0, evidence=""):
    return dict(zip(REPORT, (source, document, status, count, leads, rejected, evidence)))


def lead(entry, kind, value, status, page, line, *, observation="", confidence=""):
    return dict(zip(LEADS, (observation, entry["source_id"], entry["document_id"], kind, value, status,
                           page, line, entry["sha256"], entry["url"], entry["published_on"], confidence), strict=True))


def read_registered_document(root, config, entry, *, ocr=None, client=None):
    source = entry["source_id"]
    field = "supplemental"
    for operation in ("acquire", "process", "retain", "derive"):
        rule = authorize(source, field, operation, config=config)
    authorize(source, field, "export", config=config, purpose="reference")
    cap = capabilities(config)[source]
    if https_url(entry["url"]).hostname != https_url(cap["url"]).hostname:
        raise InvalidData("Supplemental document origin is outside its exact source registration.")
    filename = entry["filename"]
    if filename:
        if filename in {".", ".."} or any(character in filename for character in ("\\", "/", ":")):
            raise InvalidData("Supplemental file must be a safe leaf name.")
        body = checked_bytes(root / "incoming" / "supplemental" / filename, entry["sha256"])
    else:
        if client is None or cap["adapter"] != "supplemental_document" or cap["url"] != entry["url"]:
            raise SourceBlocked("No approved signed-out document endpoint is active.")
        body, _ = client.fetch(source, field, "", {}, purpose="canonical")
        if len(body) > PDF_LIMIT or hashlib.sha256(body).hexdigest() != entry["sha256"]:
            raise InvalidData("Downloaded document differed from its registered checksum or size.")
    if entry["kind"] in {"text", "scan"}:
        if entry["kind"] == "scan" and not ocr:
            raise SourceBlocked("OCR is disabled.")
        if entry["kind"] == "text":
            leads = [lead(entry, kind, value, status, page, line)
                     for page, line, kind, value, status in text_leads(body)]
        else:
            leads = []
            for page, content in enumerate(pdf_pages(body, ocr=ocr), 1):
                for line, line_data in enumerate(content, 1):
                    for word in line_data["tokens"]:
                        try:
                            value = text_value(word["text"])
                        except InvalidData:
                            continue
                        if value and "@" not in value:
                            status = "OCR_UNCERTAIN" if word["uncertain"] else "OCR_REVIEW"
                            leads.append(lead(entry, "ocr_token", value, status, page, line,
                                              confidence=word["confidence"]))
        return [], leads, 0
    rows, rejected = parse_directory(body, entry, rule)
    leads = [lead(entry, "address", row["address"],
                  row["branch_status"] if row["branch_status"] in {"BRANCH_MISMATCH", "STALE_BRANCH_EVIDENCE"}
                  else "ADDRESS_ONLY", row["page"], row["row"], observation=row["observation_id"]) for row in rows]
    return rows, leads, rejected


def extract_rows(bundle, config):
    policy = authorize("overture_places", "poi", "process", config=config)
    authorize("overture_places", "poi", "retain", config=config)
    authorize("overture_places", "poi", "export", config=config, purpose="reference")
    manifest, rows = verify_overture(bundle)
    payload = digest(bundle / "manifest.json")
    observed = manifest["source_snapshot"].split(".")[0]
    result = []
    for index, row in enumerate(rows, 1):
        evidence = {"source_id": "overture_places", "source_group": row["source_dataset"],
                    "document_id": bundle.name, "sha256": payload, "url": manifest["endpoint"],
                    "published_on": observed, "observed_on": observed}
        values = {"external_id": row["gers_id"], "name": row["name"], "category": row["category"],
                  "latitude": row["latitude"], "longitude": row["longitude"], "coordinate_role": "SOURCE_POINT",
                  "freshness": "PINNED_RELEASE", "branch_status": "NOT_APPLICABLE"}
        attribution = {**policy, "attribution": f"{manifest['attribution']} / {row['source_dataset']} / {row['source_licence']}"}
        result.append(evidence_row(evidence, attribution, 1, index, values))
    return manifest, result


def pilot(root, config, ulb, ward, *, ocr=None, client=None):
    from discovery import INPUTS

    known = {row["source_id"]: row for row in registry(config)}
    report = {source: status_report(source, row["status"], evidence=row["evidence_url"])
              for source, row in known.items()}
    observations, leads, extra = [], [], []
    pinned = [row for row in read_csv(config / "discovery_inputs.csv", INPUTS)
              if (row["ulb_code"], row["ward_no"]) == (ulb, ward)]
    if len(pinned) != 1:
        raise InvalidData("Supplemental pilot requires one registered scope.")
    pin = pinned[0]
    bundle = root / "output" / "overture_candidates" / safe_id(ulb) / safe_id(ward) / safe_id(pin["overture_revision"])
    if bundle.is_dir():
        try:
            manifest, records = extract_rows(bundle, config)
            attributes = manifest["scope"]["attributes"]
            if str(attributes["ULB_CODE"]) != ulb or attributes["WARD_NO"] != ward:
                raise InvalidData("Licensed snapshot is for a different ward.")
            observations.extend(records)
            report["overture_places"] = status_report("overture_places", "EXTRACT_VERIFIED", document=bundle.name,
                                                       count=len(records), evidence=manifest["licence_url"])
        except (InvalidData, SourceBlocked, OSError):
            report["overture_places"] = status_report("overture_places", "EXTRACT_UNAVAILABLE_OR_REJECTED")
    else:
        report["overture_places"] = status_report("overture_places", "PINNED_EXTRACT_ABSENT")
    document_ids = set()
    for entry in read_csv(config / "supplemental_documents.csv", DOCUMENTS):
        if (entry["ulb_code"], entry["ward_no"]) != (ulb, ward):
            continue
        safe_id(entry["document_id"])
        if entry["document_id"] in document_ids:
            raise InvalidData("Supplemental document ID is duplicated in the selected scope.")
        document_ids.add(entry["document_id"])
        try:
            records, pending, rejected = read_registered_document(root, config, entry, ocr=ocr, client=client)
            observations.extend(records)
            leads.extend(pending)
            status = "PARTIAL" if rejected else "PARSED"
            extra.append(status_report(entry["source_id"], status, document=entry["document_id"],
                                       count=len(records), leads=len(pending), rejected=rejected, evidence=entry["url"]))
        except SourceBlocked as error:
            match = re.search(r"HTTP status (403|404|429)\b", str(error))
            statuses = {"403": "ACCESS_DENIED", "404": "SOURCE_NOT_FOUND", "429": "SOURCE_RATE_LIMIT"}
            status = statuses[match[1]] if match else "POLICY_OR_TOOL_BLOCKED"
            extra.append(status_report(entry["source_id"], status, document=entry["document_id"]))
        except (InvalidData, UnicodeError, OSError, csv.Error):
            extra.append(status_report(entry["source_id"], "DOCUMENT_REJECTED", document=entry["document_id"]))
    mark_duplicates(observations)
    return commit(root, ulb, ward, observations, leads, [*report.values(), *extra])


def commit(root, ulb, ward, observations, leads, report):
    tables = {name: [{field: str(row[field]) for field in FILES[name]} for row in rows]
              for name, rows in zip(FILES, (observations, leads, report), strict=True)}
    identity = fingerprint({"ulb": ulb, "ward": ward, "columns": FILES, "tables": tables})
    target = root / "output" / "supplemental" / safe_id(ulb) / safe_id(ward) / identity
    with ward_lock(target.parent / ".supplemental.lock"):
        if not target.exists():
            with staged_directory(target) as stage:
                for name, rows in tables.items():
                    write_csv(stage / name, FILES[name], rows)
                write_json(stage / "manifest.json", {"kind": "supplemental-evidence", "schema": 1,
                           "ulb": ulb, "ward": ward, "revision": identity,
                           "files": {name: manifest_file(stage / name, csv_file=True) for name in tables}})
        manifest = verify_directory(target, FILES, "supplemental-evidence")
        saved = {name: read_csv(target / name, fields) for name, fields in FILES.items()}
        if manifest["revision"] != identity or saved != tables:
            raise InvalidData("Supplemental evidence bundle disagrees with its registered inputs.")
    return {"outcome": "SUPPLEMENTAL_REVIEW", "bundle": str(target), "revision": identity,
            "observations": len(observations), "leads": len(leads), "source_report": report, "import_ready": 0}


def verify(bundle, config):
    info = verify_directory(bundle, FILES, "supplemental-evidence")
    tables = {name: read_csv(bundle / name, schema) for name, schema in FILES.items()}
    if fingerprint({"ulb": info["ulb"], "ward": info["ward"], "columns": FILES, "tables": tables}) != info["revision"]:
        raise InvalidData("Supplemental review bundle identity changed.")
    sources = {row["source_id"] for name in ("observations.csv", "leads.csv") for row in tables[name]}
    for source in sources:
        field = "poi" if source == "overture_places" else "supplemental"
        authorize(source, field, "process", config=config)
        authorize(source, field, "export", config=config, purpose="reference")
    return {"outcome": "SUPPLEMENTAL_VERIFIED", "revision": info["revision"],
            "observations": len(tables["observations.csv"]), "leads": len(tables["leads.csv"]), "import_ready": 0}


def survey_rows(payload, fmt):
    if fmt == "csv":
        raw = [row for _, _, row in csv_records(payload, SURVEY)]
    elif fmt == "gpx":
        text = decoded(payload)
        if re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
            raise InvalidData("Survey GPX cannot contain external declarations.")
        try:
            document = ET.fromstring(text)
        except ET.ParseError as error:
            raise InvalidData("Survey GPX is malformed.") from error
        ns = "{http://www.topografix.com/GPX/1/1}"
        if document.tag != ns + "gpx":
            raise InvalidData("Survey requires GPX 1.1 waypoints.")
        raw = [{"external_id": f"wpt-{number}", "latitude": node.get("lat"), "longitude": node.get("lon"),
                "name": node.findtext(ns + "name"), "observed_at": node.findtext(ns + "time"), "accuracy_m": ""}
               for number, node in enumerate(document.findall(ns + "wpt"), 1)]
    elif fmt == "geojson":
        document = json_object(payload)
        if document.get("type") != "FeatureCollection" or "crs" in document or not isinstance(document.get("features"), list):
            raise InvalidData("Survey requires a WGS84 GeoJSON FeatureCollection.")
        raw = []
        for feature in document["features"]:
            if not isinstance(feature, dict) or feature.get("type") != "Feature":
                raw.append({})
                continue
            geometry, props = feature.get("geometry"), feature.get("properties")
            if (not isinstance(geometry, dict) or geometry.get("type") != "Point" or not isinstance(props, dict)
                    or not isinstance(geometry.get("coordinates"), list) or len(geometry["coordinates"]) != 2):
                raw.append({})
                continue
            lon, lat = geometry["coordinates"]
            raw.append({**props, "longitude": lon, "latitude": lat})
    else:
        raise InvalidData("Unsupported first-party survey format.")
    if len(raw) > 1000:
        raise InvalidData("Survey input exceeds its row cap.")
    accepted, rejected = [], []
    for index, row in enumerate(raw, 1):
        try:
            if type(row["longitude"]) is bool or type(row["latitude"]) is bool:
                raise InvalidData("Survey coordinates must be numeric.")
            longitude, latitude = float(row["longitude"]), float(row["latitude"])
            timestamp = datetime.fromisoformat(row["observed_at"])
            accuracy = float(row["accuracy_m"]) if row.get("accuracy_m") not in ("", None) else None
            name, identifier = text_value(row["name"]), text_value(row["external_id"])
            if (None in row or not name or not identifier or timestamp.tzinfo is None
                    or timestamp > datetime.now(timezone.utc)
                    or not -180 <= longitude <= 180 or not -90 <= latitude <= 90
                    or (accuracy is not None and not 0 < accuracy <= 1000)):
                raise InvalidData("Unusable first-party survey row.")
            accepted.append({"row": index, "external_id": identifier, "name": name, "latitude": latitude,
                             "longitude": longitude, "observed_at": timestamp.isoformat(), "accuracy_m": accuracy,
                             "coordinate_role": "SURVEY_UNVERIFIED", "import_ready": False})
        except (InvalidData, TypeError, KeyError, ValueError, OverflowError):
            rejected.append(index)
    return accepted, rejected
