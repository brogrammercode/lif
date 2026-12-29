import io
import math
import random
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry, wheel_members

enable_geometry(APP, True, print)

from boundary_policy import SourceBlocked
from fixture import MASTER_FIELDS
from pilot_benchmark import history, percentile, ratio, select_sample
from shapely import Point, Polygon, box
from source_policy import authorize, capabilities
from spatial_rules import Scope, Ward, coordinate
from storage import InvalidData, digest, write_csv
from terminal import safe_display


class AcceptanceTests(unittest.TestCase):
    def test_dependency_archive_admission_and_console_redaction(self):
        for name, expected in (("module/data.txt", True), ("../outside.txt", False),
                               ("module/NUL.txt", False), ("module/data.txt.", False)):
            with self.subTest(name=name), ZipFile(io.BytesIO(), "w") as archive:
                archive.writestr(name, b"fixture")
                if expected:
                    self.assertEqual(len(wheel_members(archive)), 1)
                else:
                    with self.assertRaises(InvalidData):
                        wheel_members(archive)
        fake = "example-only-sentinel"
        self.assertNotIn(fake, safe_display(f"Authorization: Bearer {fake}\nresult"))
        self.assertNotIn(fake, safe_display(f"Cookie: one={fake}; two={fake}"))
        self.assertNotIn(fake, safe_display(f"https://example.org/data?token={fake}"))

    def test_public_policy_distinguishes_reference_retain_and_derived_use(self):
        config = APP / "config"
        self.assertIn("google_maps", capabilities(config))
        self.assertEqual(authorize("bihar_ward_layer", "point_count", "process", purpose="reference", config=config)["process"],
                         "REFERENCE_ONLY")
        for source, field, operation in (("bihar_ward_layer", "point_count", "retain"),
                                          ("bihar_ward_layer", "geometry", "derive"),
                                          ("google_maps", "reference", "acquire"),
                                          ("unknown_source", "metadata", "process")):
            with self.subTest(source=source, operation=operation), self.assertRaises(SourceBlocked):
                authorize(source, field, operation, purpose="reference", config=config)

    def test_irregular_boundary_properties_with_fixed_seed(self):
        center = (86.93, 25.25)
        boundary = irregular(center, 720)
        scope = Scope("01", Ward("01", "synthetic-outline", boundary))
        rng = random.Random(71516)
        for _ in range(500):
            x, y = (center[0] + rng.uniform(-0.017, 0.017), center[1] + rng.uniform(-0.017, 0.017))
            independent = boundary.contains(Point(x, y))
            decision = scope.point(x, y)
            self.assertEqual(decision["topology"] == "INSIDE", independent)
            self.assertGreaterEqual(decision["distance_m"], 0)
        self.assertEqual(scope.point(*center)["topology"], "OUTSIDE")
        self.assertEqual(scope.point(86.929, 25.25)["topology"], "ON_BOUNDARY")
        with self.assertRaises(InvalidData):
            coordinate(1, 2, "EPSG:0", "EAST_NORTH")

    def test_historical_recovery_excludes_unapproved_and_ref_cases(self):
        with tempfile.TemporaryDirectory(prefix="g-pilot-") as temp:
            path = Path(temp) / "history.csv"
            status = ("MAP_PIN_INSIDE_OFFICIAL_POLYGON", "INSIDE_OFFICIAL_POLYGON",
                      "FEATURE_REFERENCE_INSIDE_POLYGON", "GOVERNMENT_MAP_PIN_CONFLICT",
                      "MAP_PIN_OUTSIDE_OFFICIAL_POLYGON", "WARD_REFERENCE_NO_POINT")
            rows = [dict(dict.fromkeys(MASTER_FIELDS, ""), poi_id=f"historical-{i}", ulb_code="249630",
                         target_ward_no="01", ward_status=value) for i, value in enumerate(status)]
            write_csv(path, MASTER_FIELDS, rows)
            counts, eligible = history(APP / "config", {"ulb": "249630", "ward": "01", "scope": "REFERENCE_ONLY"},
                                       path, digest(path), None, None)
            self.assertEqual((counts["rows"], counts["eligible"], len(counts["exclusions"])), (6, 0, 6))
            self.assertEqual(eligible, {})
            self.assertIsNone(ratio(0, 0)["estimate"])
            self.assertEqual(ratio(8, 10)["estimate"], 0.8)
            self.assertLess(ratio(8, 10)["wilson_95"][0], 0.8)
        self.assertEqual(percentile([2.0, 4.0, 6.0, 8.0, 10.0], 0.95), 9.6)

    def test_sampling_freezes_holdout_and_labels_missing_actual(self):
        candidates = [dict(poi_id=f"fixture-{i}", name="Same Branch" if i < 2 else f"Fixture {i}", category="EDUCATION",
                           target_ward_no="01", latitude="", longitude="", survey_anchor_latitude="25.25",
                           survey_anchor_longitude="86.93") for i in range(18)]
        evidence = [dict(quantity_basis="REFERENCE_ONLY") for _ in candidates]
        sample = select_sample(candidates, evidence, "seed-716", 12)
        self.assertEqual(sample, select_sample(list(reversed(candidates)), evidence, "seed-716", 12))
        self.assertEqual({row["coordinate_evidence"] for row in sample}, {"ANCHOR_ONLY"})
        self.assertIn("SAME_NAME_REVIEW", {row["challenge"] for row in sample})
        self.assertEqual({row["partition"] for row in sample}, {"CALIBRATION", "HOLDOUT"})
        self.assertTrue(all(row["state"] == "UNASSIGNED_CANDIDATE_AUDIT" for row in sample))


def irregular(center, vertices):
    points = []
    for step in range(vertices):
        angle = 2 * math.pi * step / vertices
        radius = 0.014 + 0.002 * math.cos(19 * angle)
        points.append((center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)))
    return Polygon(points, [box(center[0]-0.001, center[1]-0.001, center[0]+0.001, center[1]+0.001).exterior.coords])
