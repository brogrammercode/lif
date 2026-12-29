import csv
import io
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from argparse import Namespace
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry

enable_geometry(APP, True, print)

import terminal
from fixture import MASTER_FIELDS, create_run
from identity_state import build
from operator_shell import route
from quality_audit import completion, profile
from search_plan import build_plan
from spatial_state import evaluate
from storage import InvalidData, managed_root, read_json
from ward_export import compare, permitted, publish, record_changes, spreadsheet, verify


APP_ENTRY = APP / "src/onegeo/__main__.py"
CONFIG = APP / "config"
BOUNDARY = APP / "tests/fixtures/search_scope.geojson"
OBSERVATIONS = APP / "tests/fixtures/quality_identity.csv"


class QualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = tempfile.TemporaryDirectory(prefix="onegeo-quality-")
        cls.addClassCleanup(base.cleanup)
        cls.root = managed_root(Path(base.name))
        cls.plan = build_plan(cls.root, CONFIG, "249630", "01", profile="standard", categories=("EDUCATION", "HEALTHCARE"),
                              fixture_boundary=BOUNDARY)["plan_id"]
        identity = build(cls.root, CONFIG, "249630", "01", source=OBSERVATIONS, synthetic=True, boundary=BOUNDARY)
        cls.spatial = Path(evaluate(cls.root, CONFIG, Path(identity["bundle"]), {
            "fixture": True, "boundary": str(BOUNDARY), "neighbours": {}, "band_m": 15,
            "graph": "", "references": "", "candidates": "", "road_id": ""})["bundle"])

    def export(self, *, version="tests", plan=True, hook=None, resume=False):
        return publish(self.root, CONFIG, self.spatial, None, "standard", self.plan if plan else None,
                       write=True, resume=resume, offline=True, engine={"test": version}, hook=hook)

    def test_complete_fixture_exact_legacy_csv_and_coverage(self):
        result = self.export(resume=True)
        self.assertEqual(result["outcome"], "COMPLETE")
        self.assertEqual(result["recovery"]["passes"], 1)
        revision, rows, evidence, summary = verify(Path(result["bundle"]))
        self.assertEqual(revision["contract"]["scope"], "FIXTURE")
        self.assertEqual(summary["physical_accuracy"], "UNMEASURED")
        self.assertEqual((summary["master_rows"], summary["import_ready"], summary["pickup_ready"]), (1, 0, 0))
        self.assertEqual(summary["quantity_basis"]["ACTUAL_INSIDE"], 1)
        self.assertEqual(tuple(rows[0]), MASTER_FIELDS)
        self.assertEqual(len(MASTER_FIELDS), 31)
        self.assertEqual(rows[0]["target_ward_no"], "01")
        self.assertEqual(rows[0]["name"], 'Fixture "River" Clinic')
        self.assertEqual(rows[0]["name_hi"], "नदी चिकित्सालय")
        self.assertIn("River, Clinic", json.loads(rows[0]["aliases"]))
        self.assertEqual(evidence[0]["catalogue_import_ready"], "NO")
        self.assertEqual({row["category"] for row in summary["coverage"] if row["verified_area_ratio"] == 1},
                         {"EDUCATION", "HEALTHCARE"})
        self.assertEqual(self.export(resume=True)["revision"], result["revision"])
        self.assertFalse((Path(result["bundle"]).parents[1] / "LATEST_ELIGIBLE.json").exists())

    def test_partial_profiles_and_spreadsheet_projection(self):
        result = self.export(version="partial", plan=False)
        self.assertEqual(result["outcome"], "PARTIAL_WITH_GAPS")
        self.assertIn("SEARCH_EVIDENCE_UNAVAILABLE", result["summary"]["completion"]["required_gaps"])
        caps = [{"source_id": "exact", "category": "EDUCATION", "status": "CAPPED", "required": "YES", "is_leaf": "YES"}]
        quality = completion(profile(CONFIG, "fast"), "OFFICIAL", {"plan": "fixture"}, caps, [], 4, 2)
        self.assertIn("MANDATORY_TASK_GAPS", quality["required_gaps"])
        self.assertEqual(spreadsheet([{"name": " =2+2", "aliases": "\t=2+2", "remarks": "@SUM(A1)",
                                       "latitude": "-25.0", "longitude": "+86.2"}]),
                         [{"name": "' =2+2", "aliases": "'\t=2+2", "remarks": "'@SUM(A1)",
                           "latitude": "-25.0", "longitude": "+86.2"}])
        self.assertTrue(permitted(CONFIG, "overture_places", False))
        self.assertFalse(permitted(CONFIG, "overture_places", False, canonical=True))
        self.assertFalse(permitted(CONFIG, "google_maps", False))

    def test_diff_distinguishes_motion_lifecycle_and_boundary(self):
        row = {"name": "Clinic", "latitude": "25.25", "longitude": "86.92"}
        old = {"lifecycle": "OPEN", "boundary_revision": "first", "official_owner": "01", "ward_status": "INSIDE",
               "catalogue_import_ready": "YES", "pickup_ready": "NO"}
        moved = dict(row, longitude="86.94", name="Clinic East")
        new = dict(old, lifecycle="CLOSED", boundary_revision="second", official_owner="02", ward_status="OUTSIDE",
                   catalogue_import_ready="NO")
        self.assertEqual(record_changes(row, moved, old, new),
                         ["RENAMED", "MOVED", "CLOSED", "BOUNDARY_DECISION_CHANGED", "READINESS_CHANGED"])
        for status in ("RETIRED", "NOT_OBSERVED"):
            self.assertEqual(record_changes(row, row, old, dict(old, lifecycle=status)), [status])
        self.assertEqual(record_changes(row, dict(row, latitude="", longitude=""), old, old),
                         ["COORDINATE_EVIDENCE_CHANGED"])

    def test_abort_replay_and_tamper(self):
        first = self.export(version="before-abort", plan=False)
        area = Path(first["bundle"]).parents[1]
        previous = read_json(area / "LATEST_DIAGNOSTIC.json")

        def fail(stage):
            if stage == "committed":
                raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self.export(version="abort-after-rename", plan=False, hook=fail)
        self.assertEqual(read_json(area / "LATEST_DIAGNOSTIC.json"), previous)
        count = len(list((area / "revisions").iterdir()))
        recovered = self.export(version="abort-after-rename", plan=False)
        self.assertEqual(len(list((area / "revisions").iterdir())), count)
        self.assertEqual(read_json(area / "LATEST_DIAGNOSTIC.json")["revision"], recovered["revision"])
        self.assertEqual(compare(Path(first["bundle"]), Path(recovered["bundle"]))["changes"], [])
        copy = self.root / "tamper" / recovered["revision"]
        shutil.copytree(recovered["bundle"], copy)
        with (copy / "ward_01_poi_catalogue.csv").open("ab") as file:
            file.write(b"corrupt")
        with self.assertRaises(InvalidData):
            verify(copy)


