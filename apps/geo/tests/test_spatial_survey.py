import shutil
import sys
import tempfile
import unittest
from argparse import Namespace
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from xml.etree.ElementTree import Element, SubElement, tostring

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry

enable_geometry(APP, True, print)

from boundary_policy import SourceBlocked
from identity_input import FIELDS
from identity_state import build
from shapely import LineString, MultiPolygon, box
from spatial_rules import Scope, Ward, coordinate, readiness, snap_access
from spatial_state import access_candidate, evaluate, verify as verify_spatial
from storage import InvalidData, digest, write_csv, write_json
from survey_input import GPX, INPUT, SURVEY, checked_row, read_input
from survey_queue import select_anchor
from survey_state import POLICY, ROSTER, dispatch, sample, verify
from test_identity_taxonomy import source


BOUND = box(86.915, 25.235, 86.945, 25.265)
HERE = (86.93, 25.25)


class SpatialTests(unittest.TestCase):
    def test_conversion_and_range(self):
        self.assertEqual(coordinate("86.93", "25.25", "EPSG:4326", "LON_LAT"), HERE)
        lon, lat = coordinate(1113194.9079, 1118889.9749, "EPSG:3857", "EAST_NORTH")
        self.assertAlmostEqual(lon, 10, places=7)
        self.assertAlmostEqual(lat, 10, places=7)
        for args in [(86, 25, "EPSG:4326", "LAT_LON"), ("NaN", 25, "EPSG:4326", "LON_LAT"),
                     (86, 92, "EPSG:4326", "LON_LAT"), (0, 0, "EPSG:4326", "LON_LAT"),
                     (100, 200, "EPSG:32645", "EAST_NORTH")]:
            with self.subTest(args=args), self.assertRaises(InvalidData):
                coordinate(*args)

    def test_edges_holes_multipart_near_border_and_source_mismatch(self):
        main = BOUND.difference(box(86.92, 25.24, 86.924, 25.244))
        multipart = MultiPolygon([main, box(86.95, 25.26, 86.952, 25.262)])
        scope = Scope("01", Ward("01", "a", multipart), authority="OFFICIAL")
        self.assertEqual(scope.point(86.922, 25.242)["status"], "OUTSIDE")
        self.assertEqual(scope.point(86.92, 25.242)["status"], "ON_BOUNDARY")
        self.assertEqual(scope.point(86.951, 25.261)["status"], "INSIDE")
        near = scope.point(86.9151, 25.251)
        self.assertEqual(near["distance_band"], "NEAR_BORDER")
        self.assertAlmostEqual(near["distance_m"], 10.1, delta=0.4)
        self.assertEqual(scope.point(*HERE, "02")["status"], "WARD_CONFLICT")
        self.assertEqual(scope.point(*HERE[::-1])["status"], "AXIS_ORDER_SUSPECT")
        self.assertEqual(Scope("01").point(*HERE)["status"], "BOUNDARY_UNAVAILABLE")
        for band in (9, 26):
            with self.assertRaises(InvalidData):
                Scope("01", band_m=band)
        self.assertEqual(Scope("01", scope.boundary, band_m=10).point(86.9151, 25.251)["distance_band"], "")
        self.assertEqual(Scope("01", scope.boundary, band_m=25).point(86.9151, 25.251)["distance_band"], "NEAR_BORDER")

    def test_unique_neighbour_overlap_and_clipped_line(self):
        east = Ward("02", "b", box(86.945, 25.235, 86.97, 25.265))
        scope = Scope("01", Ward("01", "a", BOUND), [east], authority="OFFICIAL")
        neighbour = scope.point(86.95, 25.25)
        self.assertEqual((neighbour["status"], neighbour["neighbour"], neighbour["neighbour_revision"]), ("OUTSIDE", "02", "b"))
        conflict = Scope("01", scope.boundary, [east, Ward("03", "c", box(86.93, 25.24, 86.965, 25.26))])
        self.assertEqual(conflict.point(86.95, 25.25)["status"], "BOUNDARY_CONFLICT")
        self.assertEqual(conflict.point(86.94, 25.25)["status"], "BOUNDARY_CONFLICT")
        self.assertEqual(scope.point(86.945, 25.25)["status"], "ON_BOUNDARY")
        line = LineString([HERE, (86.96, 25.25)])
        status, clips = scope.feature(line)
        self.assertEqual(status, "BOUNDARY_SPANNING")
        self.assertEqual([(row["ward"], row["unit"]) for row in clips], [("01", "M"), ("02", "M")])
        self.assertEqual(list(line.coords), [HERE, (86.96, 25.25)])
        self.assertEqual(scope.feature(box(86.94, 25.24, 86.95, 25.26))[1][0]["unit"], "M2")

    def test_public_road_access_is_a_separate_candidate(self):
        scope = Scope("01", Ward("01", "a", BOUND))
        road = {"id": "road", "geometry": LineString([(86.92, 25.25005), (86.94, 25.25005)]),
                "access": "PUBLIC", "motor_vehicle": "YES", "barrier": "CLEAR", "level": "0", "evidence": "fixture"}
        result = snap_access(scope, *HERE, "0", [road])
        self.assertEqual(result["status"], "ROAD_SNAP_CANDIDATE")
        self.assertAlmostEqual(result["snap_distance_m"], 5.5, delta=0.2)
        self.assertNotEqual(result["snap_latitude"], HERE[1])
        for changed in (dict(access="PRIVATE"), dict(barrier="PRESENT"), dict(level="1"), dict(motor_vehicle="NO")):
            self.assertEqual(snap_access(scope, *HERE, "0", [dict(road, **changed)])["status"], "NO_ELIGIBLE_ROAD")
        self.assertEqual(snap_access(scope, *HERE, "0", [road, dict(road, id="other")])["status"], "ACCESS_ROUTE_AMBIGUOUS")
        official = Scope("01", scope.boundary, authority="OFFICIAL")
        item = dict(role="PUBLIC_PICKUP", longitude=HERE[0], latitude=HERE[1], crs="EPSG:4326", axes="LON_LAT",
                    mode="DRIVING", restriction="PUBLIC_VEHICLE_VERIFIED", reviewer="reviewer", accuracy_m="5",
                    pickup_policy=True, level="0", observation_id="pickup-test", evidence_id="fixture")
        verified = access_candidate(official, "entity", item, [road])
        self.assertEqual(verified["state"], "PICKUP_EVIDENCE_VERIFIED")
        self.assertEqual(verified["observed_latitude"], str(HERE[1]))
        self.assertNotEqual(verified["snap_latitude"], str(HERE[1]))
        unresolved = access_candidate(official, "entity", dict(item, reviewer=""), [road])
        self.assertEqual(unresolved["state"], "ROAD_SNAP_CANDIDATE")

    def test_independent_negative_readiness_gates(self):
        ready = dict(authority="OFFICIAL", location={"status": "INSIDE", "distance_band": ""},
                     row={"status": "IDENTITY_RESOLVED", "category": "EDUCATION", "lifecycle": "OPEN"},
                     point_eligible=True, policy=True, access_ok=True)
        self.assertTrue(readiness(**ready)["pickup_ready"])
        cases = [(dict(authority="FIXTURE"), "BOUNDARY_AUTHORITY"), (dict(policy=False), "POLICY"),
                 (dict(point_eligible=False), "COORDINATE_EVIDENCE"),
                 (dict(location={"status": "INSIDE", "distance_band": "NEAR_BORDER"}), "TARGET_INTERIOR")]
        for field, value, gate in [("status", "REVIEW", "IDENTITY"), ("category", "UNKNOWN", "TAXONOMY"),
                                   ("lifecycle", "CLOSED", "LIFECYCLE")]:
            cases.append(({"row": dict(ready["row"], **{field: value})}, gate))
        for updates, gate in cases:
            checked = readiness(**(ready | updates))
            self.assertFalse(checked["catalogue_import_ready"])
            self.assertFalse(checked["pickup_ready"])
            self.assertIn(gate, checked["reasons"])
        checked = readiness(**(ready | {"access_ok": False}))
        self.assertTrue(checked["catalogue_import_ready"])
        self.assertFalse(checked["pickup_ready"])


class SurveyTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="onegeo-spatial-survey-")
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.config = self.root / "config"
        shutil.copytree(APP / "config", self.config)
        rows = [dict(zip(ROSTER, ("249630", "01", actor, account, role, "2099-12-31"), strict=True))
                for actor, account, role in (("owner", "local1", "OWNER"), ("field", "local2", "SURVEYOR"),
                                             ("independent", "local3", "SURVEYOR"), ("reviewer", "local4", "REVIEWER"))]
        (self.config / "survey_roles.csv").unlink()
        write_csv(self.config / "survey_roles.csv", ROSTER, rows)
        (self.config / "survey_policy.csv").unlink()
        write_csv(self.config / "survey_policy.csv", POLICY, [
            dict(zip(POLICY, ("249630", "01", "YES", "YES", "YES", "YES", "fixture-agreement", "2099-12-31"), strict=True))])
        boundary = self.root / "ward.geojson"
        write_json(boundary, BOUND.__geo_interface__)
        csv = self.root / "input.csv"
        write_csv(csv, FIELDS, [
            source("hospital", longitude="", latitude="", lifecycle="OPEN"),
            source("other", name="Other School", raw_types="school", address="23 Birch Road", lifecycle="OPEN")])
        identity = build(self.root, self.config, "249630", "01", source=csv, synthetic=True, boundary=boundary)
        self.spatial = Path(evaluate(self.root, self.config, Path(identity["bundle"]), {
            "fixture": True, "boundary": str(boundary), "neighbours": {}, "band_m": 15,
            "graph": "", "references": "", "candidates": "", "road_id": ""})["bundle"])
        self.head = self.call("plan", spatial_bundle=self.spatial)["revision"]
        self.cases = self.call("list")["cases"]
        self.case = next(row for row in self.cases if row["name"] == "Saffron Clinic")

    def call(self, action, principal=None, **kwargs):
        args = dict(action=action, ulb="249630", ward="01", fixture=True, expected=getattr(self, "head", None),
                    case=[], actor=None, assignee=None, reason=None, priority=None, decision=None, evidence_id=None,
                    observation_id=None, dry_run=False, revision=None)
        with patch("survey_state.local_principal", return_value=principal):
            return dispatch(self.root, self.config, Namespace(**(args | kwargs)))

    def change(self, action, principal, **kwargs):
        response = self.call(action, principal, **kwargs)
        self.head = response["revision"]
        return response

    def observation(self, **kwargs):
        return dict(dict.fromkeys(INPUT, ""), observation_id="observation1", case_id=self.case["case_id"],
                    entity_id=self.case["entity_id"], operator="field", observed_at=datetime.now(timezone.utc).isoformat(),
                    observed_name=self.case["name"], observed_type="HEALTHCARE", longitude="86.93", latitude="25.25",
                    crs="EPSG:4326", axes="LON_LAT", role="ESTABLISHMENT", accuracy_m="5", observed_status="OPEN",
                    visibility="PUBLIC", evidence_id="fixture-public-proof") | kwargs

    def assign(self):
        self.change("assign", "local1", actor="owner", assignee="field", case=[self.case["case_id"]], reason="Fixture assignment")

    def test_plan_anchor_priority_export_and_policy(self):
        self.assertEqual(len(self.cases), 2)
        self.assertEqual(self.cases[0]["name"], self.case["name"])
        self.assertEqual(self.case["actual_latitude"], "")
        self.assertEqual(self.case["anchor_kind"], "NONE")
        self.assertEqual(select_anchor({"ADDRESS_LANDMARK": [{"anchor_name": "School"}],
                                        "CANDIDATE_ONLY": [{"anchor_name": "Other"}]})["anchor_name"], "School")
        self.assertEqual(select_anchor({"POLLING_CATCHMENT_SCHOOL": [{"anchor_name": "School"}],
                                        "LOCALITY_REFERENCE": [{"anchor_name": "Other"}]})["anchor_name"], "School")
        self.assertEqual(select_anchor({"ADDRESS_LANDMARK": [{"anchor_name": "School"}, {"anchor_name": "Clinic"}],
                                        "LOCALITY_REFERENCE": [{"anchor_name": "Locality"}]})["anchor_name"], "Locality")
        with self.assertRaises(SourceBlocked):
            self.call("assign", "wrong", actor="owner", assignee="field", case=[self.case["case_id"]], reason="No")
        self.change("priority", "local1", actor="owner", case=[self.case["case_id"]], priority=200, reason="Transit linkage")
        self.assign()
        report = self.call("export", "local1", actor="owner", assignee="field")
        manifest, tables = verify(Path(report["bundle"]))
        self.assertEqual(manifest["kind"], "survey-export")
        self.assertEqual([item["case_id"] for item in tables["operating_sheet.csv"]], [self.case["case_id"]])
        self.assertEqual(tables["observation_template.csv"], [])
        self.assertEqual(self.call("sample")["outcome"], "UNMEASURED")

    def test_three_formats_and_public_input_validation(self):
        row = self.observation()
        csv = self.root / "obs.csv"
        write_csv(csv, INPUT, [row])
        json_path = self.root / "obs.geojson"
        write_json(json_path, {"type": "FeatureCollection", "features": [{"type": "Feature",
            "geometry": {"type": "Point", "coordinates": list(HERE)},
            "properties": {k: v for k, v in row.items() if k not in {"longitude", "latitude", "crs", "axes"}}}]})
        gpx = Element(GPX + "gpx", version="1.1")
        wpt = SubElement(gpx, GPX + "wpt", lat=row["latitude"], lon=row["longitude"])
        SubElement(wpt, GPX + "time").text = row["observed_at"]
        SubElement(wpt, GPX + "name").text = row["observed_name"]
        ex = SubElement(wpt, GPX + "extensions")
        for key in set(row) - {"longitude", "latitude", "crs", "axes", "observed_at", "observed_name"}:
            SubElement(ex, SURVEY + key).text = row[key]
        gpx_path = self.root / "obs.gpx"
        gpx_path.write_bytes(tostring(gpx))
        for file, kind in ((csv, "csv"), (json_path, "geojson"), (gpx_path, "gpx")):
            self.assertEqual(read_input(file, kind, digest(file)), [row])
            self.assertEqual(checked_row(row), HERE)
        for invalid in ({"accuracy_m": "NaN"}, {"visibility": "PRIVATE"}, {"observed_name": "a@example.org"},
                        {"observed_at": "2099-01-01T00:00:00Z"}, {"axes": "LAT_LON"}):
            with self.subTest(invalid=invalid), self.assertRaises((ValueError, InvalidData)):
                checked_row(row | invalid)

    def test_intake_review_targeted_apply_and_audited_rollback(self):
        self.assign()
        assigned = self.head
        csv = self.root / "survey.csv"
        valid = self.observation()
        write_csv(csv, INPUT, [valid, valid, self.observation(observation_id="unknown", case_id="unknown"),
                  self.observation(observation_id="swapped", longitude="25.25", latitude="86.93"),
                  self.observation(observation_id="out", longitude="86.96"), self.observation(observation_id="other-name",
                  observed_name="Different Clinic"), self.observation(observation_id="private", visibility="PRIVATE")])
        args = dict(actor="field", file=csv, format="csv", sha256=digest(csv))
        dry = self.call("import", "local2", dry_run=True, **args)
        self.assertEqual(dry["revision"], assigned)
        self.assertEqual([row["status"] for row in dry["intake"]],
                         ["SUBMITTED", "DUPLICATE", "REJECTED", "REJECTED", "HELD", "HELD", "REJECTED"])
        self.change("import", "local2", **args)
        with self.assertRaises(InvalidData):
            self.call("apply", "local1", actor="owner", expected=assigned)
        kwargs = dict(actor="reviewer", case=[self.case["case_id"]], reason="Reviewed signage and GPS")
        with self.assertRaises(InvalidData):
            self.call("decide", "local4", decision="accept", evidence_id="out", observation_id="out", **kwargs)
        self.change("decide", "local4", decision="reject", evidence_id="out", observation_id="out", **kwargs)
        self.change("decide", "local4", decision="defer", evidence_id="other-name", observation_id="other-name", **kwargs)
        self.change("decide", "local4", decision="accept", evidence_id="observation1", observation_id="observation1", **kwargs)
        accepted = self.head
        result = self.change("apply", "local1", actor="owner")
        self.assertEqual(result["states"]["APPLIED"], 1)
        self.assertEqual(result["spatial"]["import_ready"], 0)
        _, spatial = verify_spatial(Path(result["spatial"]["bundle"]), self.config, self.root)
        located = next(row for row in spatial["ward_assignments.csv"] if row["name"] == self.case["name"])
        self.assertEqual((located["latitude"], located["coordinate_role"]), ("25.25", "FIELD_ESTABLISHMENT_POINT"))
        _, saved = verify(Path(result["bundle"]))
        self.assertEqual({row["entity_id"] for row in saved["diff.csv"]}, {self.case["entity_id"]})
        self.assertEqual(verify_spatial(self.spatial, self.config, self.root)[1]["ward_assignments.csv"]
                         [[row["name"] for row in spatial["ward_assignments.csv"]].index("Saffron Clinic")]["latitude"], "")
        rolled = self.change("rollback", "local1", actor="owner", revision=accepted, reason="Fixture reversal")
        archived, tables = verify(Path(rolled["bundle"]))
        self.assertEqual(archived["contract"]["current_spatial"], str(self.spatial))
        self.assertEqual(tables["events.csv"][-1]["action"], "ROLLBACK")
        self.assertEqual(self.call("sample")["outcome"], "UNMEASURED")

    def test_structural_decisions_and_reopen(self):
        options = dict(actor="reviewer", evidence_id=self.case["source_evidence"], reason="Organize fixture survey")
        self.change("decide", "local4", decision="split", case=[self.case["case_id"]], **options)
        split = self.call("list")["cases"]
        children = [row["case_id"] for row in split if row["related_case"] == self.case["case_id"]]
        self.assertGreaterEqual(len(children), 2)
        self.change("decide", "local4", decision="merge", case=children, **options)
        self.change("decide", "local4", decision="retire", case=children[:1], **options)
        self.change("reopen", "local4", case=children[:1], **options)
        self.assertEqual(self.call("inspect", case=children[:1])["case"]["state"], "PENDING")

    def test_independent_comparison_requires_separate_operator_and_review(self):
        first = dict(self.observation(), result="APPLIED", reviewer="reviewer")
        second = dict(first, observation_id="sample1", sample_of="observation1", operator="independent", longitude="86.9301")
        tables = {"observations.csv": [first, second]}
        allowed = {"independent_sample_authorized": True}
        self.assertEqual(sample(tables, allowed, True)["outcome"], "UNMEASURED")
        self.assertEqual(sample(tables, {}, False)["outcome"], "UNMEASURED")
        self.assertAlmostEqual(sample(tables, allowed, False)["median_horizontal_separation_m"], 10.1, delta=0.3)
        second["reviewer"] = "field"
        self.assertEqual(sample(tables, allowed, False)["outcome"], "UNMEASURED")
