import hashlib
import json
import shutil
import socket
import sys
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry

enable_geometry(APP, True, print)

from arcgis import LAYER, REGISTRY_FIELDS, SOURCE_ID, enumerate_wards, fetch_boundary, ward_query
from boundary import commit_boundary
from boundary_analysis import (PROVENANCE, boundary_provenance, metric_difference, metric_report,
                               registered_geometry, topology)
from boundary_policy import SourceBlocked
from delimitation import parse_form6, parse_references
from shapely import box
from source_policy import authorize, capabilities
from source_snapshots import replay, snapshot, snapshot_root
from source_transport import ACTIVE, Transport, json_object, public_addresses, read_https, retry_after
from storage import InvalidData, read_csv, write_csv


class GovernedSourceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="onegeo-source-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.config = self.root / "config"
        shutil.copytree(APP / "config", self.config)
        self.scope = ward_query("249630", "01")

    def change_config(self, filename, before, after):
        path = self.config / filename
        value = path.read_text(encoding="utf-8")
        self.assertIn(before, value)
        path.write_text(value.replace(before, after), encoding="utf-8")

    def test_policy_denies_unknown_and_reference_write_before_dispatch(self):
        for field, operation in (("geometry", "acquire"), ("elector", "process"), ("extent", "retain")):
            with self.assertRaises(SourceBlocked):
                authorize(SOURCE_ID, field, operation, purpose="reference", config=self.config)
        sender = unittest.mock.Mock()
        transport = Transport(self.root, config=self.config, sender=sender)
        with self.assertRaises(SourceBlocked):
            transport.fetch(SOURCE_ID, "geometry", "/query", self.scope)
        with self.assertRaises(InvalidData):
            transport.fetch(SOURCE_ID, "identity", "/query", {**self.scope, "returnGeometry": "true"})
        self.assertFalse(transport.folder.exists())
        sender.assert_not_called()

    def test_source_admission_rejects_nonpublic_modes(self):
        for mode in ("METERED", "PAID", "AUTHENTICATED"):
            self.change_config("source_capabilities.csv", "PUBLIC_HTTPS", mode)
            with self.assertRaises(InvalidData):
                capabilities(self.config)
            self.change_config("source_capabilities.csv", mode, "PUBLIC_HTTPS")
        transport = Transport(self.root, config=self.config)
        with self.assertRaises(SourceBlocked):
            transport.fetch("osm_overpass", "poi", "", {"data": "fixture"})
        self.assertFalse(transport.folder.exists())

    def test_forbids_nonpublic_dns_records(self):
        def record(ip):
            return socket.AF_INET, socket.SOCK_STREAM, 0, "", (ip, 443)

        with patch("source_transport.socket.getaddrinfo", return_value=[record("8.8.8.8")]):
            self.assertEqual([str(ip) for ip in public_addresses("example.test")], ["8.8.8.8"])
        for ip in ("127.0.0.1", "169.254.169.254", "::ffff:10.0.0.1", "224.0.0.1"):
            with self.subTest(ip=ip), patch("source_transport.socket.getaddrinfo",
                                             return_value=[record("8.8.8.8"), record(ip)]):
                with self.assertRaises(SourceBlocked):
                    public_addresses("example.test")

    def test_transport_refuses_markup_bad_lengths_and_auth_headers(self):
        endpoint = SimpleNamespace(hostname="example.test", path="/read")
        for pairs, body in (
            ({"Content-Type": "text/html"}, b"<html>Login</html>"),
            ({"Content-Type": "application/json"}, b"<html>Login</html>"),
            ({"Content-Type": "application/json", "Content-Length": "500"}, b"{}"),
            ({"Content-Type": "application/json", "X-Extra": "x" * 16384}, b"{}"),
            ({"Content-Type": "application/json"}, b"x" * 33),
        ):
            with self.subTest(headers=tuple(pairs)), patch("source_transport.PinnedConnection") as connection:
                instance = connection.return_value
                instance.watchdog = None
                response = instance.getresponse.return_value.__enter__.return_value
                response.status = 200
                response.headers = Message()
                for key, value in pairs.items():
                    response.headers[key] = value
                response.getheaders.return_value = list(response.headers.items())
                response.getheader.side_effect = response.headers.get
                response.read.return_value = body
                with self.assertRaises(InvalidData):
                    read_https(endpoint, "f=json", "application/json", 32, 1)
                headers = instance.request.call_args.kwargs["headers"]
                self.assertNotIn("Cookie", headers)
                self.assertNotIn("Authorization", headers)
                instance.close.assert_called_once()

    def test_rate_retry_circuit_and_http_denials(self):
        sender = unittest.mock.Mock(side_effect=[(429, None, "1", None), TimeoutError(),
                                                (503, None, None, None)])
        transport = Transport(self.root, config=self.config, sender=sender)
        with self.assertRaises(SourceBlocked):
            transport.fetch(SOURCE_ID, "identity", "/query", self.scope)
        rows = read_csv(next(transport.folder.glob("*.csv")))
        self.assertEqual([item["outcome"] for item in rows], ["429", "408", "503"])
        reopened = Transport(self.root, config=self.config, sender=sender)
        with self.assertRaisesRegex(SourceBlocked, "saved cooldown"):
            reopened.fetch(SOURCE_ID, "identity", "/query", self.scope)
        self.assertEqual(sender.call_count, 3)
        self.assertEqual(retry_after("Wed, 21 Oct 2015 07:28:00 GMT", 0), 1445412480)
        for status in (302, 403):
            sender = unittest.mock.Mock(return_value=(status, None, None, None))
            blocked = Transport(self.root / str(status), config=self.config, sender=sender)
            with self.assertRaises(SourceBlocked):
                blocked.fetch(SOURCE_ID, "identity", "/query", self.scope)
            sender.assert_called_once()

    def test_reservation_counts_interrupted_attempt_and_enforces_budgets(self):
        sender = unittest.mock.Mock(side_effect=KeyboardInterrupt)
        transport = Transport(self.root, config=self.config, sender=sender, request_limit=1)
        with self.assertRaises(KeyboardInterrupt):
            transport.fetch(SOURCE_ID, "identity", "/query", self.scope)
        rows = read_csv(next(transport.folder.glob("*.csv")))
        self.assertEqual(rows[0]["outcome"], "UNCERTAIN")
        with self.assertRaises(SourceBlocked):
            transport.fetch(SOURCE_ID, "identity", "/query", self.scope)
        for contract in ({"disk_floor": 10 ** 18}, {"runtime": 0}):
            bounded = Transport(self.root, config=self.config, sender=sender, **contract)
            with self.assertRaises(SourceBlocked):
                bounded.fetch(SOURCE_ID, "identity", "/query", self.scope)
        sender.assert_called_once()

    def test_schema_and_incomplete_pages_fail_without_guessing_empty(self):
        metadata = {"name": "Ward", "geometryType": "esriGeometryPolygon",
                    "extent": {"spatialReference": {"wkid": 4326}}, "capabilities": "Query",
                    "maxRecordCount": 1, "fields": [{"name": name, "type": field_type}
                                                   for name, field_type in REGISTRY_FIELDS.items()]}
        row = {"OBJECTID": 1, "DIST_NAME": "BHAGALPUR", "DIST_CODE": 224, "ULB": "Bhagalpur Nagar Nigam",
               "ULB_TYPE": "Nagar Nigam", "ULB_CODE": 249630, "WARD_NO": "01",
               "WARD_CODE": 24963001, "WARD_NAME": "Ward 01"}
        prefix = [metadata, {"count": 2}, {"objectIdFieldName": "OBJECTID", "objectIds": [2, 1]}]
        page = {"features": [{"attributes": row}]}
        for changed, expected in (({"OBJECTID": 2, "WARD_NO": "1"}, "BOUNDARY_CONFLICT"),
                                  ({"OBJECTID": 2, "WARD_NO": "02", "WARD_CODE": 24963002},
                                   "OFFICIAL_WARDS_OBSERVED")):
            with patch("arcgis.fetch_json", side_effect=[*prefix, page, {"features": [{"attributes": {**row, **changed}}]}]):
                self.assertEqual(enumerate_wards("249630")["outcome"], expected)
        for response in ({"features": []}, {"features": [{"attributes": {**row, "ULB_CODE": 249631}}]}):
            with patch("arcgis.fetch_json", side_effect=[*prefix, page, response]):
                with self.assertRaises((SourceBlocked, InvalidData)):
                    enumerate_wards("249630")
        for payload in (b"<html>Sign in</html>", b'{"count":1,"count":2}', b'{"count":NaN}'):
            with self.assertRaises(InvalidData):
                json_object(payload)
        with self.assertRaises(SourceBlocked):
            json_object(b'{"exceededTransferLimit":true}')

    def test_conditional_download_checksum_recovery_and_expiry(self):
        source, field = "overture_places", "poi"
        config_text = "ALLOW,ALLOW,ALLOW,REFERENCE_ONLY,ALLOW,2027-12-28"
        self.change_config("field_policies.csv", config_text, "TEMPORARY,TEMPORARY,TEMPORARY,DENY,DENY,2099-01-01")
        client = SimpleNamespace(config=self.config, fetch=unittest.mock.Mock())
        client.fetch.side_effect = [(b'{"poi":"fixture"}', '"v1"'), (None, None)]
        folder = snapshot_root(self.root, source, field, "fixture")
        pending = folder / (".pending-" + "1" * 32)
        pending.mkdir(parents=True)
        (pending / "payload.bin").write_bytes(b"incomplete")
        args = client, self.root, source, field, "fixture", "", {}
        saved = snapshot(*args, schema="fixture-schema-1", validate=json_object)
        self.assertFalse(pending.exists())
        payload = folder / saved["revision"] / "payload.bin"
        self.assertEqual(json.loads(payload.read_bytes()), {"poi": "fixture"})
        self.assertEqual(snapshot(*args, schema="fixture-schema-1", validate=json_object)["outcome"], "NOT_MODIFIED")
        self.assertEqual(client.fetch.call_args.kwargs["etag"], '"v1"')
        with self.assertRaises(SourceBlocked):
            replay(self.root, self.config, source, field, "fixture")
        self.change_config("field_policies.csv", "2099-01-01", "2000-01-01")
        with self.assertRaises(SourceBlocked):
            replay(self.root, self.config, source, field, "fixture")
        self.assertFalse(payload.exists())
        self.assertTrue((payload.parent / "manifest.json").exists())

    def test_snapshot_disk_budget_and_no_restricted_payload_commit(self):
        client = SimpleNamespace(config=self.config, fetch=unittest.mock.Mock(return_value=(b'{"ok":1}', None)))
        with self.assertRaises(SourceBlocked):
            snapshot(client, self.root, SOURCE_ID, "geometry", "blocked", "/query", self.scope,
                     schema="test", validate=json_object)
        client.fetch.assert_not_called()
        with self.assertRaisesRegex(SourceBlocked, "capacity"):
            snapshot(client, self.root, "overture_places", "poi", "fixture", "", {},
                     capacity=1, schema="test", validate=json_object)
        self.assertEqual(list((self.root / "sources" / "downloads").rglob("payload.bin")), [])

    def test_reference_parsing_is_ward_scoped_and_coordinate_free(self):
        html = ("<table><tr><td>1</td><td>भागलपुर / नगर निगम, भागलपुर / 1</td>"
                "<td>1</td><td>1</td><td>1</td><td>3</td>"
                "<td>पूo - East Road, पo - West Lane, उo - River, दo - South Lane</td>"
                "<td>Download</td></tr></table>")
        self.assertEqual({item["direction"] for item in parse_form6(html.encode(), "01")},
                         {"north", "south", "west", "east"})
        with self.assertRaises(InvalidData):
            parse_form6(html.encode(), "02")
        references = parse_references("Ward 01\nLane: Hill Lane\nPolling area: School Hall\n"
                                      "Historical: Old Town\nNorth: 86.10,25.10\nWard 02\nLane: Other Lane",
                                      ulb="249630", ward="01", source="fixture",
                                      document_url="https://example.test/reference", effective_on="2000-01-01")
        self.assertEqual([item["kind"] for item in references],
                         ["LANE_MENTION", "POLLING_AREA_REFERENCE", "HISTORICAL_DESCRIPTION"])
        self.assertFalse(any("latitude" in item for item in references))

    def test_metric_ward_change_overlap_edge_and_coverage_gap(self):
        primary = box(86.92, 25.24, 86.93, 25.25)
        adjacent = box(86.93, 25.24, 86.94, 25.25)
        overlapping = box(86.925, 25.24, 86.935, 25.25)
        mask = box(86.92, 25.24, 86.945, 25.25)
        self.assertEqual(metric_report(primary)["metric_crs"], "EPSG:32645")
        topology_report = topology(primary, [("02", adjacent), ("03", overlapping)], mask)
        self.assertGreater(topology_report["neighbours"][0]["shared_border_m"], 1000)
        self.assertEqual(topology_report["neighbours"][0]["overlap_m2"], 0)
        self.assertGreater(topology_report["neighbours"][1]["overlap_m2"], 0)
        self.assertGreater(topology_report["uncovered_m2"], 0)
        self.assertGreater(metric_difference(primary, overlapping)["removed_m2"], 0)
        self.assertEqual(metric_difference(primary, primary)["added_m2"], 0)

    def test_registered_arcgis_acquisition_uses_approved_exact_bytes(self):
        from boundary_policy import INPUT_FIELDS, POLICY_FIELDS, eligible_input

        identity = {"OBJECTID": 1561, "ULB": "Bhagalpur Nagar Nigam", "ULB_CODE": 249630,
                    "WARD_NO": "01", "WARD_NAME": "Ward - 01", "WARD_CODE": 24963001,
                    "DIST_NAME": "BHAGALPUR"}
        rings = [[[86.92, 25.24], [86.93, 25.24], [86.93, 25.25], [86.92, 25.25], [86.92, 25.24]]]
        body = json.dumps({"spatialReference": {"wkid": 4326},
                           "features": [{"attributes": identity, "geometry": {"rings": rings}}]}).encode()
        self.change_config("field_policies.csv",
                           "geometry,REVIEW_REQUIRED,REVIEW_REQUIRED,REVIEW_REQUIRED,REVIEW_REQUIRED,REVIEW_REQUIRED,,",
                           "geometry,ALLOW,ALLOW,ALLOW,DENY,ALLOW,2099-01-01,")
        scope = {"source_id": SOURCE_ID, "ulb_code": "249630", "ward_no": "01"}
        registered = {**scope, "source_revision": "fixture-v1", "effective_on": "2000-01-01",
                      "file_sha256": hashlib.sha256(body).hexdigest()}
        for name, fields, row in (
            ("boundary_inputs.csv", INPUT_FIELDS, registered),
            ("boundary_policies.csv", POLICY_FIELDS, {**scope, "disposition": "ALLOW_LOCAL_BOUNDARY",
                                                     "expires_on": "2099-01-01", "evidence_url": LAYER,
                                                     "attribution": "Synthetic test"}),
            ("boundary_provenance.csv", PROVENANCE, {**scope, "source_revision": "fixture-v1", "source_url": LAYER,
                                                    "object_id": "1561", "original_crs": "EPSG:4326",
                                                    "released_on": "2000-01-01", "acquired_on": "2000-01-01"}),
        ):
            path = self.config / name
            path.unlink()
            write_csv(path, fields, [row])
        policy, selected = eligible_input(self.config, SOURCE_ID, "249630", "01", "fixture-v1")
        provenance = boundary_provenance(self.config, selected)
        sender = unittest.mock.Mock(side_effect=[
            (200, json.dumps({"features": [{"attributes": identity}]}).encode(), None, None),
            (200, body, None, '"version-1"'),
        ])
        context = ACTIVE.set(Transport(self.root, config=self.config, sender=sender))
        try:
            raw = fetch_boundary(self.root, "249630", "01", provenance, selected["file_sha256"])
        finally:
            ACTIVE.reset(context)
        self.assertEqual(raw, body)
        committed = commit_boundary(self.root, None, policy, selected, provenance=provenance, payload=raw)
        area = registered_geometry(self.root, self.config, "249630", "01", committed["revision"])
        self.assertGreater(metric_report(area)["area_m2"], 0)
        self.assertEqual((Path(committed["bundle"]) / "source.json").read_bytes(), body)
        self.change_config("field_policies.csv", "2099-01-01", "2000-01-01")
        with self.assertRaises(SourceBlocked):
            registered_geometry(self.root, self.config, "249630", "01", committed["revision"])
