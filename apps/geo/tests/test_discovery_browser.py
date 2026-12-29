import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry

enable_geometry(APP, True, print)

from boundary_policy import SourceBlocked
from browser_flows import browser_runtime, checksum_document, flows, render, run_flow
from civic_documents import parse_document
from government import collect, layer_row, validate_request
from locality_graph import assemble, commit_graph, name_key
from named_osm import tagged_feature
from shapely import LineString, Point, box
from shapely.geometry import mapping
from storage import InvalidData, read_csv


FORM6 = ("<table><tr><td>1</td><td>भागलपुर / नगर निगम, भागलपुर / 1</td>"
         "<td>1</td><td>1</td><td>1</td><td>3</td><td>पूo - East Road, पo - West Lane, उo - River, दo - South Lane</td>"
         "<td>Download</td></tr></table>").encode()
FORM_A = ("<table><tr><td>जिला - BHAGALPUR (भागलपुर) नगरपालिका का नाम - नगर निगम, भागलपुर वार्ड संख्या - 1</td></tr>"
          "<tr><th>क्रमांक</th><th>मतदान केंद्र संख्या</th><th>स्थान</th><th>मतदान केंद्र का विस्तार (मुहल्ला/गली)</th>"
          "<th>Other</th><th>Other</th><th>Other</th><th>Other</th><th>Other</th></tr>"
          "<tr><td>1</td><td>01/01</td><td>Fixture School</td><td>Fixture Lane; Test Colony</td>"
          "<td>IGNORED</td><td>IGNORED</td><td>IGNORED</td><td>IGNORED</td><td>IGNORED</td></tr></table>").encode()
CHECKSUM = b"66b664bcbe6e59ac6c158720f0048649  eastern-zone-260101.osm.pbf\n"
DOM = {"table_count": 1, "challenge": False, "off_scope_blocked": 0}


class DiscoveryBrowserTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="onegeo-discovery-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.config = self.root / "config"
        shutil.copytree(APP / "config", self.config)

    def rewrite(self, filename, original, replacement):
        path = self.config / filename
        text = path.read_text(encoding="utf-8")
        self.assertIn(original, text)
        path.write_text(text.replace(original, replacement), encoding="utf-8")

    def test_live_style_form_a_booth_links_never_copy_school_coordinates(self):
        rows, links, summary = parse_document(
            FORM_A, ulb="249630", ward="01", source="bihar_sec", field="polling", document_format="sec_form_a",
            source_url="https://sec.bihar.gov.in/forpublic/ListOfPollingBooth.aspx",
            evidence_date="2026-12-28", attribution="Fixture")
        self.assertEqual(summary["scoped_rows"], 1)
        self.assertEqual(len(rows), 3)
        self.assertEqual({item["predicate"] for item in links}, {"polling_catchment_of"})
        self.assertEqual(len({edge["object_id"] for edge in links}), 1)
        self.assertTrue(all(row["geometry"] is None for row in rows))
        self.assertNotIn("IGNORED", str(rows))
        graph = assemble(rows, ulb="249630", ward="01", extent=[], explicit_relations=links)
        self.assertEqual(len(graph["tables"]["relations.csv"]), 2)
        self.assertEqual(graph["geometry"]["features"], [])

    def test_same_locality_name_across_wards_only_joins_unique_scope(self):
        fixture = {"source_id": "osm_eastern_zone", "source_url": "https://www.openstreetmap.org/node/1",
                   "observed_on": "2026-12-28", "attribution": "Fixture"}
        records = [
            {**fixture, "record_id": "locality-1", "kind": "locality", "name": "Green Colony",
             "declared_ward": "01", "aliases": ["Green-colony"]},
            {**fixture, "record_id": "locality-2", "kind": "locality", "name": "Green Colony", "declared_ward": "02"},
            {**fixture, "record_id": "office-1", "kind": "institution", "name": "Office",
             "declared_ward": "01", "locality": "Green-colony", "geometry": mapping(Point(86.99, 25.25))},
            {**fixture, "record_id": "cross-1", "kind": "road", "name": "Main Road", "declared_ward": "01",
             "geometry": mapping(LineString([(86.92, 25.25), (86.94, 25.25)]))},
        ]
        scope = {"ulb": "249630", "ward": "01", "extent": [], "boundary": box(86.91, 25.24, 86.93, 25.26)}
        graph = assemble(records, **scope)
        states = {row["record_id"]: row["ward_status"] for row in graph["tables"]["features.csv"]}
        self.assertEqual(states, {"cross-1": "CROSSES_BOUNDARY", "locality-1": "UNLOCATED",
                                  "locality-2": "UNLOCATED", "office-1": "WARD_CONFLICT"})
        self.assertEqual(len(graph["tables"]["relations.csv"]), 1)
        graph = assemble([*records, {**records[0], "record_id": "locality-3"}], **scope)
        self.assertEqual(graph["tables"]["relations.csv"], [])
        self.assertIn("LOCALITY_AMBIGUOUS", {row["reason"] for row in graph["tables"]["leads.csv"]})
        self.assertNotEqual(name_key("गली"), name_key("गला"))

    def test_licensed_geometry_bundle_is_idempotent_and_geometry_roles_are_distinct(self):
        road = tagged_feature({"name": "Fixture Road", "highway": "residential"},
                              LineString([(86.92, 25.25), (86.94, 25.25)]), "way", 3, "2026-12-28")
        locality = tagged_feature({"name": "Fixture Colony", "place": "suburb", "name:hi": "कॉलोनी"},
                                  box(86.92, 25.25, 86.94, 25.26), "relation", 4, "2026-12-28")
        primary = tagged_feature({"name": "Fixture School", "amenity": "school", "addr:street": "Fixture Road"},
                                 Point(86.92, 25.25), "node", 7, "2026-12-28")
        graph = assemble([primary, road, locality], ulb="249630", ward="01", extent=[86.91, 25.24, 86.95, 25.27])
        self.assertEqual({row["geometry_role"] for row in graph["tables"]["features.csv"]},
                         {"OBSERVED_LINE", "OBSERVED_AREA", "OBSERVED_POINT"})
        self.assertEqual(graph["tables"]["relations.csv"][0]["predicate"], "along")
        audit = {"policies": [("osm_eastern_zone", "named_features")], "coverage": []}
        first = commit_graph(self.root, self.config, graph, audit)
        self.assertEqual(first, commit_graph(self.root, self.config, graph, audit))
        self.assertEqual(first["geometry_count"], 3)
        self.assertEqual(first["import_ready"], 0)

    def test_utility_and_development_address_remain_unlocated(self):
        csv = ("ulb_code,ward_no,page,row,reference_id,kind,name,locality\n"
               "249630,01,2,1,WORK-26,utility,Water pipeline renewal,Fixture Lane\n"
               "249630,01,2,2,WORK-27,ward_development,Drain repair,Fixture Lane\n").encode()
        rows, _, report = parse_document(csv, ulb="249630", ward="01", source="bihar_sec", field="public_works",
                                         document_format="csv", source_url="https://example.test/works",
                                         evidence_date="2026-12-28", attribution="Fixture")
        self.assertEqual(report["scoped_rows"], 2)
        graph = assemble(rows, ulb="249630", ward="01", extent=[])
        self.assertEqual(graph["geometry"]["features"], [])
        self.assertEqual({row["reason"] for row in graph["tables"]["leads.csv"]}, {"UNLOCATED", "LOCALITY_UNRESOLVED"})

    def test_government_layer_blocks_live_features_and_reconciles_allowed_fixture(self):
        client = SimpleNamespace(config=self.config, fetch=Mock())
        layer = layer_row(self.config, "important_places")
        with self.assertRaises(SourceBlocked):
            collect(client, layer, "249630", "01")
        client.fetch.assert_not_called()
        self.rewrite("field_policies.csv",
                     "bihar_public_layers,institution,REVIEW_REQUIRED,REVIEW_REQUIRED,REVIEW_REQUIRED,REVIEW_REQUIRED,REVIEW_REQUIRED,,",
                     "bihar_public_layers,institution,ALLOW,ALLOW,ALLOW,ALLOW,ALLOW,2099-12-28,")
        self.rewrite("government_layers.csv", "Wardname,Ulb_code,,RIGHTS_REVIEW", "Wardname,Ulb_code,,APPROVED")
        layer = layer_row(self.config, "important_places")
        field_types = {"OBJECTID": "OID", "BoothName": "String", "Id": "Double",
                       "Wardname": "String", "Ulb_code": "Double"}
        metadata = {"fields": [{"name": key, "type": "esriFieldType" + value} for key, value in field_types.items()],
                    "capabilities": "Map,Query", "maxRecordCount": 1, "geometryType": "esriGeometryPoint",
                    "extent": {"spatialReference": {"wkid": 4326}}}
        first = {"attributes": {"OBJECTID": 1, "BoothName": "School", "Id": 287.0, "Wardname": "01", "Ulb_code": 249630.0},
                 "geometry": {"x": 86.92, "y": 25.25}}
        second = {"attributes": {**first["attributes"], "OBJECTID": 2, "BoothName": "Annex", "Id": 288.0}}
        feature_page = {"spatialReference": {"wkid": 4326}, "features": [first]}
        responses = [metadata, {"count": 2}, {"objectIds": [2, 1], "objectIdFieldName": "OBJECTID"},
                     feature_page, {**feature_page, "features": [second]}]
        client.fetch.side_effect = [(json.dumps(item).encode(), None) for item in responses]
        _, rows = collect(client, layer, "249630", "01")
        self.assertEqual([row["official_code"] for row in rows], ["287", "288"])
        self.assertIsNone(rows[1]["geometry"])
        for call in client.fetch.call_args_list:
            _, field, suffix, params = call.args
            validate_request(self.config, field, suffix, params)
        with self.assertRaises(InvalidData):
            forbidden = {**client.fetch.call_args.args[3], "outFields": "OBJECTID,Contact"}
            validate_request(self.config, "institution", layer["path"] + "/query", forbidden)
        client.fetch.side_effect = [(json.dumps(item).encode(), None) for item in [*responses[:-1], feature_page]]
        with self.assertRaises(InvalidData):
            collect(client, layer, "249630", "01")

    def test_browser_success_and_metadata_only(self):
        client = SimpleNamespace(config=self.config, fetch=Mock(return_value=(FORM6, None)))
        renderer = Mock(return_value=DOM)
        result = run_flow(client, self.root, self.config, "sec_form6", browser=renderer)
        self.assertEqual(result["outcome"], "PUBLIC_REFERENCE_VERIFIED")
        self.assertEqual(result["direction_count"], 4)
        renderer.assert_called_once()
        receipt = read_csv(next((self.root / "sources" / "browser_receipts").glob("*.csv")))[0]
        self.assertEqual(receipt["status"], result["outcome"])
        self.assertNotIn("East Road", str(receipt))

    def test_browser_redirect_access_rate_login_and_unavailable(self):
        fixtures = [(SourceBlocked("HTTP status 302"), "REDIRECT_REFUSED"),
                    (SourceBlocked("HTTP status 403"), "ACCESS_DENIED"),
                    (SourceBlocked("HTTP status 429"), "RATE_LIMITED"),
                    ((b'<html><title>Login</title><input type="password"></html>', None), "LOGIN_OR_CHALLENGE")]
        for outcome, status in fixtures:
            client = SimpleNamespace(config=self.config, fetch=Mock(side_effect=[outcome]))
            renderer = Mock()
            result = run_flow(client, self.root, self.config, "sec_form6", browser=renderer)
            self.assertEqual(result["outcome"], status)
            renderer.assert_not_called()
        client = SimpleNamespace(config=self.config, fetch=Mock(return_value=(FORM6, None)))
        result = run_flow(client, self.root, self.config, "sec_form6",
                          browser=Mock(side_effect=SourceBlocked("BROWSER_UNAVAILABLE")))
        self.assertEqual(result["outcome"], "BROWSER_UNAVAILABLE")

    def test_browser_expired_google_and_cross_origin_admission(self):
        client = SimpleNamespace(config=self.config, fetch=Mock())
        self.assertEqual(run_flow(client, self.root, self.config, "google_collection")["outcome"], "BLOCKED_TERMS")
        self.rewrite("field_policies.csv", "2027-12-28", "2000-12-28")
        self.assertEqual(run_flow(client, self.root, self.config, "sec_form6")["outcome"], "POLICY_DENIED")
        client.fetch.assert_not_called()
        self.rewrite("browser_flows.csv",
                     "https://download.geofabrik.de/asia/india/eastern-zone/eastern-zone-260101.osm.pbf.md5",
                     "https://other.example.test/file")
        with self.assertRaises(InvalidData):
            flows(self.config)

    def test_browser_download_refuses_bad_payloads_and_off_scope_link(self):
        archive = b'<table><tr><td><a href="eastern-zone-260101.osm.pbf.md5">Checksum</a></td></tr></table>'
        for payload, outcome in ((CHECKSUM, "PUBLIC_DOWNLOAD_VERIFIED"), (b"click here", "DOWNLOAD_INVALID"),
                                 (SourceBlocked("HTTP status 404"), "DOWNLOAD_FAILED")):
            client = SimpleNamespace(config=self.config, fetch=Mock(side_effect=[
                (archive, None), payload if isinstance(payload, Exception) else (payload, None)]))
            result = run_flow(client, self.root, self.config, "geofabrik_checksum", browser=Mock(return_value=DOM))
            self.assertEqual(result["outcome"], outcome)
        self.assertEqual(checksum_document(CHECKSUM), "66b664bcbe6e59ac6c158720f0048649")
        malicious = archive.replace(b'href="eastern-', b'href="https://outside.example/eastern-')
        client = SimpleNamespace(config=self.config, fetch=Mock(return_value=(malicious, None)))
        run_flow(client, self.root, self.config, "geofabrik_checksum", browser=Mock(return_value=DOM))
        client.fetch.assert_called_once()
        files = list((self.root / "sources" / "downloads").rglob("payload.bin"))
        self.assertEqual([file.read_bytes() for file in files], [CHECKSUM])

    def test_render_reports_no_available_binary_without_touching_profiles(self):
        with patch("browser_flows.browser_executable", return_value=None):
            with self.assertRaisesRegex(SourceBlocked, "BROWSER_UNAVAILABLE"):
                render(self.root, "https://public.example/document", FORM6)
        self.assertFalse((self.root / "source_scratch").exists())

    def test_browser_runtime_checks_download_and_cached_bytes(self):
        payload = b"fixture executable bytes"
        lock = {"version": "24.24.0", "url": "https://nodejs.org/dist/v24.24.0/win-x64/node.exe",
                "sha256": hashlib.sha256(payload).hexdigest()}
        (self.root / "browser.lock.json").write_text(json.dumps(lock), encoding="utf-8")
        with patch("browser_flows.build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(b"mismatched download")
            with self.assertRaisesRegex(InvalidData, "checksum failed"):
                browser_runtime(self.root)
            self.assertEqual(list((self.root / ".runtime").glob("node-*")), [])
            opener.return_value.open.return_value = io.BytesIO(payload)
            executable = browser_runtime(self.root)
            self.assertEqual(executable.read_bytes(), payload)
            self.assertEqual(browser_runtime(self.root), executable)
            self.assertEqual(opener.return_value.open.call_count, 2)
            executable.write_bytes(b"mismatched cache")
            with self.assertRaisesRegex(InvalidData, "Cached browser runtime checksum failed"):
                browser_runtime(self.root)
            self.assertEqual(opener.return_value.open.call_count, 2)