class FauxTTY(io.StringIO):
    def isatty(self):
        return True


class TerminalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="onegeo-terminal-")
        self.addCleanup(tmp.cleanup)
        self.root = managed_root(Path(tmp.name))

    def cli(self, *arguments, input=None):
        return subprocess.run([sys.executable, "-I", str(APP_ENTRY), "--workspace", str(self.root), "--offline",
                               "--no-color", *arguments], capture_output=True, text=True, encoding="utf-8", input=input,
                              timeout=45, check=False)

    def test_plain_tty_log_filters_and_shell_routing(self):
        text = io.StringIO()
        flags = Namespace(display_format="json", quiet=False, verbose=False, no_color=False, root=self.root)
        output = terminal.Terminal(flags, text)
        output.bind("fixture-run")
        output.event("discovery", "SUCCEEDED", source_id="source-a", task_id="task-a", known=2, finished=1)
        output.event("discovery", "RETRYABLE", source_id="source-b", task_id="task-b", known=4, finished=1, retries=1)
        self.assertNotIn("\x1b", text.getvalue())
        self.assertIn("4 known tasks (dynamic)", text.getvalue())
        tty = FauxTTY()
        rich = terminal.Terminal(flags, tty)
        rich.rich = True
        rich.event("discovery", "RUNNING", known=4, finished=1)
        rich.event("discovery", "RUNNING", known=4, finished=2)
        self.assertEqual(tty.getvalue().count("\x1b"), 1)
        selected = self.cli("logs", "--run", "fixture-run", "--stage", "discovery", "--source", "source-b",
                            "--status", "RETRYABLE", "--since", "2020-01-01T00:00:00Z", "--format", "csv")
        self.assertEqual(selected.returncode, 0, selected.stderr)
        parsed = list(csv.DictReader(io.StringIO(selected.stdout)))
        self.assertEqual([row["task_id"] for row in parsed], ["task-b"])
        self.assertEqual(route("/use 249630 02", ("249630", "01")), ("use", ("249630", "02")))
        with self.assertRaises(InvalidData):
            route("/run --workspace elsewhere", ("249630", "01"))
        shell = self.cli("shell", input="/use 249630 02\n/plan --fixture\n/powershell whoami\n/exit\n")
        self.assertEqual(shell.returncode, 0, shell.stderr)
        self.assertEqual([json.loads(line).get("outcome", "PLAN") for line in shell.stdout.splitlines()],
                         ["SCOPE_SELECTED", "PLAN", "COMMAND_REJECTED", "SHELL_CLOSED"])

    def test_unattended_batch_and_invalid_scope(self):
        failed = self.cli("run", "--ulb", "..", "--fixture", "--non-interactive")
        self.assertEqual(failed.returncode, 2)
        self.assertEqual(json.loads(failed.stdout)["error_code"], "INVALID_INPUT")
        batch = self.cli("batch", "--fixture", "--ulb", "249630", "--wards", "01,02", "--non-interactive", "--quiet")
        self.assertEqual(batch.returncode, 0, batch.stderr)
        done = json.loads(batch.stdout)
        self.assertEqual(len(done["members"]), 2)
        repeated = self.cli("batch", "--resume-batch", done["batch_id"], "--non-interactive", "--quiet")
        self.assertEqual(json.loads(repeated.stdout), done)

    def test_actual_windows_control_c_and_resume(self):
        rows = [{"task_id": f"test-{number}", "poi_id": f"test-poi-{number}",
                 "name": f"Fixture {number}", "name_hi": "", "category": "EDUCATION"} for number in range(75)]
        run = create_run(self.root, "249630", "01", "standard", rows)
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        proc = subprocess.Popen([sys.executable, "-I", str(APP_ENTRY), "resume", "--run", run.name, "--workspace",
                                 str(self.root), "--offline", "--quiet"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 encoding="utf-8", creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup)
        try:
            deadline = time.monotonic() + 15
            while len(list((run / "tasks").glob("test-*"))) < 3 and proc.poll() is None and time.monotonic() < deadline:
                time.sleep(0.015)
            if proc.poll() is not None:
                self.fail(f"Worker exited before the console signal: {proc.communicate(timeout=3)}")
            # A helper attaches to the isolated child console and broadcasts real CTRL_C_EVENT only there.
            helper = (
                "import ctypes,sys,time; k=ctypes.windll.kernel32; k.FreeConsole(); "
                "assert k.AttachConsole(int(sys.argv[1])); assert k.SetConsoleCtrlHandler(None,1); "
                "assert k.GenerateConsoleCtrlEvent(0,0); time.sleep(.2); k.FreeConsole()")
            sent = subprocess.run([sys.executable, "-I", "-c", helper, str(proc.pid)], capture_output=True,
                                  creationflags=subprocess.CREATE_NO_WINDOW, timeout=10, check=False)
            self.assertEqual(sent.returncode, 0, sent.stderr)
            stdout, stderr = proc.communicate(timeout=15)
            self.assertEqual(proc.returncode, 130, (stdout, stderr))
            self.assertEqual(json.loads(stdout)["run_id"], run.name)
            marker = read_json(run / "interrupt.json")
            self.assertEqual(marker["run_id"], run.name)
            prior = {part.name for part in (run / "tasks").glob("test-*")}
            self.assertTrue(0 < len(prior) < len(rows))
            resumed = self.cli("resume", "--run", run.name, "--quiet")
            self.assertEqual(resumed.returncode, 0, resumed.stderr)
            result = json.loads(resumed.stdout)
            self.assertEqual(result["new_commits"], len(rows) - len(prior))
            self.assertEqual(result["run_id"], run.name)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)

    def test_second_interrupt_exits_without_waiting_for_grace(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import terminal; "
                "terminal.control_signal(None,None); terminal.control_signal(None,None)")
        outcome = subprocess.run([sys.executable, "-I", "-c", code, str(APP_ENTRY.parent)],
                                 capture_output=True, timeout=4, check=False)
        self.assertEqual(outcome.returncode, 130)
