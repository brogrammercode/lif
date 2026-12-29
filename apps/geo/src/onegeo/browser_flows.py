"""Fixed public browser flows with bounded transport and metadata-only receipts."""

import base64
import json
import os
import re
import platform
import subprocess
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode, urljoin
from urllib.request import build_opener
from uuid import uuid4

from boundary_policy import SourceBlocked
from delimitation import FORM6_QUERY, parse_form6
from geometry_runtime import NoRedirect
from source_policy import authorize, capabilities, https_url
from source_snapshots import snapshot
from storage import InvalidData, digest, local_path, read_csv, read_json, safe_id, staged_directory, ward_lock, write_csv


FIELDS = ("flow_id", "source_id", "field", "action", "navigation_url", "download_url",
          "status", "evidence_url", "checked_on")
RECEIPT = ("run_id", "flow_id", "source_id", "stage", "status", "observed_at", "artifact_revision")


def flows(config):
    result = {}
    for row in read_csv(config / "browser_flows.csv", FIELDS):
        key = safe_id(row["flow_id"])
        https_url(row["navigation_url"])
        https_url(row["evidence_url"])
        date.fromisoformat(row["checked_on"])
        if row["download_url"] and https_url(row["download_url"]).hostname != https_url(row["navigation_url"]).hostname:
            raise InvalidData("Browser download must use its approved origin.")
        if (key in result or row["source_id"] not in capabilities(config)
                or row["action"] not in {"REFERENCE", "DOWNLOAD"}
                or row["status"] not in {"ELIGIBLE", "REVIEW_REQUIRED", "MANUAL_REFERENCE_ONLY", "BLOCKED_TERMS"}
                or (row["status"] == "ELIGIBLE" and row["action"] == "DOWNLOAD" and not row["download_url"])):
            raise InvalidData("Invalid browser workflow admission.")
        result[key] = row
    return result


class MarkupStatus(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocked = False
        self.in_title = False
        self.title = []
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        fields = dict(attrs)
        if tag == "a" and fields.get("href"):
            self.anchors.add(fields["href"])
        if tag == "input" and (fields.get("type") or "").casefold() == "password":
            self.blocked = True
        if any("captcha" in (fields.get(name) or "").casefold()
               for name in ("id", "name", "src")):
            self.blocked = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, value):
        if self.in_title:
            self.title.append(value)


def inspect_markup(payload):
    parser = MarkupStatus()
    parser.feed(payload.decode("utf-8-sig"))
    parser.close()
    if parser.blocked or re.search(r"\b(sign[ -]?in|log[ -]?in|captcha|just a moment|access denied)\b",
                                   " ".join(parser.title), flags=re.IGNORECASE):
        raise SourceBlocked("LOGIN_OR_CHALLENGE")
    return parser.anchors


def browser_executable():
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        base = os.getenv(variable)
        if not base:
            continue
        for relative in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
            path = Path(base) / relative
            if path.is_file():
                return path
    return None


def browser_runtime(app):
    lock = read_json(app / "browser.lock.json")
    version, checksum = lock["version"], lock["sha256"]
    if (platform.machine().upper() != "AMD64" or not re.fullmatch(r"24\.\d+\.\d+", version)
            or not re.fullmatch(r"[a-f0-9]{64}", checksum)
            or lock["url"] != f"https://nodejs.org/dist/v{version}/win-x64/node.exe"):
        raise InvalidData("Browser runtime lock or platform is unsupported.")
    target = local_path(app / ".runtime" / f"node-{version}-{checksum[:12]}")
    executable = target / "node.exe"
    if not target.is_dir():
        with ward_lock(target.parent / ".browser-bootstrap.lock"):
            if not target.is_dir():
                with staged_directory(target) as stage:
                    candidate = stage / "node.exe"
                    with build_opener(NoRedirect()).open(lock["url"], timeout=30) as response, candidate.open("xb") as stream:
                        remaining = 96 * 1024 * 1024
                        while block := response.read(65536):
                            remaining -= len(block)
                            if remaining < 0:
                                raise InvalidData("Browser runtime download exceeds the pinned size limit.")
                            stream.write(block)
                    if digest(candidate) != checksum:
                        raise InvalidData("Browser runtime checksum failed.")
    if not executable.is_file() or digest(executable) != checksum:
        raise InvalidData("Cached browser runtime checksum failed.")
    return executable


