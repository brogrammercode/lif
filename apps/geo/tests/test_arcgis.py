import sys
import unittest
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))

from boundary_policy import SourceBlocked
from geometry_runtime import enable_geometry
from storage import InvalidData

enable_geometry(APP, True, lambda _: None)

from arcgis import FIELD_TYPES, metadata_report, ward_identity, ward_query


class ArcgisTests(unittest.TestCase):
    def test_query_uses_numeric_scope_and_excludes_geometry(self):
        query = ward_query("249630", "01")
        self.assertEqual(query["returnGeometry"], "false")
        self.assertEqual(query["outFields"], ",".join(FIELD_TYPES))
        self.assertEqual(query["where"], "ULB_CODE = 249630 AND WARD_NO IN ('01','1')")
        self.assertNotIn("ELECTOR", query["outFields"])
        with self.assertRaises(InvalidData):
            ward_query("x", "01")

    def test_declared_polygon_schema_is_required(self):
        observed = {"name": "Ward", "geometryType": "esriGeometryPolygon", "capabilities": "Map,Query,Data",
                    "fields": [{"name": name, "type": kind} for name, kind in FIELD_TYPES.items()],
                    "extent": {"spatialReference": {"wkid": 4326}}}
        self.assertEqual(metadata_report(observed)["wkid"], 4326)
        with self.assertRaises(InvalidData):
            metadata_report({**observed, "geometryType": "esriGeometryPoint"})
        with self.assertRaises(InvalidData):
            metadata_report({**observed, "fields": observed["fields"][1:]})

    def test_requires_one_matching_ward_and_rejects_geometry(self):
        attributes = {"OBJECTID": 1, "ULB": "Synthetic Nagar Nigam", "ULB_CODE": 10,
                      "WARD_NO": "01", "WARD_NAME": "Ward 01", "WARD_CODE": 101,
                      "DIST_NAME": "SYNTHETIC"}
        feature = {"attributes": attributes}
        self.assertEqual(ward_identity({"features": [feature]}, "10", "01"), attributes)
        with self.assertRaises(SourceBlocked):
            ward_identity({"features": [feature, feature]}, "10", "01")
        with self.assertRaises(InvalidData):
            ward_identity({"features": [feature]}, "11", "01")
        with self.assertRaises(InvalidData):
            ward_identity({"features": [{**feature, "geometry": {}}]}, "10", "01")


if __name__ == "__main__":
    unittest.main(verbosity=2)
