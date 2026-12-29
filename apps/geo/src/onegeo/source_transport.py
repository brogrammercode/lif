"""Bounded signed-out HTTPS reads and crash-conservative request accounting."""

import http.client
import ipaddress
import json
import random
import shutil
import socket
import ssl
from contextvars import ContextVar
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from queue import Empty, Queue
from threading import Thread, Timer
from time import monotonic, sleep, time
from urllib.parse import urlencode
from uuid import uuid4

from boundary_policy import SourceBlocked
from source_policy import CONFIG, authorize, capabilities, https_url
from storage import InvalidData, local_path, read_csv, ward_lock, write_csv


ACTIVE = ContextVar("source_transport", default=None)
FIELDS = ("source_id", "reserved_at", "outcome", "retry_at")
TRANSIENT = {408, 429, 500, 502, 503, 504}


class ReadDeferred(SourceBlocked):
    def __init__(self, reason, retry_at):
        super().__init__(reason)
        self.retry_at = datetime.fromtimestamp(retry_at, timezone.utc)


def public_addresses(host):
    addresses = {ipaddress.ip_address(record[4][0]) for record in
                 socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    for address in addresses:
        canonical = getattr(address, "ipv4_mapped", None) or address
        if not canonical.is_global or canonical.is_multicast or canonical.is_reserved:
            raise SourceBlocked("Source DNS did not resolve exclusively to public unicast IPs.")
    if not addresses:
        raise SourceBlocked("Source DNS returned no addresses.")
    return sorted(addresses, key=lambda address: (address.version, int(address)))


class PinnedConnection(http.client.HTTPSConnection):
    def __init__(self, host, timeout):
        import certifi

        super().__init__(host, timeout=timeout, context=ssl.create_default_context(cafile=certifi.where()))
        self.watchdog = None

    def connect(self):
        deadline = monotonic() + self.timeout
        resolved = Queue(maxsize=1)

        def resolve():
            try:
                resolved.put(public_addresses(self.host))
            except (OSError, ValueError) as error:
                resolved.put(error)

        Thread(target=resolve, daemon=True).start()
        try:
            addresses = resolved.get(timeout=self.timeout)
        except Empty as error:
            raise TimeoutError("Source DNS exceeded its deadline.") from error
        if isinstance(addresses, Exception):
            raise addresses
        address = addresses[0]
        family = socket.AF_INET if address.version == 4 else socket.AF_INET6
        raw = socket.socket(family, socket.SOCK_STREAM)
        try:
            raw.settimeout(max(0.001, deadline - monotonic()))
            raw.connect((str(address), 443))
            raw.settimeout(max(0.001, deadline - monotonic()))
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
            self.watchdog = Timer(max(0.001, deadline - monotonic()), self.interrupt, (self.sock,))
            self.watchdog.daemon = True
            self.watchdog.start()
        except BaseException:
            raw.close()
            raise

    @staticmethod
    def interrupt(sock):
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def retry_after(value, now):
    if not value:
        return 0
    if value.isascii() and value.isdigit() and len(value) <= 9:
        return now + int(value)
    try:
        target = parsedate_to_datetime(value)
        return target.timestamp() if target.tzinfo else 0
    except (TypeError, ValueError, OverflowError):
        return 0


def read_https(endpoint, query, content_type, limit, timeout, etag=None):
    headers = {"Accept": content_type, "User-Agent": "1MORE-Geo/0.1", "Accept-Encoding": "identity"}
    if etag:
        if (len(etag) > 256 or not etag.isascii() or any(ord(character) < 32 for character in etag)
                or not (etag.startswith('"') or etag.startswith('W/"')) or not etag.endswith('"')):
            raise InvalidData("Source validator is invalid.")
        headers["If-None-Match"] = etag
    conn = PinnedConnection(endpoint.hostname, timeout)
    try:
        conn.request("GET", endpoint.path + ("?" + query if query else ""), headers=headers)
        with conn.getresponse() as response:
            received = response.getheaders()
            if sum(len(name) + len(value) for name, value in received) > 16_384:
                raise InvalidData("Source response exceeded its header budget.")
            if response.status != 200:
                return response.status, None, response.getheader("Retry-After"), None
            if (response.headers.get_content_type() != content_type
                    or response.getheader("Content-Encoding", "identity").lower() != "identity"):
                raise InvalidData("Source returned an unapproved content type or encoding.")
            sizes = response.headers.get_all("Content-Length", [])
            if sizes and (len(sizes) != 1 or not sizes[0].isascii() or not sizes[0].isdigit()
                          or len(sizes[0]) > 10 or int(sizes[0]) > limit):
                raise InvalidData("Source response exceeded its byte budget.")
            body = response.read(limit + 1)
            if len(body) > limit or (sizes and len(body) != int(sizes[0])):
                raise InvalidData("Source returned an oversized or incomplete response.")
            if body.lstrip().startswith(b"<") and content_type == "application/json":
                raise InvalidData("Source returned markup in place of JSON.")
            return 200, body, None, response.getheader("ETag")
    finally:
        if conn.watchdog:
            conn.watchdog.cancel()
        conn.close()


class Transport:
    def __init__(self, root, *, config=CONFIG, sender=read_https, runtime=180,
                 request_limit=160, disk_floor=16 * 1024 * 1024):
        self.folder = local_path(root / "sources" / "request_ledger")
        self.config = config
        self.sender = sender
        self.deadline = monotonic() + runtime
        self.request_limit = request_limit
        self.disk_floor = disk_floor
        self.used = 0

    def fetch(self, source, field, suffix, parameters, *, purpose="reference", etag=None):
        authorize(source, field, "acquire", config=self.config, purpose=purpose)
        authorize(source, field, "process", config=self.config, purpose=purpose)
        capability = capabilities(self.config)[source]
        if capability["mode"] != "PUBLIC_HTTPS" or capability["status"] not in {"LIVE_REFERENCE", "LIVE_APPROVED"}:
            raise SourceBlocked("Source is inactive for signed-out HTTPS dispatch.")
        suffixes = {"arcgis": {"", "/query"}, "overpass": {""}, "sec_form6": {""},
                    "geofabrik_checksum": {""}, "geofabrik_index": {""}, "supplemental_document": {""}}
        if capability["adapter"] == "government":
            from government import validate_request

            validate_request(self.config, field, suffix, parameters)
        elif suffix not in suffixes.get(capability["adapter"], set()):
            raise InvalidData("Unsupported source operation.")
        if capability["adapter"] == "arcgis":
            from arcgis import validate_request

            validate_request(field, suffix, parameters)
        elif capability["adapter"] == "sec_form6":
            from delimitation import FORM6_QUERY, FORM6_SOURCE

            if source != FORM6_SOURCE or field != "delimitation" or parameters != FORM6_QUERY:
                raise InvalidData("Unsupported SEC Form 6 request scope.")
        elif capability["adapter"] in {"geofabrik_checksum", "geofabrik_index"}:
            expected = "checksum" if capability["adapter"] == "geofabrik_checksum" else "metadata"
            if field != expected or parameters:
                raise InvalidData("Unsupported Geofabrik publication request.")
        elif capability["adapter"] == "supplemental_document":
            if field != "supplemental" or parameters:
                raise InvalidData("Unsupported supplemental document request.")
        elif capability["adapter"] != "government" and (field != "poi" or set(parameters) != {"data"}):
            raise InvalidData("Unsupported Overpass request scope.")
        endpoint = https_url(capability["url"] + suffix)
        query = urlencode(parameters)
        if len(query) > 8_192:
            raise InvalidData("Outbound query exceeded its byte budget.")
        for attempt in range(3):
            status, body, validator, delay = self.attempt(source, capability, endpoint, query, etag, attempt)
            if status == 200 or (status == 304 and etag):
                return body, validator
            if status in TRANSIENT and (attempt == 2 or not 0 < delay <= 5):
                raise ReadDeferred(f"Source read unavailable (HTTP status {status or 'timeout'}).", time() + delay)
            if status not in TRANSIENT:
                raise SourceBlocked(f"Source read unavailable (HTTP status {status or 'timeout'}).")
            sleep(delay)
        raise AssertionError("Unreachable retry state.")

    def attempt(self, source, capability, endpoint, query, etag, attempt):
        # One in-flight read per managed workspace, including across launcher processes.
        with ward_lock(self.folder / ".transport.lock"):
            now = time()
            path = self.folder / (datetime.fromtimestamp(now, timezone.utc).date().isoformat() + ".csv")
            rows = read_csv(path, FIELDS) if path.exists() else []
            source_rows = [row for row in rows if row["source_id"] == source]
            previous_day = datetime.fromtimestamp(now - 86_400, timezone.utc).date().isoformat()
            previous_path = self.folder / (previous_day + ".csv")
            if not source_rows and previous_path.exists():
                recent = [row for row in read_csv(previous_path, FIELDS) if row["source_id"] == source]
            else:
                recent = source_rows
            limit = int(capability["max_bytes"])
            if (self.used >= self.request_limit or len(rows) >= 300
                    or len(source_rows) >= int(capability["request_limit"])
                    or shutil.disk_usage(self.folder).free < self.disk_floor + limit):
                raise SourceBlocked("Source read exceeded its request or disk budget.")
            if recent:
                last = recent[-1]
                if float(last["retry_at"]) > now:
                    raise ReadDeferred("Source retry is deferred by its saved cooldown.", float(last["retry_at"]))
                # Single-token bucket, with the last reservation surviving process exit.
                sleep(max(0, float(last["reserved_at"]) + int(capability["interval_ms"]) / 1000 - now))
            remaining = self.deadline - monotonic()
            if remaining < 1:
                raise SourceBlocked("Source runtime budget exhausted.")
            row = {"source_id": source, "reserved_at": time(), "outcome": "UNCERTAIN", "retry_at": 0}
            rows.append(row)
            self.save(path, rows)
            self.used += 1
            try:
                status, body, retry, validator = self.sender(endpoint, query, capability["format"], limit,
                                                              min(12, remaining), etag)
            except ssl.SSLError as error:
                self.finish(path, rows, "TLS_REJECTED")
                raise SourceBlocked("Source TLS validation failed.") from error
            except (OSError, http.client.HTTPException):
                status, body, retry, validator = 408, None, None, None
            except (InvalidData, SourceBlocked):
                self.finish(path, rows, "REJECTED")
                raise
            delay = 0
            if status in TRANSIENT:
                now = time()
                delay = max(0.35 * 2 ** attempt + random.uniform(0, 0.1), retry_after(retry, now) - now)
                if attempt == 2:
                    delay = max(delay, 60)
                self.finish(path, rows, str(status), now + delay)
            else:
                self.finish(path, rows, str(status), time() + 60 if status in {401, 403} else 0)
            return status, body, validator, delay

    def finish(self, path, rows, status, retry_at=0):
        rows[-1].update(outcome=status, retry_at=retry_at)
        self.save(path, rows)

    @staticmethod
    def save(path, rows):
        temporary = path.with_name(f".pending-{uuid4().hex}.csv")
        try:
            write_csv(temporary, FIELDS, rows)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def json_object(body):
    try:
        def unique(pairs):
            result = dict(pairs)
            if len(result) != len(pairs):
                raise InvalidData("Source returned duplicate JSON properties.")
            return result

        def reject_constant(_):
            raise InvalidData("Source returned a non-finite JSON number.")

        result = json.loads(body, object_pairs_hook=unique, parse_constant=reject_constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise InvalidData("Source returned malformed JSON.") from error
    if not isinstance(result, dict) or "error" in result or result.get("exceededTransferLimit"):
        raise SourceBlocked("Source returned an error or incomplete response.")
    return result
