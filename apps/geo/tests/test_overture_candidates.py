import sys
import tempfile
import unittest
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))

from overture_candidates import commit_overture, normalize, verify_overture
from places_preview import envelope_preview
from reference_checks import FIELDS, verify_references
from storage import InvalidData, digest, manifest_file, read_csv, write_csv, write_json


class OvertureTests(unittest.TestCase):
    scope = {"scope": "REFERENCE_ENVELOPE_ONLY", "bbox": [87, 25, 87.01, 25.01],
             "attributes": {"ULB_CODE": 249630, "WARD_NO": "01", "OBJECTID": 1561}}
    identity = "00000000-1111-2222-3333-444444444444"

    def document(self, dataset="Foursquare"):
        return {"type": "FeatureCollection", "features": [{
            "id": self.identity, "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [87.005, 25.005]},
            "properties": {"names": {"primary": "Synthetic School"}, "taxonomy": {"primary": "school"},
                           "sources": [{"dataset": dataset, "property": ""}], "confidence": 0.7,
                           "emails": ["omit@example.invalid"], "phones": ["omit"]},
        }]}

    def test_licence_is_explicit_and_contact_fields_are_dropped(self):
        rows, counts = normalize(self.document(), self.scope)
        self.assertEqual(counts, {"received": 1, "candidates": 1})
        self.assertEqual(rows[0]["source_licence"], "Apache-2.0")
        self.assertNotIn("omit", str(rows))
        self.assertEqual(rows[0]["import_ready"], "NO")
        excluded, counts = normalize(self.document("Unknown source"), self.scope)
        self.assertEqual(excluded, [])
        self.assertEqual(counts["excluded_unknown_licence"], 1)

    def test_point_intersection_never_creates_import_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "source.geojson"
            write_json(raw, self.document())
            result = commit_overture(root, raw, digest(raw), self.scope, "249630", "01")
            source = Path(result["bundle"])
            evidence, rows = verify_overture(source)
            references = root / "references"
            references.mkdir()
            csv_path = references / "point_references.csv"
            write_csv(csv_path, FIELDS, [{"gers_id": self.identity, "status": "INTERSECTS", "count": 1}])
            write_json(references / "manifest.json", {
                "schema": 1, "kind": "overture-point-references", "scope": "POINT_REFERENCE_ONLY",
                "geometry_acquired": False, "import_ready": 0,
                "ward": {"attributes": self.scope["attributes"]}, "summary": {"INTERSECTS": 1},
                "candidate_manifest_sha256": digest(source / "manifest.json"),
                "files": {"point_references.csv": manifest_file(csv_path, csv_file=True)},
            })
            self.assertEqual(verify_references(references, source, evidence, rows),
                             {self.identity: "INTERSECTS"})
            preview = envelope_preview(root, source, APP / "docs" / "PLACES_CONTRACT.md", references)
            self.assertEqual((preview["eligible"], preview["rejected"]), (0, 1))
            report = Path(preview["bundle"]) / "import_preview.csv"
            self.assertEqual(read_csv(report)[0]["reason"], "POLYGON_REVISION_OR_REUSE_UNVERIFIED")
            self.assertEqual(preview["reference_review_rows"], 1)
            self.assertEqual(read_csv(report.parent / "reference_review.csv")[0]["import_ready"], "NO")
            self.assertFalse((report.parent / "app_import_candidate.csv").exists())
            with csv_path.open("ab") as stream:
                stream.write(b"x")
            with self.assertRaises(InvalidData):
                verify_references(references, source, evidence, rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
