import sys
import tempfile
import unittest
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))

from geometry_runtime import enable_geometry
from storage import InvalidData, read_csv, write_csv

enable_geometry(APP, True, lambda _: None)

from coverage import FIELDS, RESULT_FIELDS, audit_coverage, plan_coverage


class CoverageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def plan(self, budget):
        return plan_coverage(
            self.root, APP / "tests" / "fixtures" / "boundary.geojson", APP / "config" / "taxonomy.csv",
            200_000, 100, budget, ["EDUCATION", "HEALTHCARE"],
        )

    def test_budget_keeps_ids_and_unsearched_tasks_explicit(self):
        small = self.plan(2)
        broad = self.plan(100)
        self.assertEqual(small, self.plan(2))
        tasks = read_csv(Path(small["bundle"]) / "tasks.csv", FIELDS)
        others = read_csv(Path(broad["bundle"]) / "tasks.csv", FIELDS)
        self.assertEqual({row["task_id"] for row in tasks}, {row["task_id"] for row in others})
        counts = audit_coverage(Path(small["bundle"]))["counts"]
        self.assertEqual(counts, {"PENDING": 2, "SKIPPED_BUDGET": len(tasks) - 2})

    def test_failed_tasks_do_not_become_verified_empty(self):
        bundle = Path(self.plan(2)["bundle"])
        first, second = read_csv(bundle / "tasks.csv", FIELDS)[:2]
        results = self.root / "results.csv"
        write_csv(results, RESULT_FIELDS, [
            {"task_id": first["task_id"], "status": "EMPTY_VERIFIED", "result_count": "0"},
            {"task_id": second["task_id"], "status": "FAILED", "result_count": ""},
        ])
        report = audit_coverage(bundle, results)
        self.assertEqual(report["counts"]["FAILED"], 1)
        self.assertEqual(report["verified_tasks"], 1)
        self.assertFalse(report["frontier_complete"])

    def test_unplanned_result_is_rejected(self):
        bundle = Path(self.plan(1)["bundle"])
        skipped = read_csv(bundle / "tasks.csv", FIELDS)[1]
        results = self.root / "results.csv"
        write_csv(results, RESULT_FIELDS, [
            {"task_id": skipped["task_id"], "status": "EMPTY_VERIFIED", "result_count": "0"},
        ])
        with self.assertRaises(InvalidData):
            audit_coverage(bundle, results)


if __name__ == "__main__":
    unittest.main(verbosity=2)
