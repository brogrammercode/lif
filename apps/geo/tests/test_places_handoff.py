import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry

enable_geometry(APP, True, print)

from places_handoff import APP_CSV, INVENTORY, MAPPING, REPORT, SIMULATION, run_handoff, verify_handoff
from storage import InvalidData, digest, read_csv, read_json, write_csv, write_json


def entity(number):
    return str(UUID(int=number))


def place(name="Hospital", longitude="87.99", external_id="", aliases=""):
    return dict(name=name, category="hospital", address="1 Example Road", locality="", latitude="25.24",
                longitude=longitude, aliases=aliases, external_id=external_id, code="", place_id="")


def examples(root):
    def stored(app_id, app_code, **values):
        return {**place(**values), "place_id": app_id, "code": app_code, "version": "7", "source_name": "Synthetic"}

    inventory = root / "inventory.csv"
    write_csv(inventory, INVENTORY, [
        {**stored("app-anchor", "L1", name="Existing Name", external_id="existing-1", aliases="Old"),
         "locality": "Existing Locality"},
        stored("app-untouched", "L2", name="Untouched", external_id="existing-2"),
        stored("app-other", "L3", name="Other", longitude="87.98"),
        stored("app-version", "L4", name="Version"),
        stored("app-reused", "L5", name="Reused"),
        stored("app-near", "L6", name="Nearby"),
    ])
    city = root / "city.json"
    write_json(city, dict(city_id="example-city", ulb="249630", revision="fixture-1", scope="SYNTHETIC",
                          approval_id="synthetic-example", observed_on=date.today().isoformat(),
                          expires_on=(date.today() + timedelta(days=7)).isoformat(), inventory_sha256=digest(inventory),
                          boundary={"type": "Polygon", "coordinates": [[[87.95, 25.2], [88.02, 25.2], [88.02, 25.3],
                                                                        [87.95, 25.3], [87.95, 25.2]]]}))
    mapping = root / "mapping.csv"
    write_csv(mapping, MAPPING, [dict(entity_uuid=entity(number), city_id="example-city", place_id=app_id,
                                      code=app_code, target_version=target_version)
                                  for number, app_id, app_code, target_version in [
                                      (2, "app-anchor", "L1", "7"), (3, "app-untouched", "L2", "7"),
                                      (6, "app-other", "L4", "7"), (7, "app-version", "L4", "6"),
                                      (13, "app-reused", "L5", "7"), (14, "", "L5", "7")]])
    candidate = root / "synthetic.csv"
    places = [
        place(name="New Hospital", aliases="Example Hospital|नमूना अस्पताल"),
        place(name="Verified New Name", external_id="existing-1"),
        place(name="Untouched", external_id="existing-2"),
        place(name="City External", longitude="88.1"),
        place(name="Invalid Coordinates", longitude=""),
        place(name="Conflicting app target"),
        place(name="Version changed"),
        place(name="Same Name", external_id="first"),
        place(name="Same Name", longitude="87.99001", external_id="second"),
        place(name="Unknown mapping", external_id="existing-1"),
        place(name="=Unsafe"),
        place(name="City Boundary", longitude="88.02"),
        place(name="Mapped twice A"),
        place(name="Mapped twice B"),
        place(name="Nearby", longitude="87.99001"),
    ]
    # Keep the same-source existing-ID test separate from the explicit update.
    places[9]["external_id"] = "existing-2"
    places[2]["external_id"] = ""
    write_csv(candidate, SIMULATION, [
        {"entity_uuid": entity(number), "source_name": "Synthetic", **{key: row[key] for key in APP_CSV[:8]}}
        for number, row in enumerate(places, 1)])
    args = dict(action="simulate", ulb="249630", ward="01", source=None, ward_bundle=None,
                simulation_csv=candidate, simulation_sha256=digest(candidate), city=city, city_sha256=digest(city),
                inventory=inventory, mapping=mapping, mapping_sha256=digest(mapping))
    return SimpleNamespace(**args)


class PlacesHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = APP / "config"
        self.args = examples(self.root)

    def run_examples(self):
        result = run_handoff(self.root, self.config, self.args)
        return result, Path(result["bundle"])

    def test_cases_and_replay(self):
        result, bundle = self.run_examples()
        preview = read_csv(bundle / "import_preview.csv", REPORT)
        self.assertEqual(result["mode"], "SIMULATION_ONLY")
        self.assertEqual(result["app_writes"], 0)
        self.assertEqual(result["app_import_candidates"], 0)
        self.assertEqual(result["simulation_candidates"], 3)
        self.assertEqual([row["disposition"] for row in preview], [
            "ADD", "UPDATE", "UNCHANGED", "REJECTED", "REJECTED", "UNMAPPED", "CONFLICT",
            "CONFLICT", "CONFLICT", "UNMAPPED", "REJECTED", "ADD", "CONFLICT", "CONFLICT", "CONFLICT",
        ])
        self.assertEqual(preview[6]["reason"], "TARGET_CHANGED")
        self.assertEqual(preview[-1]["reason"], "EXISTING_NEAR_SAME_NAME")
        self.assertTrue(all(row["pickup_ready"] == "NO" for row in preview))
        self.assertEqual(read_csv(bundle / "app_import_candidate.csv", APP_CSV), [])
        simulated = read_csv(bundle / "simulation_candidates.csv", APP_CSV)
        self.assertEqual((simulated[1]["place_id"], simulated[1]["code"]), ("app-anchor", "L1"))
        self.assertEqual((simulated[1]["locality"], simulated[1]["aliases"]), ("Existing Locality", "Old"))
        self.assertEqual(verify_handoff(bundle)[1]["simulation_candidates"], 3)
        self.assertEqual(self.run_examples()[0], result)

    def test_schema_only_and_scope(self):
        self.args.inventory = self.args.mapping = None
        result, bundle = self.run_examples()
        self.assertEqual(result["dispositions"], {"REJECTED": 2, "SCHEMA_ONLY": 13})
        self.assertEqual(read_csv(bundle / "simulation_candidates.csv", APP_CSV), [])

    def test_stale_and_tampered_inputs(self):
        city = read_json(self.args.city)
        city.update(observed_on="2020-01-01", expires_on="2020-01-02")
        self.args.city = self.root / "stale-city.json"
        write_json(self.args.city, city)
        with self.assertRaisesRegex(InvalidData, "SHA-256"):
            self.run_examples()
        self.args.city_sha256 = digest(self.args.city)
        with self.assertRaisesRegex(InvalidData, "stale"):
            self.run_examples()

    def test_changed_inventory_and_restricted_fields(self):
        with self.args.inventory.open("a", encoding="utf-8") as stream:
            stream.write("tampered\n")
        with self.assertRaisesRegex(InvalidData, "SHA-256"):
            self.run_examples()
        self.args.inventory = self.args.mapping = None
        rows = read_csv(self.args.simulation_csv, SIMULATION)
        self.args.simulation_csv = self.root / "restricted.csv"
        write_csv(self.args.simulation_csv, (*SIMULATION, "private_phone"),
                  [{**row, "private_phone": "synthetic private field"} for row in rows])
        self.args.simulation_sha256 = digest(self.args.simulation_csv)
        with self.assertRaisesRegex(InvalidData, "CSV header"):
            self.run_examples()

    def test_batch_limit_and_integrity(self):
        self.args.mapping = None
        self.args.simulation_csv = self.root / "large.csv"
        write_csv(self.args.simulation_csv, SIMULATION, [
            dict(entity_uuid=entity(number), source_name="Synthetic", **{key: row[key] for key in APP_CSV[:8]})
            for number in range(251) for row in [place(name=f"Different Example {number}")]])
        self.args.simulation_sha256 = digest(self.args.simulation_csv)
        result, bundle = self.run_examples()
        self.assertEqual(result["dispositions"], {"REJECTED": 251})
        self.assertEqual(result["simulation_candidates"], 0)
        with (bundle / "simulation_candidates.csv").open("a", encoding="utf-8") as stream:
            stream.write("changed,hospital,Street,,25.24,87.99,,,,\n")
        with self.assertRaisesRegex(InvalidData, "File integrity"):
            verify_handoff(bundle)
