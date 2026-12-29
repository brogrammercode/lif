"""Extract labelled, coordinate-free locality references from reviewed text."""

import hashlib
import re
from datetime import date, datetime, timezone
from html.parser import HTMLParser

from boundary_policy import SourceBlocked
from source_policy import authorize, https_url
from storage import InvalidData, local_path, safe_id


LABELS = {
    "north": "BOUNDARY_REFERENCE", "south": "BOUNDARY_REFERENCE",
    "east": "BOUNDARY_REFERENCE", "west": "BOUNDARY_REFERENCE",
    "उत्तर": "BOUNDARY_REFERENCE", "दक्षिण": "BOUNDARY_REFERENCE",
    "पूर्व": "BOUNDARY_REFERENCE", "पश्चिम": "BOUNDARY_REFERENCE",
    "road": "LANE_MENTION", "lane": "LANE_MENTION", "सड़क": "LANE_MENTION", "गली": "LANE_MENTION",
    "historical": "HISTORICAL_DESCRIPTION", "पूर्व विवरण": "HISTORICAL_DESCRIPTION",
    "polling area": "POLLING_AREA_REFERENCE", "मतदान क्षेत्र": "POLLING_AREA_REFERENCE",
}
FORM6_SOURCE = "bihar_sec_form6"
FORM6_URL = "https://sec.bihar.gov.in/ForPublic/NagarNikayPopulationReport.aspx?DID=22&SID=3&SN=311"
FORM6_QUERY = {"DID": 22, "SID": 3, "SN": 311}
FORM6_DIRECTIONS = {"पू": "east", "प": "west", "उ": "north", "द": "south"}
FORM6_MARKER = re.compile(r"(पू|प|उ|द)\s*[oO०॰.]\s*[-–:]\s*")


class Form6Table(HTMLParser):
    def __init__(self, ward):
        super().__init__()
        self.pattern = re.compile(rf"भागलपुर\s*/\s*नगर निगम\s*,?\s*भागलपुर\s*/\s*0*{int(ward)}")
        self.matches = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        if tag == "td" and self.rows:
            self.rows[-1].append([])

    def handle_data(self, data):
        if self.rows and self.rows[-1]:
            self.rows[-1][-1].append(data)

    def handle_endtag(self, tag):
        if tag != "tr" or not self.rows:
            return
        cells = [" ".join("".join(parts).split()) for parts in self.rows.pop()]
        if (len(cells) == 7 or (len(cells) == 8 and cells[7] == "Download")) and self.pattern.fullmatch(cells[1]):
            self.matches.append(cells[6])


def parse_form6(payload, ward):
    parser = Form6Table(ward)
    parser.feed(payload.decode("utf-8-sig"))
    parser.close()
    if len(parser.matches) != 1:
        raise InvalidData("SEC Form 6 did not contain one matching municipal ward row.")
    boundary = parser.matches[0]
    markers = list(FORM6_MARKER.finditer(boundary))
    if len(markers) != 4 or {match[1] for match in markers} != set(FORM6_DIRECTIONS):
        raise InvalidData("SEC Form 6 directions are incomplete or ambiguous.")
    results = []
    for index, marker in enumerate(markers):
        stop = markers[index+1].start() if index+1 < len(markers) else len(boundary)
        value = boundary[marker.end():stop].strip(" ,;")
        if not value or len(value) > 200 or "@" in value or re.search(r"[0-9]{6,}", value):
            raise InvalidData("SEC Form 6 contains an unusable locality reference.")
        results.append({"direction": FORM6_DIRECTIONS[marker[1]], "text": value, "kind": "BOUNDARY_REFERENCE"})
    return results


def form6_reference(config, ulb, ward):
    from source_transport import ACTIVE

    client = ACTIVE.get()
    if client is None or ulb != "249630" or not re.fullmatch(r"[0-9]{1,2}", ward) or not 1 <= int(ward) <= 51:
        raise SourceBlocked("SEC Form 6 is available only for the configured Bhagalpur ward scope.")
    authorize(FORM6_SOURCE, "delimitation", "export", config=config, purpose="reference")
    payload, _ = client.fetch(FORM6_SOURCE, "delimitation", "", FORM6_QUERY)
    return {"outcome": "DELIMITATION_REFERENCE_ONLY", "ulb_code": ulb, "ward_no": ward.zfill(2),
            "source_id": FORM6_SOURCE, "document_url": FORM6_URL, "effective_on": None,
            "retrieved_at": datetime.now(timezone.utc).isoformat(), "sha256": hashlib.sha256(payload).hexdigest(),
            "references": parse_form6(payload, ward)}


def parse_references(text, *, ulb, ward, source, document_url, effective_on):
    safe_id(ulb)
    safe_id(ward)
    https_url(document_url)
    date.fromisoformat(effective_on)
    result = []
    active = False
    for line_number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        header = re.fullmatch(r"(?:ward|वार्ड)\s+([0-9]{1,4})\s*:?", line, re.IGNORECASE)
        if header:
            active = int(header.group(1)) == int(ward)
            continue
        label, separator, value = line.partition(":")
        key = label.strip().casefold()
        value = " ".join(value.split())
        if (not active or not separator or key not in LABELS or not value or len(value) > 200
                or value[0] in "=+-@" or "@" in value or re.search(r"[0-9]{6,}", value)
                or re.search(r"[-+]?\d+\.\d+\s*[, ]\s*[-+]?\d+\.\d+", value)):
            continue
        result.append({"ulb_code": ulb, "ward_no": ward, "kind": LABELS[key], "label": key,
                       "text": value, "line": line_number, "source_id": source,
                       "document_url": document_url, "effective_on": effective_on})
    return result


def read_references(config, path, *, source, document_url, effective_on, ulb, ward, expected_sha256):
    for operation in ("acquire", "process", "export"):
        rule = authorize(source, "delimitation", operation, config=config, purpose="reference")
    if https_url(rule["evidence_url"]).hostname != https_url(document_url).hostname:
        raise InvalidData("Delimitation document host does not match policy evidence.")
    with local_path(path).open("rb") as stream:
        payload = stream.read(256 * 1024 + 1)
    if len(payload) > 256 * 1024 or hashlib.sha256(payload).hexdigest() != expected_sha256:
        raise InvalidData("Delimitation document exceeds its limit or fails checksum verification.")
    return {"outcome": "DELIMITATION_REFERENCES", "sha256": expected_sha256,
            "references": parse_references(payload.decode("utf-8-sig"), ulb=ulb, ward=ward,
                                           source=source, document_url=document_url, effective_on=effective_on)}
