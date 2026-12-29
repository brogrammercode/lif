import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
SOURCE = APP / "src" / "onegeo"
sys.path.insert(0, str(SOURCE))

from fixture import create_run, execute, plan_fixture, status, verify_bundle
from places_preview import fixture_preview
from registry import SOURCE_FIELDS, source_rows, ward_rows
from storage import Busy, InvalidData, ward_lock, write_csv


class FixturePipelineTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="onegeo test ")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        rows = plan_fixture(APP / "tests" / "fixtures" / "observations.csv")
        self.run = create_run(self.root, "249630", "01", "exhaustive", rows)

    def test_hard_exit_after_first_commit_then_resume(self):
        result = subprocess.run([
            sys.executable, "-I", "-c",
            "import os, sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
            "from fixture import execute; "
            "execute(Path(sys.argv[2]), Path(sys.argv[3]), lambda _: os._exit(91))",
            str(SOURCE), str(self.root), str(self.run),
        ], check=False)
        self.assertEqual(result.returncode, 91)
        first = status(self.root, self.run)
        self.assertEqual(first["committed_tasks"], ["fixture-001"])
        self.assertEqual(first["pending_tasks"], ["fixture-002"])
        self.assertEqual(execute(self.root, self.run, lambda _: None)["new_commits"], 1)
        repeated = execute(self.root, self.run, lambda _: None)
        self.assertEqual(repeated["new_commits"], 0)
        bundle = verify_bundle(Path(repeated["bundle"]))
        self.assertEqual(bundle["files"]["catalogue.csv"]["rows"], 2)
        self.assertEqual(bundle["files"]["import_ready.csv"]["rows"], 0)

    def test_corrupt_task_is_not_replayed_or_exported(self):
        def stop(_):
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            execute(self.root, self.run, stop)
        task = self.run / "tasks" / "fixture-001" / "observation.csv"
        task.write_text("corrupt", encoding="utf-8")
        with self.assertRaises(InvalidData):
            execute(self.root, self.run, lambda _: None)
        self.assertFalse((self.root / "output").exists())

    def test_active_writer_blocks_second_coordinator(self):
        with ward_lock(self.run.parent / ".coordinator.lock"):
            with self.assertRaises(Busy):
                execute(self.root, self.run, lambda _: None)

    def test_export_does_not_process_pending_work(self):
        with self.assertRaises(Busy):
            execute(self.root, self.run, lambda _: None, export_only=True)
        self.assertFalse((self.run / "tasks").exists())

    def test_modified_export_is_rejected(self):
        result = execute(self.root, self.run, lambda _: None)
        bundle = Path(result["bundle"])
        with (bundle / "catalogue.csv").open("ab") as stream:
            stream.write(b"x")
        with self.assertRaises(InvalidData):
            verify_bundle(bundle)

    def test_places_preview_excludes_every_synthetic_row(self):
        result = execute(self.root, self.run, lambda _: None)
        bundle = Path(result["bundle"])
        contract = APP / "docs" / "PLACES_CONTRACT.md"
        preview = fixture_preview(self.root, bundle, contract)
        self.assertEqual(preview, fixture_preview(self.root, bundle, contract))
        self.assertEqual(preview["eligible"], 0)
        self.assertEqual(preview["rejected"], 2)
        self.assertFalse((Path(preview["bundle"]) / "app_import_candidate.csv").exists())

    def test_modified_plan_is_rejected(self):
        with (self.run / "plan.csv").open("ab") as stream:
            stream.write(b"x")
        with self.assertRaisesRegex(InvalidData, "plan checksum"):
            execute(self.root, self.run, lambda _: None)

    def test_registry_distinguishes_ulb_observation_from_ward_authority(self):
        ward, = ward_rows(APP / "config")
        self.assertEqual(ward["ulb_code"], "249630")
        self.assertEqual(ward["ward_no"], "01")
        self.assertEqual(ward["jurisdiction_status"], "OFFICIAL_CODE_OBSERVED")
        self.assertEqual(ward["authority_status"], "OFFICIAL_RECORD_OBSERVED")
        self.assertEqual(ward["boundary_revision"], "")

    def test_source_registry_rejects_unverified_activation(self):
        source = source_rows(APP / "config")[0]
        source["collection_status"] = "READY"
        write_csv(self.root / "sources.csv", SOURCE_FIELDS, [source])
        with self.assertRaises(InvalidData):
            source_rows(self.root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
