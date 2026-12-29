import ctypes
import errno
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
SOURCE = APP / "src" / "onegeo"
sys.path.insert(0, str(SOURCE))

from fixture import create_run, execute, matching_runs, metadata, plan_fixture, status
from geometry_runtime import enable_geometry
from local_batch import plan_batch, run_batch
from run_ledger import append_event, dispatch_read, events, reserve
from state_schema import TABLES, validate
from storage import Busy, InvalidData, digest, managed_root, read_json
from ward_state import commit, current, load_revision, portable_copy, restore, revisions, select, spatial_lookup, ward_root


class FoundationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="onegeo G1 ")
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.root = managed_root(self.base / "workspace A")
        self.rows = plan_fixture(APP / "tests" / "fixtures" / "observations.csv")

    def job(self):
        return create_run(self.root, "249630", "01", "exhaustive", self.rows)

    def test_reuses_compatible_jobs_and_surfaces_ambiguous_selection(self):
        one = self.job()
        pins = metadata(one)["pins"]
        self.assertEqual(matching_runs(self.root, "249630", "01", "exhaustive", self.rows, pins, "fixture"), [one])
        two = self.job()
        self.assertEqual(matching_runs(self.root, "249630", "01", "exhaustive", self.rows, pins, "fixture"),
                         sorted([one, two]))
        self.assertEqual(matching_runs(self.root, "249630", "01", "fast", self.rows, pins, "fixture"), [])
        execute(self.root, one, lambda _: None)
        self.assertEqual(matching_runs(self.root, "249630", "01", "exhaustive", self.rows, pins, "fixture"), [two])

    def test_pins_official_inputs_and_fails_if_saved_bytes_change(self):
        run = self.job()
        revision = metadata(run)["pins"]["registry"]["revision"]
        path = self.root / "registry" / revision / "wards.csv"
        with path.open("ab") as stream:
            stream.write(b"x")
        with self.assertRaisesRegex(InvalidData, "snapshot hash"):
            execute(self.root, run, lambda _: None)

    def test_uncertain_reservations_count_and_terminal_results_never_replay(self):
        run = self.job()
        limits = dict(request_limit=2, disk_floor=0)
        reserve(run, "fixture-001", requests=1, size=0, **limits)
        reserve(run, "fixture-001", requests=1, size=0, **limits)
        self.assertEqual([row["state"] for row in events(run, "fixture-001")],
                         ["RESERVED", "UNCERTAIN", "RESERVED"])
        with self.assertRaises(InvalidData):
            reserve(run, "fixture-002", requests=1, size=0, **limits)
        append_event(run, "fixture-001", "EMPTY_VERIFIED")
        with self.assertRaisesRegex(InvalidData, "Terminal"):
            reserve(run, "fixture-001", requests=0, size=0, **limits)

    def test_eligible_reads_record_budget_before_call_and_terminal_outcomes(self):
        run = self.job()
        limits = dict(size=0, request_limit=4, disk_floor=0)
        def read():
            self.assertEqual(events(run, "lookup")[-1]["state"], "RESERVED")
            return []

        self.assertEqual(dispatch_read(run, "lookup", read, lambda *_: None, eligible=True, **limits),
                         "EMPTY_VERIFIED")
        self.assertEqual(dispatch_read(run, "denied", lambda: self.fail("ineligible read was sent"),
                                       lambda *_: None, eligible=False, **limits), "BLOCKED_POLICY")

        def timeout():
            raise TimeoutError()

        self.assertEqual(dispatch_read(run, "timeout", timeout, lambda *_: None, eligible=True, **limits),
                         "RETRYABLE")
        with self.assertRaisesRegex(InvalidData, "not due"):
            reserve(run, "timeout", requests=1, **limits)

        def bad_payload(*_):
            raise InvalidData("bad input")

        self.assertEqual(dispatch_read(run, "malformed", lambda: {}, bad_payload, eligible=True, **limits),
                         "FAILED_SCHEMA")

    def test_disk_budget_failure_creates_no_reservation_or_head(self):
        run = self.job()
        with patch("run_ledger.shutil.disk_usage") as usage:
            usage.return_value.free = 0
            with self.assertRaisesRegex(OSError, "disk space"):
                execute(self.root, run, lambda _: None)
        self.assertEqual(events(run, "fixture-001"), [])
        self.assertIsNone(current(ward_root(self.root, "249630", "01")))

    def test_head_failure_preserves_old_snapshot_then_reuses_new_commit(self):
        original = execute(self.root, self.job(), lambda _: None)
        folder = ward_root(self.root, "249630", "01")
        run = self.job()
        fault = OSError(errno.ENOSPC, "injected disk full at HEAD")
        with patch("ward_state.atomic_json", side_effect=fault):
            with self.assertRaises(OSError):
                execute(self.root, run, lambda _: None)
        self.assertEqual(current(folder), original["revision"])
        self.assertEqual(len(revisions(folder)), 2)
        resumed = execute(self.root, run, lambda _: None)
        self.assertEqual(resumed["new_commits"], 0)
        self.assertEqual(current(folder), resumed["revision"])
        old, first = load_revision(folder / "revisions" / original["revision"])
        new, second = load_revision(folder / "revisions" / resumed["revision"])
        self.assertEqual(first["aliases.csv"], second["aliases.csv"])
        self.assertEqual(new["parent"], old["revision"])

    def test_recover_after_process_exit_between_shard_and_event(self):
        run = self.job()
        code = (
            "import os,sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); "
            "import fixture,run_ledger; original=run_ledger.append_event; "
            "run_ledger.append_event=lambda *a,**kw: os._exit(92) if a[2]=='SUCCEEDED' else original(*a,**kw); "
            "fixture.execute(Path(sys.argv[2]),Path(sys.argv[3]),print)"
        )
        process = subprocess.run([sys.executable, "-I", "-c", code, str(SOURCE), str(self.root), str(run)])
        self.assertEqual(process.returncode, 92)
        self.assertEqual(status(self.root, run)["committed_tasks"], ["fixture-001"])
        self.assertEqual(events(run, "fixture-001")[-1]["state"], "RESERVED")
        result = execute(self.root, run, lambda _: None)
        self.assertEqual(result["new_commits"], 1)
        self.assertEqual(events(run, "fixture-001")[-1]["state"], "SUCCEEDED")

    def test_orphan_staging_is_quarantined_without_reading_as_result(self):
        run = self.job()
        orphan = run / "tasks" / ".pending-orphan"
        orphan.mkdir(parents=True)
        (orphan / "partial.csv").write_text("bad", encoding="utf-8")
        result = execute(self.root, run, lambda _: None)
        self.assertEqual(result["new_commits"], 2)
        self.assertFalse(orphan.exists())
        self.assertTrue((self.root / "quarantine" / f"{run.name}-.pending-orphan").is_dir())

    def test_snapshot_can_be_backed_up_transferred_restored_and_replayed(self):
        result = execute(self.root, self.job(), lambda _: None)
        revision = result["revision"]
        folder = ward_root(self.root, "249630", "01")
        source = folder / "revisions" / revision
        backup = self.root / "backups" / revision
        checksum = portable_copy(source, backup)
        other = managed_root(self.base / "workspace B")
        incoming = other / "incoming" / revision
        shutil.copytree(backup, incoming)
        self.assertEqual(restore(other, "249630", "01", revision, checksum)["outcome"], "RESTORED")
        self.assertEqual(restore(other, "249630", "01", revision, checksum)["outcome"], "ALREADY_IMPORTED")
        restored = ward_root(other, "249630", "01") / "revisions" / revision
        self.assertEqual(load_revision(source), load_revision(restored))
        self.assertIn("input-registry-wards.csv", read_json(restored / "manifest.json")["files"])
        with self.assertRaisesRegex(InvalidData, "originating checksum"):
            restore(other, "249630", "01", revision, "0" * 64)

    def test_conflict_records_both_revisions_without_replacing_head(self):
        first = execute(self.root, self.job(), lambda _: None)["revision"]
        other = managed_root(self.base / "workspace B")
        other_run = create_run(other, "249630", "01", "exhaustive", self.rows)
        second = execute(other, other_run, lambda _: None)["revision"]
        src = ward_root(other, "249630", "01") / "revisions" / second
        checksum = portable_copy(src, self.root / "incoming" / second)
        report = restore(self.root, "249630", "01", second, checksum)
        self.assertEqual(report["outcome"], "CONFLICT")
        self.assertEqual(current(ward_root(self.root, "249630", "01")), first)

    def test_policy_expiration_blocks_export_and_restore(self):
        tables = {name: [] for name in TABLES}
        tables["evidence.csv"] = [{"evidence_id": "one", "source_id": "fixture",
            "source_revision": "example", "source_url": "", "retrieved_at": "2026-12-28T00:00:00Z",
            "policy_revision": "local-fixture", "expires_at": "2099-12-31T00:00:00Z",
            "payload_sha256": "0" * 64}]
        folder = ward_root(self.root, "249630", "01")
        revision = commit(folder, "expiring", tables, {}, synthetic=True)
        source = folder / "revisions" / revision
        backup = self.root / "backups" / revision
        checksum = portable_copy(source, backup)
        other = managed_root(self.base / "expired destination")
        shutil.copytree(backup, other / "incoming" / revision)
        with patch("ward_state.datetime") as clock:
            clock.now.return_value = datetime(2100, 1, 1, tzinfo=timezone.utc)
            with self.assertRaisesRegex(InvalidData, "expired"):
                portable_copy(source, self.root / "backups" / "new-copy")
            with self.assertRaisesRegex(InvalidData, "expired"):
                restore(other, "249630", "01", revision, checksum)
        self.assertIsNone(current(ward_root(other, "249630", "01")))

    def test_old_csv_migration_preserves_rows_and_can_roll_back(self):
        tables = {name: [] for name in TABLES}
        tables["entities.csv"].append({"entity_id": "00000000-1111-2222-3333-444444444444",
            "ulb": "249630", "ward": "01", "name": "Fixture", "category": "EDUCATION", "status": "ACTIVE"})
        folder = ward_root(self.root, "249630", "01")
        before = commit(folder, "legacy", tables, {}, synthetic=True, schema=1)
        old_path = folder / "revisions" / before
        initial = digest(old_path / "entities.csv")
        with patch("ward_state.atomic_json", side_effect=OSError(errno.ENOSPC, "interrupted conversion")):
            with self.assertRaises(OSError):
                commit(folder, "upgrade", tables, {}, synthetic=True)
        self.assertEqual(current(folder), before)
        after = commit(folder, "upgrade", tables, {}, synthetic=True)
        self.assertEqual(load_revision(folder / "revisions" / after)[1], tables)
        select(folder, before)
        self.assertEqual(current(folder), before)
        self.assertEqual(digest(old_path / "entities.csv"), initial)

    def test_bad_head_reports_valid_candidates_until_explicit_selection(self):
        result = execute(self.root, self.job(), lambda _: None)
        folder = ward_root(self.root, "249630", "01")
        (folder / "HEAD.json").write_text("truncated", encoding="ascii")
        with self.assertRaisesRegex(InvalidData, "explicitly select"):
            current(folder)
        self.assertIn(result["revision"], revisions(folder))
        select(folder, result["revision"])
        self.assertEqual(current(folder), result["revision"])

    def test_windows_sharing_violation_does_not_replace_head(self):
        folder = ward_root(self.root, "249630", "01")
        first = execute(self.root, self.job(), lambda _: None)["revision"]
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        open_file = kernel.CreateFileW
        open_file.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p,
                              ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p]
        open_file.restype = ctypes.c_void_p
        handle = open_file(str(folder / "HEAD.json"), 0x80000000, 1, None, 3, 0x80, None)
        self.assertNotEqual(handle, ctypes.c_void_p(-1).value)
        run = self.job()
        try:
            with self.assertRaises(PermissionError) as captured:
                execute(self.root, run, lambda _: None)
            self.assertIn(captured.exception.winerror, {5, 32, 33})
            self.assertEqual(current(folder), first)
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
        self.assertNotEqual(execute(self.root, run, lambda _: None)["revision"], first)

    def test_exit_at_task_snapshot_head_and_export_boundaries(self):
        code = """
import os, sys
from pathlib import Path
from contextlib import contextmanager
sys.path.insert(0, sys.argv[1])
import fixture, ward_state, storage
mode = sys.argv[4]

def stage(module, section):
    original = module.staged_directory
    @contextmanager
    def intercept(target):
        selected = (target.parent.name == 'tasks' if section == 'task' else
                    target.parent.name == 'revisions' if section == 'snapshot' else
                    'output' in target.parts)
        with original(target) as scratch:
            yield scratch
            if selected and mode == section + '-before':
                os._exit(93)
        if selected and mode == section + '-after':
            os._exit(93)
    module.staged_directory = intercept

if mode.startswith('snapshot'):
    stage(ward_state, 'snapshot')
elif mode.startswith('head'):
    def replace(path, value):
        if mode == 'head-after':
            storage.atomic_json(path, value)
        os._exit(93)
    ward_state.atomic_json = replace
else:
    stage(fixture, mode.split('-')[0])
fixture.execute(Path(sys.argv[2]), Path(sys.argv[3]), lambda _: None)
"""
        for mode in ("task-before", "task-after", "snapshot-before", "snapshot-after",
                     "head-before", "head-after", "export-before", "export-after"):
            with self.subTest(mode=mode):
                run = self.job()
                process = subprocess.run([sys.executable, "-I", "-c", code, str(SOURCE),
                                          str(self.root), str(run), mode])
                self.assertEqual(process.returncode, 93)
                resumed = execute(self.root, run, lambda _: None)
                self.assertEqual(resumed["tasks"], 2)
                self.assertEqual(resumed["import_ready"], 0)
                self.assertEqual(current(ward_root(self.root, "249630", "01")), resumed["revision"])

    def test_schema_rejects_missing_links_and_formula_text(self):
        tables = {name: [] for name in TABLES}
        tables["aliases.csv"].append({"namespace": "fixture", "external_id": "one",
                                     "entity_id": "00000000-1111-2222-3333-444444444444"})
        with self.assertRaisesRegex(InvalidData, "Missing entity_id"):
            validate(tables, "249630", "01")
        tables["aliases.csv"][0]["external_id"] = "=formula()"
        with self.assertRaisesRegex(InvalidData, "unsafe text"):
            validate(tables, "249630", "01")

    def test_rebuilds_spatial_and_identity_indices_with_signed_coordinates(self):
        enable_geometry(APP, True, lambda _: None)
        folder = ward_root(self.root, "249630", "01")
        original = execute(self.root, self.job(), lambda _: None)["revision"]
        _, tables = load_revision(folder / "revisions" / original)
        observation = tables["observations.csv"][0]
        tables["coordinates.csv"].append({"coordinate_id": "point-1",
            "observation_id": observation["observation_id"], "role": "ACTUAL", "original_crs": "EPSG:4326",
            "latitude": "-5.25", "longitude": "-8.5", "accuracy_m": "", "boundary_revision": "fixture",
            "eligible": "NO"})
        tables["geometries.csv"].append({"geometry_id": "road-1", "entity_id": observation["entity_id"],
            "evidence_id": observation["evidence_id"], "role": "REPRESENTATIVE", "original_crs": "EPSG:4326",
            "boundary_revision": "fixture", "sidecar": "road.geojson", "eligible": "NO"})
        revision = commit(folder, "spatial-fixture", tables, {}, synthetic=True,
                          sidecars={"road.geojson": {"type": "LineString",
                                                    "coordinates": [[10, 10], [10.1, 10.1]]}})
        result = spatial_lookup(folder / "revisions" / revision, [-9, -6, -8, -5], 100)
        self.assertEqual(result["indexed_features"], 2)
        self.assertEqual([item["id"] for item in result["matches"]], ["point-1"])
        self.assertEqual(result["matches"][0]["entity_id"], observation["entity_id"])

    def test_rollback_does_not_let_completed_job_repromote_state(self):
        one = execute(self.root, self.job(), lambda _: None)["revision"]
        two = self.job()
        execute(self.root, two, lambda _: None)
        folder = ward_root(self.root, "249630", "01")
        select(folder, one)
        execute(self.root, two, lambda _: None)
        self.assertEqual(current(folder), one)

    def test_nested_root_is_rejected(self):
        with self.assertRaisesRegex(InvalidData, "overlap"):
            managed_root(self.root / "incoming" / "another-root")

    def test_parent_of_preexisting_managed_root_is_rejected(self):
        parent = self.base / "other"
        managed_root(parent / "incoming" / "nested")
        with self.assertRaisesRegex(InvalidData, "overlap"):
            managed_root(parent)

    def test_competing_process_reports_the_running_job(self):
        run = self.job()
        code = (
            "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
            "from storage import ward_lock; "
            "exec('with ward_lock(Path(sys.argv[2]), sys.argv[3]):\\n print(\"ready\", flush=True)\\n input()')"
        )
        child = subprocess.Popen([sys.executable, "-I", "-c", code, str(SOURCE),
                                  str(run.parent / ".coordinator.lock"), run.name],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(child.stdout.readline().strip(), "ready")
            with self.assertRaisesRegex(Busy, run.name):
                execute(self.root, run, lambda _: None)
        finally:
            child.communicate("\n", timeout=5)
        self.assertEqual(execute(self.root, run, lambda _: None)["new_commits"], 2)

    def test_interrupt_records_resume_and_keeps_completed_task(self):
        run = self.job()

        def interrupt(_):
            raise KeyboardInterrupt()

        with self.assertRaises(KeyboardInterrupt):
            execute(self.root, run, interrupt)
        self.assertEqual(read_json(run / "interrupt.json")["run_id"], run.name)
        self.assertEqual(execute(self.root, run, lambda _: None)["new_commits"], 1)

    def test_batch_members_can_recover_without_replacing_completed_members(self):
        batch = plan_batch(self.root, "249630", ["01", "02"], "exhaustive", self.rows)
        seen = []

        def interrupt(message):
            if message.startswith("Running "):
                seen.append(message)
                if len(seen) == 2:
                    raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            run_batch(self.root, batch, interrupt)
        after = run_batch(self.root, batch, lambda _: None)
        self.assertEqual(after["outcome"], "FIXTURE_COMPLETE")
        self.assertEqual(len(after["members"]), 2)
        self.assertEqual(after, run_batch(self.root, batch, lambda _: None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