def render(root, url, payload):
    browser = browser_executable()
    if not browser:
        raise SourceBlocked("BROWSER_UNAVAILABLE")
    if len(payload) > 512 * 1024:
        raise InvalidData("Browser document exceeds the bounded render limit.")
    node = browser_runtime(Path(__file__).resolve().parents[2])
    base = local_path(root / "source_scratch" / "browser_contexts")
    base.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="public-", dir=base, ignore_cleanup_errors=True) as profile:
        try:
            process = subprocess.run(
                [node, str(Path(__file__).with_name("browser_worker.mjs")), str(browser), profile],
                input=json.dumps({"url": url, "html": base64.b64encode(payload).decode("ascii")}).encode(),
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=19, check=False,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise SourceBlocked("BROWSER_UNAVAILABLE") from error
        if process.returncode or not process.stdout:
            raise SourceBlocked("BROWSER_UNAVAILABLE")
    result = json.loads(process.stdout)
    if (not isinstance(result, dict) or set(result) != {"table_count", "challenge", "off_scope_blocked"}
            or type(result["table_count"]) is not int or result["table_count"] < 1
            or type(result["challenge"]) is not bool or type(result["off_scope_blocked"]) is not int):
        raise InvalidData("Browser DOM receipt is invalid.")
    if result["challenge"]:
        raise SourceBlocked("LOGIN_OR_CHALLENGE")
    return result


def checksum_document(body):
    if not re.fullmatch(rb"[a-fA-F0-9]{32}[ \t]+\*?(?:\./)?eastern-zone-260101\.osm\.pbf(?:\r?\n)?", body):
        raise InvalidData("Publisher checksum download does not match the approved dated extract.")
    return body.split()[0].decode("ascii").lower()


def failure(error):
    reason = str(error)
    if reason in {"BROWSER_UNAVAILABLE", "LOGIN_OR_CHALLENGE"}:
        return reason
    for code, status in (("302", "REDIRECT_REFUSED"), ("301", "REDIRECT_REFUSED"), ("303", "REDIRECT_REFUSED"),
                         ("307", "REDIRECT_REFUSED"), ("308", "REDIRECT_REFUSED"),
                         ("401", "ACCESS_DENIED"), ("403", "ACCESS_DENIED"), ("429", "RATE_LIMITED")):
        if f"HTTP status {code}" in reason:
            return status
    return "SOURCE_UNAVAILABLE"


def run_flow(client, root, config, identity, *, browser=render):
    row = flows(config).get(identity)
    if row is None:
        raise InvalidData("Select a registered browser workflow.")
    source = row["source_id"]
    field = row["field"]
    outcome = row["status"]
    stage = "ADMISSION"
    revision = ""
    result = {"source_id": source, "flow_id": identity, "evidence_url": row["evidence_url"]}
    try:
        if outcome == "ELIGIBLE":
            policy = authorize(source, field, "acquire", config=config, purpose="reference")
            authorize(source, field, "process", config=config, purpose="reference")
            authorize(source, field, "export", config=config, purpose="reference")
            if client is None:
                raise SourceBlocked("SOURCE_UNAVAILABLE")
            source_url = capabilities(config)[source]["url"]
            stage = "NAVIGATION" if row["action"] == "REFERENCE" else "DOWNLOAD"
            if identity == "sec_form6" and source_url == row["navigation_url"]:
                payload, _ = client.fetch(source, field, "", FORM6_QUERY)
                inspect_markup(payload)
                directions = parse_form6(payload, "01")
                dom = browser(root, source_url + "?" + urlencode(FORM6_QUERY), payload)
                result.update(direction_count=len(directions), **dom, attribution=policy["attribution"])
                outcome = "PUBLIC_REFERENCE_VERIFIED"
            elif identity == "geofabrik_checksum" and source_url == row["download_url"]:
                stage = "NAVIGATION"
                if capabilities(config)["geofabrik_index"]["url"] != row["navigation_url"]:
                    raise InvalidData("Browser publisher page changed registration.")
                markup, _ = client.fetch("geofabrik_index", "metadata", "", {})
                anchors = inspect_markup(markup)
                if not any(urljoin(row["navigation_url"], href) == source_url for href in anchors):
                    raise SourceBlocked("SOURCE_UNAVAILABLE")
                result.update(browser(root, row["navigation_url"], markup))
                stage = "DOWNLOAD"
                artifact = snapshot(client, root, source, field, identity, "", {},
                                    schema="geofabrik-eastern-zone-checksum-1",
                                    validate=checksum_document, capacity=16 * 1024)
                revision = artifact["revision"]
                result["attribution"] = policy["attribution"]
                outcome = "PUBLIC_DOWNLOAD_VERIFIED"
            else:
                raise InvalidData("Eligible browser flow has no exact configured implementation.")
    except SourceBlocked as error:
        outcome = failure(error) if stage != "ADMISSION" else "POLICY_DENIED"
        if stage == "DOWNLOAD" and outcome == "SOURCE_UNAVAILABLE":
            outcome = "DOWNLOAD_FAILED"
    except (InvalidData, UnicodeError):
        outcome = "DOWNLOAD_INVALID" if stage == "DOWNLOAD" else "DOCUMENT_INVALID"
    run_id = "browser-" + uuid4().hex
    folder = root / "sources" / "browser_receipts"
    with ward_lock(folder / ".receipt.lock"):
        write_csv(folder / (run_id + ".csv"), RECEIPT, [{
            "run_id": run_id, "flow_id": row["flow_id"], "source_id": source, "stage": stage,
            "status": outcome, "observed_at": datetime.now(timezone.utc).isoformat(),
            "artifact_revision": revision,
        }])
    return {**result, "outcome": outcome, "run_id": run_id, "artifact_revision": revision, "stage": stage}
