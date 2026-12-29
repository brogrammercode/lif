"""Reviewed polling catchments and public-works references from scoped documents."""

import csv
import hashlib
import io
import re
from html.parser import HTMLParser

from locality_graph import feature_id, relation, text_value
from source_policy import authorize, https_url
from storage import InvalidData, local_path


POLLING_FIELDS = ("ulb_code", "ward_no", "section", "page", "row", "booth_id", "station", "catchment")
WORKS_FIELDS = ("ulb_code", "ward_no", "page", "row", "reference_id", "kind", "name", "locality")
DOCUMENT_FIELDS = ("document_id", "source_id", "field", "url", "filename", "sha256",
                   "format", "ulb_code", "ward_no", "observed_on", "effective_on")


class CivicTable(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.stack = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.stack.append({"rows": [], "row": None, "cell": None})
        if not self.stack:
            return
        table = self.stack[-1]
        if tag == "tr":
            table["row"] = []
        elif tag in {"td", "th"} and table["row"] is not None:
            table["cell"] = []
        elif tag == "br" and table["cell"] is not None:
            table["cell"].append(" ")

    def handle_data(self, text):
        if self.stack and self.stack[-1]["cell"] is not None:
            self.stack[-1]["cell"].append(text)

    def handle_endtag(self, tag):
        if not self.stack:
            return
        table = self.stack[-1]
        if tag in {"td", "th"} and table["cell"] is not None:
            table["row"].append(text_value("".join(table["cell"])))
            table["cell"] = None
        elif tag == "tr" and table["row"] is not None:
            table["rows"].append(table["row"])
            table["row"] = None
        elif tag == "table":
            self.tables.append(self.stack.pop()["rows"])


def document_rows(payload, expected, document_format):
    text = payload.decode("utf-8-sig")
    if document_format == "html":
        parser = CivicTable()
        parser.feed(text)
        parser.close()
        tables = [rows for rows in parser.tables if rows and tuple(rows[0]) == expected]
        if len(tables) != 1 or any(len(row) != len(expected) for row in tables[0]):
            raise InvalidData("Reviewed civic HTML table changed schema or is ambiguous.")
        return [dict(zip(expected, row)) for row in tables[0][1:]]
    reader = csv.DictReader(io.StringIO(text), strict=True)
    rows = list(reader)
    if tuple(reader.fieldnames or ()) != expected or any(None in row or None in row.values() for row in rows):
        raise InvalidData("Reviewed civic CSV has an incomplete or unexpected schema.")
    return rows


def form_a_rows(payload, ulb, ward):
    """Read only booth, building and catchment fields from the municipal SEC table."""
    parser = CivicTable()
    parser.feed(payload.decode("utf-8-sig"))
    parser.close()
    scope = re.compile(rf"जिला\s*-\s*BHAGALPUR.*नगरपालिका का नाम\s*-\s*नगर निगम,\s*भागलपुर.*वार्ड संख्या\s*-\s*0*{int(ward)}(?:\s|$)",
                       re.IGNORECASE)
    if ulb != "249630":
        raise InvalidData("No official Form A table schema is registered for this municipality.")
    tables = [rows for rows in parser.tables if any(scope.search(" ".join(row)) for row in rows)
              and any(len(row) == 9 and "मतदान केंद्र संख्या" in row[1] and "मुहल्ला/गली" in row[3]
                      for row in rows)]
    if len(tables) != 1:
        raise InvalidData("SEC Form A did not identify one matching ward and polling table.")
    records = []
    for row in tables[0]:
        if len(row) != 9 or not re.fullmatch(r"[0-9]{1,4}", row[0]) or not re.fullmatch(r"[0-9]{1,4}/[0-9]{1,4}", row[1]):
            continue
        if int(row[1].split("/")[0]) != int(ward) or not all(row[index] for index in (2, 3)):
            raise InvalidData("SEC Form A returned an incomplete or mismatched booth row.")
        records.append(dict(zip(POLLING_FIELDS, (ulb, ward, "SEC Form A", "1", row[0], row[1], row[2], row[3]))))
    if not records:
        raise InvalidData("SEC Form A contained no complete scoped polling records.")
    return records


def read_document(path, config, *, source, field, checksum):
    for operation in ("acquire", "process", "retain", "derive"):
        rule = authorize(source, field, operation, config=config)
    with local_path(path).open("rb") as stream:
        body = stream.read(512 * 1024 + 1)
    if len(body) > 512 * 1024 or hashlib.sha256(body).hexdigest() != checksum:
        raise InvalidData("Civic document exceeds its read limit or differs from the registered checksum.")
    return body, rule


def parse_document(payload, *, ulb, ward, source, field, document_format, source_url, evidence_date, attribution,
                   effective_on=""):
    https_url(source_url)
    if (field not in {"polling", "public_works"} or document_format not in {"html", "csv", "sec_form_a"}
            or (document_format == "sec_form_a" and field != "polling")):
        raise InvalidData("Unsupported civic document type.")
    rows = (form_a_rows(payload, ulb, ward) if document_format == "sec_form_a"
            else document_rows(payload, POLLING_FIELDS if field == "polling" else WORKS_FIELDS, document_format))
    if len(rows) > 1000:
        raise InvalidData("Civic document row cap exceeded.")
    records, links, seen = {}, [], set()
    common = {"source_id": source, "source_url": source_url, "observed_on": evidence_date,
              "effective_on": effective_on, "declared_ward": ward, "geometry": None, "attribution": attribution}
    for supplied in rows:
        row = {key: text_value(value) for key, value in supplied.items()}
        if row["ulb_code"] != ulb or not re.fullmatch(r"[0-9]{1,4}", row["ward_no"]):
            continue
        if int(row["ward_no"]) != int(ward):
            continue
        if not re.fullmatch(r"[1-9][0-9]{0,4}", row["page"]) or not re.fullmatch(r"[1-9][0-9]{0,5}", row["row"]):
            raise InvalidData("Civic row lacks page and row provenance.")
        anchor = f"page-{row['page']}-row-{row['row']}"
        if anchor in seen:
            raise InvalidData("Civic document repeats an evidence row.")
        seen.add(anchor)
        if field == "public_works":
            if row["kind"] not in {"utility", "ward_development"} or not row["reference_id"] or not row["name"]:
                raise InvalidData("Public works row lacks a typed reference.")
            records[anchor] = {**common, "record_id": anchor, "official_code": row["reference_id"],
                               "kind": row["kind"], "name": row["name"], "locality": row["locality"]}
            continue
        if not all(row[key] for key in ("booth_id", "station", "section", "catchment")):
            raise InvalidData("Polling evidence lacks a booth, station, section or catchment.")
        booth = f"booth-{ulb}-{ward}-{row['booth_id']}"
        station = {**common, "record_id": booth, "kind": "polling_station", "name": row["station"],
                   "official_code": row["booth_id"]}
        if booth in records and records[booth] != station:
            raise InvalidData("One official booth ID identifies conflicting polling stations.")
        records[booth] = station
        for ordinal, label in enumerate(re.split(r"\s*[;|]\s*", row["catchment"]), 1):
            label = text_value(label)
            if not label:
                continue
            key = f"{anchor}-area-{ordinal}"
            records[key] = {**common, "record_id": key, "kind": "polling_area", "name": label}
            links.append(relation(feature_id(source, key), "polling_catchment_of", feature_id(source, booth),
                                  source, key, f"{row['section']} / page {row['page']} / row {row['row']}", effective_on))
    return list(records.values()), links, {"status": "PARSED" if seen else "NO_SCOPED_ROWS",
                                         "scoped_rows": len(seen), "input_rows": len(rows)}
