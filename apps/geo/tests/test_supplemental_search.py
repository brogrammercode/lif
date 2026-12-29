import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry

enable_geometry(APP, True, print)

from boundary_policy import SourceBlocked
from document_pdf import ocr_tokens, pdf_pages
from run_ledger import events
from search_plan import build_plan, load_plan
from search_run import execute, reconcile, refine, status
from search_scope import fixture_scope
from shapely import box
from storage import Busy, InvalidData, atomic_json, read_csv, ward_lock, write_json
from supplemental import DIRECTORY, directory_rows, mark_duplicates, parse_directory, pilot, survey_rows, text_leads


FIXTURE = APP / "tests" / "fixtures" / "search_scope.geojson"
ENTRY = {"source_id": "directory_fixture", "document_id": "test-document", "kind": "merchant",
         "sha256": "0" * 64, "format": "csv", "url": "https://example.test/branch",
         "published_on": "2026-12-01", "observed_on": "2026-12-02", "business_name": "Fixture School",
         "branch_address": "13 East Road Test Colony"}
POLICY = {"revision": "review-test", "attribution": "Synthetic"}
HEADER = ",".join(DIRECTORY)
VALID = "A1,Fixture School,13 East Road Test Colony,Test Colony,EDUCATION,https://example.test/branch"


