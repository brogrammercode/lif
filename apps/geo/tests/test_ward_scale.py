import shutil
import sys
import tempfile
import threading
import unittest
from argparse import Namespace
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry

enable_geometry(APP, True, print)

from cohort import reconcile
from distribution import package, register_regional, verify_package
from fleet import create, plan, run, verify_summary, wards
from shapely import box
from storage import InvalidData, digest, managed_root, read_csv, ward_lock, write_csv


class ScaleTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory(prefix="g-fleet-")
        self.addCleanup(sandbox.cleanup)
        self.root = managed_root(Path(sandbox.name))

    def options(self, **values):
        return Namespace(**({"ulb": "249630", "wards": "01-03", "fixture": True, "selection": None,
                             "profile": "standard", "workers": 2, "max_seconds": 60, "max_storage_mib": 16,
                             "refresh_batch": None} | values))

    def test_ranges_and_duplicate_padding(self):
        self.assertEqual(wards("01-03,07,09-10"), ["01", "02", "03", "07", "09", "10"])
        for invalid in ("03-01", "01,all", "1-101", "1,../02", "01-003"):
            with self.subTest(invalid=invalid), self.assertRaises(InvalidData):
                wards(invalid)
        with self.assertRaises(InvalidData):
            plan(self.root, APP / "config", self.options(wards="01,1"), {})

    def test_partial_resume_and_refresh_preserve_committed_member(self):
        contract = plan(self.root, APP / "config", self.options(), {})
        batch = create(self.root, contract)
        busy = self.root / "work/249630/01/.batch-ward.lock"
        with ward_lock(busy):
            first = run(self.root, APP, batch, engine={})
        self.assertEqual(first["counts"], {"BUSY": 1, "FIXTURE_COMPLETE": 1, "CAPPED": 1})
        recovered = run(self.root, APP, batch, engine={})
        self.assertEqual(recovered["counts"], {"FIXTURE_COMPLETE": 2, "CAPPED": 1})
        self.assertEqual(recovered["recovered"], 1)
        self.assertEqual(recovered["results"][1], first["results"][1])
        self.assertEqual(verify_summary(Path(recovered["bundle"]), self.root)["provider_request_cap"], 0)
        refresh = create(self.root, plan(self.root, APP / "config", self.options(refresh_batch=batch), {}))
        with ward_lock(busy):
            updated = run(self.root, APP, refresh, engine={})
        self.assertEqual(updated["results"][0]["previous_bundle"], recovered["results"][0]["bundle"])
        changes = read_csv(Path(updated["bundle"]) / "refresh_changes.csv")
        self.assertIn("PREVIOUS_EVIDENCE_RETAINED", {item["change"] for item in changes})

    def test_two_workers_reach_distinct_scopes_and_finish(self):
        batch = create(self.root, plan(self.root, APP / "config", self.options(wards="01-02"), {}))
        barrier = threading.Barrier(2, timeout=5)
        from fleet import worker

        def observed_worker(*args):
            barrier.wait()
            return worker(*args)
        result = run(self.root, APP, batch, engine={}, run_ward=observed_worker)
        self.assertEqual(result["counts"], {"FIXTURE_COMPLETE": 2})
        self.assertGreater(result["elapsed_member_ms"], 0)

    def test_border_overlap_ownership_and_moved_conflict(self):
        def row(key, x, identity="approved:shop-1"):
            return {"poi_id": key, "longitude": str(x), "latitude": "25.2500", "source_id": identity,
                    "name": "Example Shop", "import_ready": "YES"}

        def evidence(state, life="OPEN"):
            return {"ward_topology": state, "ward_status": state, "lifecycle": life}

        east, west = "249630-02", "249630-01"
        scope = {west: box(86.92, 25.24, 86.93, 25.26), east: box(86.93, 25.24, 86.94, 25.26)}
        left = (west, row("west-id", 86.9301), evidence("OUTSIDE"))
        right = (east, row("east-id", 86.9301), evidence("INSIDE"))
        reviews, redirects, ready = reconcile([left, right], scope, official=True)
        self.assertEqual(reviews[0]["selected_scope"], east)
        self.assertEqual(redirects[0]["entity_id"], "west-id")
        self.assertEqual([item["poi_id"] for item in ready], ["east-id"])
        overlap = scope | {west: box(86.92, 25.24, 86.931, 25.26)}
        reports, _, ready = reconcile([left, right], overlap, official=True)
        self.assertEqual(reports[0]["reason"], "OVERLAP_OR_MULTIPLE_OWNERS")
        self.assertEqual(ready, [])
        report, _, ready = reconcile([left, (east, row("other", 86.9301, "other:shop"), evidence("INSIDE"))],
                                     scope, official=True)
        self.assertEqual({item["reason"] for item in report}, {"NEAR_SAME_NAME_DIFFERENT_SOURCE"})
        self.assertEqual(ready, [])
        report, _, ready = reconcile([left, (east, row("east-id", 86.9301), evidence("INSIDE", "CLOSED"))],
                                     scope, official=True)
        self.assertEqual(report[0]["reason"], "CONFLICTING_LIFECYCLE")
        self.assertEqual(ready, [])

    def test_regional_snapshot_reuse_and_team_package_tamper(self):
        artifact = self.root / "fixture.pbf"
        artifact.write_bytes(b"synthetic packaging bytes")
        config = self.root / "config"
        shutil.copytree(APP / "config", config)
        registry = config / "discovery_inputs.csv"
        registered = read_csv(registry)
        rows = [dict(item, sha256=digest(artifact)) for item in registered]
        registry.unlink()
        write_csv(registry, tuple(rows[0]), rows)
        first = register_regional(self.root, config, "osm_eastern_zone", "named_features", digest(artifact), artifact)
        second = register_regional(self.root, config, "osm_eastern_zone", "named_features", digest(artifact), artifact)
        self.assertEqual(first["file"], second["file"])
        self.assertEqual(second["outcome"], "REGIONAL_SNAPSHOT_REUSED")
        kit = package(self.root, APP, {"test": "p18"})
        transferred = self.root / "delivery" / "OneGeo"
        shutil.copytree(kit["bundle"], transferred)
        self.assertEqual(verify_package(transferred)["outcome"], "TEAM_KIT_VERIFIED")
        (transferred / "README.md").write_text("changed", encoding="utf-8")
        with self.assertRaises(InvalidData):
            verify_package(transferred)
