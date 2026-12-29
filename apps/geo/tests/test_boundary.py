import sys
import shutil
import tempfile
import unittest
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))

from geometry_runtime import enable_geometry
from boundary_policy import INPUT_FIELDS, POLICY_FIELDS, SourceBlocked, eligible_input
from storage import InvalidData, digest, write_csv, write_json

enable_geometry(APP, True, lambda _: None)

from boundary import commit_boundary, inspect_boundary
from grid import make_grid, near_boundary


class BoundaryTests(unittest.TestCase):
    fixture = APP / "tests" / "fixtures" / "boundary.geojson"

    def inspect_object(self, document):
        with tempfile.TemporaryDirectory(prefix="onegeo geometry ") as directory:
            path = Path(directory) / "boundary.json"
            write_json(path, document)
            return inspect_boundary(path)

    def test_interior_hole_and_edge(self):
        for point, expected in (
            ([10.5, 11], "INSIDE"), ([12, 12], "OUTSIDE"),
            ([11, 11.5], "ON_BOUNDARY"), ([14, 14], "ON_BOUNDARY"),
        ):
            with self.subTest(point=point):
                result = inspect_boundary(self.fixture, point)
                self.assertEqual(result["point_status"], expected)
                self.assertEqual(result["authority_status"], "UNVERIFIED_LOCAL_INPUT")

    def test_esri_ring_reordering_matches_geojson_fingerprint(self):
        esri = self.inspect_object({"spatialReference": {"wkid": 4326}, "rings": [
            [[11, 11], [13, 11], [13, 13], [11, 13], [11, 11]],
            [[14, 14], [14, 10], [10, 10], [10, 14], [14, 14]],
        ]})
        self.assertEqual(esri["geometry_sha256"], inspect_boundary(self.fixture)["geometry_sha256"])

    def test_esri_disjoint_rings_make_multipart(self):
        esri = self.inspect_object({"spatialReference": {"wkid": 4326}, "rings": [
            [[1, 1], [2, 1], [2, 2], [1, 2], [1, 1]],
            [[3, 3], [4, 3], [4, 4], [3, 4], [3, 3]],
        ]})
        self.assertEqual(esri["geometry_type"], "MultiPolygon")

    def test_invalid_or_incomplete_geometries_are_rejected(self):
        bad_documents = [
            {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]]},
            {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1]]]},
            {"type": "FeatureCollection", "features": []},
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [1, 2]}},
            {"spatialReference": {"wkid": 3857}, "rings": []},
            {"exceededTransferLimit": True, "features": []},
            {"type": "Polygon", "coordinates": [[[181, 0], [181, 1], [179, 1], [181, 0]]]},
        ]
        for document in bad_documents:
            with self.subTest(document=document), self.assertRaises(InvalidData):
                self.inspect_object(document)

    def test_default_policy_blocks_import_before_local_file_is_read(self):
        with self.assertRaisesRegex(SourceBlocked, "allowance"):
            eligible_input(APP / "config", "bihar_sec", "249630", "01", "example")

    def test_grid_covers_projected_shape_without_hole_centres(self):
        plan = make_grid(self.fixture, 100_000, 100)
        self.assertEqual(plan, make_grid(self.fixture, 100_000, 100))
        self.assertTrue(plan["projection"].startswith("LOCAL:"))
        self.assertAlmostEqual(sum(cell["area_m2"] for cell in plan["cells"]),
                               plan["projected_area_m2"], delta=0.01)
        for cell in plan["cells"]:
            point = [cell["longitude"], cell["latitude"]]
            self.assertIn(inspect_boundary(self.fixture, point)["point_status"], {"INSIDE", "ON_BOUNDARY"})
        with self.assertRaisesRegex(InvalidData, "cell limit"):
            make_grid(self.fixture, 250, 100)

    def test_metric_proximity_distinguishes_boundary_sides(self):
        inside = near_boundary(self.fixture, [10.0001, 12], 25)
        outside = near_boundary(self.fixture, [9.9999, 12], 25)
        self.assertEqual(inside["point_status"], "INSIDE_NEAR_BOUNDARY")
        self.assertEqual(outside["point_status"], "OUTSIDE_NEAR_BOUNDARY")
        self.assertAlmostEqual(inside["boundary_distance_m"], 10.9, delta=0.2)
        self.assertAlmostEqual(outside["boundary_distance_m"], 10.9, delta=0.2)
        self.assertEqual(near_boundary(self.fixture, [10, 12], 25)["boundary_distance_m"], 0)

    def test_registered_fixture_import_is_idempotent_and_checks_input_bytes(self):
        with tempfile.TemporaryDirectory(prefix="onegeo registered boundary ") as directory:
            root = Path(directory)
            config = root / "config"
            config.mkdir()
            for filename in ("wards.csv", "sources.csv"):
                shutil.copyfile(APP / "config" / filename, config / filename)
            key = {"source_id": "bihar_sec", "ulb_code": "249630", "ward_no": "01"}
            row = {**key, "disposition": "ALLOW_LOCAL_BOUNDARY", "expires_on": "2099-12-31",
                   "evidence_url": "https://example.invalid/fixture", "attribution": "Synthetic fixture"}
            write_csv(config / "boundary_policies.csv", POLICY_FIELDS, [row])
            write_csv(config / "boundary_inputs.csv", INPUT_FIELDS, [{
                **key, "source_revision": "synthetic-v1", "effective_on": "2000-01-01",
                "file_sha256": digest(self.fixture),
            }])
            policy, source = eligible_input(config, "bihar_sec", "249630", "01", "synthetic-v1")
            record = commit_boundary(root, self.fixture, policy, source)
            self.assertEqual(record, commit_boundary(root, self.fixture, policy, source))
            wrong = root / "incorrect.geojson"
            write_json(wrong, {"type": "Polygon", "coordinates": []})
            with self.assertRaisesRegex(InvalidData, "registered source checksum"):
                commit_boundary(root, wrong, policy, source)
            (config / "boundary_policies.csv").unlink()
            write_csv(config / "boundary_policies.csv", POLICY_FIELDS, [{**row, "expires_on": "2000-01-01"}])
            with self.assertRaisesRegex(SourceBlocked, "expired"):
                eligible_input(config, "bihar_sec", "249630", "01", "synthetic-v1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