class EvidenceTests(unittest.TestCase):
    def test_csv_schema_partial_duplicate_branch_and_freshness(self):
        body = ("\ufeff" + HEADER + "\n" + VALID + "\nA1,Fixture School,Wrong Branch,Other,EDUCATION,https://example.test/branch\n"
                "missing,field\n").encode()
        rows, rejected = parse_directory(body, ENTRY, POLICY, today=date(2026, 12, 28))
        self.assertEqual(rejected, 1)
        self.assertEqual([row["branch_status"] for row in rows], ["BRANCH_CORROBORATED", "BRANCH_MISMATCH"])
        mark_duplicates(rows)
        self.assertEqual({row["duplicate_status"] for row in rows}, {"DUPLICATE_ID_VERSION_PRESERVED"})
        stale, _ = parse_directory(body, ENTRY, POLICY, today=date(2028, 1, 1))
        self.assertEqual(stale[0]["branch_status"], "STALE_BRANCH_EVIDENCE")
        self.assertEqual(stale[0]["freshness"], "STALE")
        self.assertNotEqual(rows[0]["observation_id"], rows[1]["observation_id"])
        with self.assertRaises(InvalidData):
            directory_rows(b"bad,header\nx,y", "csv")
        with self.assertRaises(UnicodeError):
            directory_rows(b"\xff", "csv")

    def test_html_json_pdf_preserve_page_and_allowlisted_fields(self):
        table = ("<table><tr>" + "".join(f"<th>{name}</th>" for name in DIRECTORY)
                 + "<th>phone</th></tr><tr>" + "".join(f"<td>{part}</td>" for part in VALID.split(","))
                 + "<td>CONTACT_SHOULD_NOT_APPEAR</td></tr></table>").encode()
        rows, _ = parse_directory(table, {**ENTRY, "format": "html"}, POLICY, today=date(2026, 12, 28))
        self.assertNotIn("CONTACT_SHOULD_NOT_APPEAR", json.dumps(rows))
        data = dict(zip(DIRECTORY, VALID.split(","), strict=True))
        json_rows = directory_rows(json.dumps({"records": [data]}).encode(), "json")
        self.assertEqual(json_rows[0][2], data)
        with self.assertRaises(InvalidData):
            directory_rows(b'{"records":[],"records":[]}', "json")
        page = " | ".join(DIRECTORY) + "\n" + " | ".join(VALID.split(","))
        with patch("document_pdf.command", side_effect=[b"Pages: 2\nEncrypted: no\n",
                                                        (page + "\f" + page + "\f").encode()]):
            pdf_rows = directory_rows(b"%PDF-1.4\nfixture", "pdf")
        self.assertEqual([(item[0], item[1]) for item in pdf_rows], [(1, 2), (2, 2)])
        with patch("document_pdf.command", return_value=b"Pages: 9\nEncrypted: no\n"):
            with self.assertRaises(InvalidData):
                pdf_pages(b"%PDF-1.4\nfixture")

    def test_ocr_uncertain_numeric_tokens_and_missing_engine(self):
        tsv = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tconf\ttext\n"
               "5\t1\t1\t1\t1\t1\t93\tस्कूल\n5\t1\t1\t1\t1\t2\t97\t25.2401\n"
               "5\t1\t1\t1\t1\t3\t35\tLane\n").encode()
        words = ocr_tokens(tsv)[0]["tokens"]
        self.assertEqual([word["uncertain"] for word in words], [False, True, True])
        self.assertTrue(all("longitude" not in word for word in words))
        with patch("document_pdf.shutil.which", return_value=None):
            with self.assertRaises(SourceBlocked):
                pdf_pages(b"%PDF-1.4\nfixture", ocr="eng+hin")

    def test_mentions_ambiguity_and_syndication_are_review_only(self):
        mentions = text_leads(b"Locality: Test Colony; Road: East Road; Landmark: Water tower\nmaybe an old shop")
        self.assertEqual({item[2] for item in mentions}, {"locality", "road", "landmark", "narrative"})
        first = {"source_id": "one", "source_group": "pool", "external_id": "x", "name": "School", "address": "Lane"}
        copies = [first, {**first, "source_id": "two"}]
        mark_duplicates(copies)
        self.assertTrue(all(item["source_independence"] == "SHARED_ORIGIN" for item in copies))

    def test_csv_gpx_and_geojson_survey_never_publish_actual_coordinates(self):
        csv = (",".join(("external_id", "name", "latitude", "longitude", "observed_at", "accuracy_m"))
               + "\na,Synthetic,25.24,86.92,2026-01-01T00:00:00+00:00,8\nb,Bad,97,86,2026-01-01T00:00:00Z,8").encode()
        gpx = (b'<gpx xmlns="http://www.topografix.com/GPX/1/1"><wpt lat="25.24" lon="86.92">'
               b'<name>Synthetic</name><time>2026-01-01T00:00:00Z</time></wpt></gpx>')
        geojson = json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature",
                             "geometry": {"type": "Point", "coordinates": [86.92, 25.24]},
                             "properties": {"external_id": "a", "name": "Synthetic",
                                            "observed_at": "2026-01-01T00:00:00Z"}}]}).encode()
        for fmt, data, rejected in (("csv", csv, [2]), ("gpx", gpx, []), ("geojson", geojson, [])):
            rows, errors = survey_rows(data, fmt)
            self.assertEqual(len(rows), 1)
            self.assertEqual(errors, rejected)
            self.assertEqual(rows[0]["coordinate_role"], "SURVEY_UNVERIFIED")
            self.assertFalse(rows[0]["import_ready"])
        with self.assertRaises(InvalidData):
            survey_rows(b'<!DOCTYPE gpx SYSTEM "invalid">', "gpx")
        with self.assertRaises(InvalidData):
            survey_rows(b"<gpx>", "gpx")

    def test_optional_document_errors_leave_other_sources_visible(self):
        with tempfile.TemporaryDirectory(prefix="onegeo-document-policy-") as folder:
            root = Path(folder)
            config = root / "config"
            shutil.copytree(APP / "config", config)
            additions = {
                "source_capabilities.csv": "test_doc,supplemental_document,https://example.test/doc,PUBLIC_HTTPS,text/csv,NONE,NONE,directory,LIVE_APPROVED,2026-12-28,32768,250,20",
                "field_policies.csv": "test_doc,supplemental,ALLOW,ALLOW,ALLOW,ALLOW,ALLOW,2099-12-28,https://example.test/terms,test-doc,Synthetic",
                "supplemental_sources.csv": "test_doc,95,OFFICIAL_DIRECTORY,csv,TEST_ONLY,https://example.test/terms,Fixture",
            }
            for filename, addition in additions.items():
                with (config / filename).open("a", encoding="utf-8") as stream:
                    stream.write(addition + "\n")
            with (config / "supplemental_documents.csv").open("a", encoding="utf-8") as stream:
                for code in (403, 404, 429):
                    stream.write(f"doc-{code},test_doc,directory,https://example.test/doc,,{'0'*64},csv,249630,01,2026-01-01,2026-12-28,,\n")
            client = SimpleNamespace(config=config, fetch=Mock(side_effect=[
                SourceBlocked(f"Source read unavailable (HTTP status {code}).") for code in (403, 404, 429)]))
            report = pilot(root, config, "249630", "01", client=client)["source_report"]
            statuses = {row["document_id"]: row["status"] for row in report if row["document_id"]}
            self.assertEqual(statuses, {"doc-403": "ACCESS_DENIED", "doc-404": "SOURCE_NOT_FOUND",
                                        "doc-429": "SOURCE_RATE_LIMIT"})
            self.assertTrue(any(row["status"] == "PINNED_EXTRACT_ABSENT" for row in report))


class SearchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="onegeo-search-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / "config"
        shutil.copytree(APP / "config", self.config)

    def plan(self, *, categories=("EDUCATION",), boundary=FIXTURE):
        return build_plan(self.root, self.config, "249630", "01", profile="fast", categories=categories,
                          fixture_boundary=boundary, margin_m=10)

    def test_grid_polygon_hole_scope_and_provider_corners(self):
        scope = fixture_scope(FIXTURE, 10)
        self.assertFalse(scope.contains_point(86.9223, 25.2415, []))
        cells = scope.cells(250, 30)
        self.assertAlmostEqual(sum(scope.clipped(bounds).area for _, bounds in cells), scope.metric.area, places=5)
        for _, square in cells:
            circle = scope.request(square, "CIRCLE")
            self.assertGreater(circle["radius_m"], 176)
            self.assertTrue(box(*scope.request(square, "RECTANGLE")["metric_bounds"]).covers(box(*square)))
        for _, square in cells:
            children = scope.children(square)
            self.assertAlmostEqual(sum(scope.clipped(piece).area for _, piece in children),
                                   scope.clipped(square).area, places=5)
        self.assertEqual(max(len(scope.children(square)) for _, square in cells), 4)
        self.assertEqual(scope.children([0, 0, 50, 50]), [])

    def test_adaptive_search_resume_and_leaf_area_audit(self):
        with patch("search_run.Transport", side_effect=AssertionError("Fixture must never make network calls")):
            first = self.plan()
            self.assertEqual(first, self.plan())
            result = execute(self.root, self.config, first["plan_id"], offline=True)
            clock = self.root / "work" / "search_runs" / first["plan_id"] / "run-clock.json"
            atomic_json(clock, {"started_at": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()})
            replay = execute(self.root, self.config, first["plan_id"], offline=True)
        self.assertEqual(result, replay)
        self.assertEqual(result, status(self.root, self.config, first["plan_id"]))
        self.assertGreater(result["counts"]["CAPPED"], 0)
        self.assertGreater(result["task_total"], first["seed_tasks"])
        proofs = {row["source_id"]: row for row in result["coverage"]}
        self.assertEqual(proofs["fixture_rectangular"]["verified_area_ratio"], 1)
        self.assertIsNone(proofs["fixture_ranked"]["verified_area_ratio"])
        tasks = read_csv(Path(result["audit_bundle"]) / "tasks.csv")
        self.assertEqual(len({row["task_id"] for row in tasks}), result["task_total"])
        self.assertEqual(result["import_ready"], 0)

    def test_crash_before_and_after_atomic_commit_then_resume(self):
        first = self.plan()
        plan_id = first["plan_id"]
        target = self.root / "work" / "search_runs" / plan_id
        caller = ("from pathlib import Path; import os,sys; app=Path(sys.argv[1]); "
                  "sys.path.insert(0,str(app/'src/onegeo')); from geometry_runtime import enable_geometry; "
                  "enable_geometry(app,True,print); from search_run import execute; "
                  "execute(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],offline=True,"
                  "hook=lambda stage, task: os._exit(77) if stage==sys.argv[5] else None)")
        for stage in ("after_fetch", "after_commit"):
            result = subprocess.run([sys.executable, "-I", "-c", caller, str(APP), str(self.root), str(self.config),
                                     plan_id, stage], capture_output=True, timeout=35)
            self.assertEqual(result.returncode, 77, result.stderr.decode())
        previous = list((target / "results").glob("*/outcome.csv"))
        self.assertEqual(len(previous), 1)
        before = previous[0].read_bytes()
        recovered = execute(self.root, self.config, plan_id, offline=True)
        self.assertEqual(previous[0].read_bytes(), before)
        self.assertGreater(recovered["attempt_events"]["UNCERTAIN"], 0)
        self.assertEqual(recovered, execute(self.root, self.config, plan_id, offline=True))

    def test_budget_time_cutoff_race_and_pin_change(self):
        path = self.config / "search_profiles.json"
        settings = json.loads(path.read_text())
        settings["fast"]["requests"] = 1
        path.write_text(json.dumps(settings), encoding="utf-8")
        plan = self.plan()
        target = self.root / "work" / "search_runs" / plan["plan_id"]
        with ward_lock(target / ".search.lock"):
            with self.assertRaises(Busy):
                execute(self.root, self.config, plan["plan_id"], offline=True)
        result = execute(self.root, self.config, plan["plan_id"], offline=True)
        self.assertEqual(result["reserved_requests"], 1)
        self.assertGreater(result["counts"]["BUDGET_STOPPED"], 0)
        with path.open("a") as stream:
            stream.write("\n")
        with self.assertRaises(SourceBlocked):
            execute(self.root, self.config, plan["plan_id"], offline=True)
        newer = self.plan()
        new_target = self.root / "work" / "search_runs" / newer["plan_id"]
        new_target.mkdir(parents=True)
        write_json(new_target / "run-clock.json", {"started_at": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()})
        closed = execute(self.root, self.config, newer["plan_id"], offline=True)
        self.assertEqual(closed["stop_reason"], "TIME_STOPPED")
        self.assertGreater(closed["counts"]["TIME_STOPPED"], 0)

    def test_incomplete_cursor_and_count_are_not_verified_empty(self):
        scope = fixture_scope(FIXTURE, 0)
        task = {"square": "[]", "mode": "partition"}
        required = {"rows": [], "expected_ids": [], "declared_count": 0, "cursor_complete": True,
                    "cap": None, "ranked": False}
        self.assertEqual(reconcile(required, task, scope)[0], "EMPTY_VERIFIED")
        for data in ({**required, "cursor_complete": False}, {**required, "declared_count": 2},
                     {**required, "expected_ids": ["missing"]}):
            with self.assertRaises(InvalidData):
                reconcile(data, task, scope)

    def test_new_locality_variant_dedup_and_density_refinement(self):
        first = self.plan()
        plan, seed = load_plan(Path(first["bundle"]), self.config, check_current=True)
        scope = fixture_scope(FIXTURE, 10)
        task = next(row for row in seed if row["source_id"] == "fixture_rectangular")
        variant = {"value": "Fixture Lane", "language": "und"}
        selected, reason = refine(task, plan, scope, "SUCCEEDED", 1, [variant], set())
        self.assertEqual(reason, "LOCALITY")
        self.assertEqual(len(selected), 1)
        self.assertEqual(refine(task, plan, scope, "SUCCEEDED", 1, [variant], {selected[0]["task_id"]})[0], [])
        self.assertEqual(refine(selected[0], plan, scope, "SUCCEEDED", 1, [variant], set())[0], [])
        derived, cause = refine(task, plan, scope, "SUCCEEDED", 3, [], set())
        self.assertEqual(cause, "DENSITY")
        self.assertTrue(all(row["parent"] == task["task_id"] for row in derived))
