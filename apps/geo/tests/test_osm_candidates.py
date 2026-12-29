import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))

from boundary_policy import SourceBlocked
from geometry_runtime import enable_geometry
from places_preview import envelope_preview
from storage import InvalidData

enable_geometry(APP, True, lambda _: None)

from osm_candidates import ENDPOINT, commit_candidates, normalize, query_for


class OsmCandidateTests(unittest.TestCase):
    bbox = [87, 25, 87.01, 25.01]

    def test_allowlisted_fields_and_unverified_ward_classification(self):
        document = {"osm3s": {"timestamp_osm_base": "2026-12-26T00:00:00Z"}, "elements": [
            {"type": "node", "id": 1, "lon": 87.005, "lat": 25.005,
             "tags": {"amenity": "school", "name": "Synthetic school", "contact:phone": "IGNORE"}},
            {"type": "way", "id": 2, "center": {"lon": 87.002, "lat": 25.002},
             "tags": {"shop": "bakery", "name": "Synthetic bakery"}},
            {"type": "node", "id": 3, "lon": 87.005, "lat": 25.005,
             "tags": {"amenity": "clinic", "access": "private"}},
        ]}
        rows, counts, stamp = normalize(document, self.bbox)
        self.assertEqual(counts, {"received": 3, "candidates": 2, "excluded_nonpublic": 1})
        self.assertNotIn("IGNORE", str(rows))
        self.assertEqual(rows[1]["coordinate_role"], "REPRESENTATIVE_BBOX_CENTER")
        self.assertTrue(all(row["import_ready"] == "NO" for row in rows))
        with tempfile.TemporaryDirectory() as directory:
            scope = {"scope": "REFERENCE_ENVELOPE_ONLY", "attributes": {"WARD_NO": "01"}, "bbox": self.bbox}
            result = commit_candidates(Path(directory), "249630", "01", scope, rows, counts, stamp,
                                       ENDPOINT, "SYNTHETIC_TEST")
            preview = envelope_preview(Path(directory), Path(result["bundle"]), APP / "docs" / "PLACES_CONTRACT.md")
            self.assertEqual((preview["eligible"], preview["rejected"]), (0, 2))
            self.assertFalse((Path(preview["bundle"]) / "app_import_candidate.csv").exists())

    def test_broad_queries_and_incomplete_results_are_rejected(self):
        self.assertIn("out center 501", query_for(self.bbox))
        with self.assertRaises(InvalidData):
            query_for([86, 24, 87, 25])
        with self.assertRaises(SourceBlocked):
            normalize({"remark": "runtime error", "elements": []}, self.bbox)


if __name__ == "__main__":
    unittest.main(verbosity=2)
