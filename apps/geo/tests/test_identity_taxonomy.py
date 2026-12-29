import shutil
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))
from geometry_runtime import enable_geometry

enable_geometry(APP, True, print)

from entity_match import blocking, cluster, evaluate
from identity_input import FIELDS, licensed, normalize
from identity_recovery import recovery_rows
from identity_state import build, edit, folder, inspect, current
from location_evidence import evidence, plus_area, select_point
from locality_graph import assemble, commit_graph
from names import address_parts, normalize_name, variants
from shapely import box
from storage import InvalidData, read_csv, write_csv, write_json
from taxonomy_store import Rules, change, revision, validated


CONFIG = APP / "config"
BOUNDARY = box(86.915, 25.235, 86.945, 25.265)


def source(key, **changes):
    row = dict.fromkeys(FIELDS, "")
    row.update(observation_id=key, source_id=f"fixture_{key}", source_record_id=f"record-{key}",
               source_group=f"group-{key}", evidence=f"fixture-proof-{key}", observed_on="2026-12-18",
               name="Saffron Clinic", raw_types="clinic", feature_role="PLACE",
               address="14 Ash Lane, Test Colony", locality="Test Colony", lane="Ash Lane",
               coordinate_role="ESTABLISHMENT_PIN", longitude="86.9300", latitude="25.2500", accuracy_m="6",
               crs="EPSG:4326", identity_basis="NAMED_SOURCE", ward_declaration="01", visibility="PUBLIC")
    row.update(changes)
    return row


class TaxonomyTests(unittest.TestCase):
    def test_versioned_multilabel_role_unknown_and_ambiguous(self):
        data = validated(CONFIG)
        self.assertEqual(len(data["categories"]), 35)
        self.assertEqual(len(revision(data)), 64)
        taxonomy = Rules(data)
        decision = taxonomy.classify("approved_directory", ["library", "obscure kind"], "PLACE")
        self.assertEqual(decision["category"], "EDUCATION")
        self.assertEqual(len(decision["labels"]), 2)
        self.assertEqual(decision["unknown"], ["obscure kind"])
        self.assertEqual(decision["unmapped_keys"], ["UNMAPPED:approved_directory:obscure kind"])
        self.assertEqual(taxonomy.classify("approved_directory", ["clinic"], "ROAD")["ambiguous"], ["clinic"])
        data["mappings"].append({"source_id": "approved_directory", "raw_type": "clinic",
                                 "category": "PHARMACY", "subcategory": "", "priority": "1"})
        self.assertEqual(Rules(data).classify("approved_directory", ["clinic"], "PLACE")["category"], "UNKNOWN")

    def test_hindi_original_decimal_branches_address_and_variant_provenance(self):
        label = normalize_name("  शाखा １２ – मंदिर  ")
        self.assertEqual(label["original"], "  शाखा １２ – मंदिर  ")
        self.assertIn("12", label["comparison"])
        self.assertEqual(normalize_name("शाखा १२")["comparison"], normalize_name("शाखा 12")["comparison"])
        address = address_parts("District: Example; मोहल्ला: नगर; lane: East; PIN: ८१२००१; branch: ०२")
        self.assertEqual(address["postal_code"], "812001")
        self.assertEqual(address["branch"], "02")
        self.assertEqual(address_parts("14 East Lane")["district"], "")
        self.assertEqual(address_parts("lane: East; lane: West")["lineage"]["lane"], "AMBIGUOUS")
        aliases = [{"value": f"Observed name {index}", "kind": "OBSERVED", "evidence": "verified-doc"}
                   for index in range(30)]
        alternate = variants("शाखा १२ मंदिर", address, aliases, validated(CONFIG)["glossary"], key="fixture")
        self.assertEqual(len(alternate), 12)
        self.assertEqual([row["reason"] for row in alternate[:4]], ["EXACT", "LOCALITY", "ROAD", "TRANSLITERATION"])
        self.assertEqual(len({item["query_id"] for item in alternate}), 12)
        self.assertTrue(alternate[3]["search_only"])
        self.assertIn("12", alternate[3]["query"])


class IdentityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="onegeo-identity-tests-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.config = self.root / "config"
        shutil.copytree(CONFIG, self.config)
        self.shape = self.root / "fixture-boundary.geojson"
        write_json(self.shape, BOUNDARY.__geo_interface__)
        self.sequence = 0

    def build(self, rows):
        self.sequence += 1
        path = self.root / f"fixture-{self.sequence}.csv"
        write_csv(path, FIELDS, rows)
        result = build(self.root, self.config, "249630", "01", source=path, synthetic=True, boundary=self.shape)
        return result, current(folder(self.root, "249630", "01", True), self.config)[1]

    def process(self, rows):
        return normalize(rows, Rules(validated(self.config)), self.config, "01", BOUNDARY, synthetic=True)[0]

    def test_adversarial_benchmark_branch_bridge_and_colocated_tenants(self):
        inputs = [source("a", branch="01"), source("b"), source("c", branch="02"),
                  source("street", address="97 Birch Lane, Test Colony", lane="Birch Lane"),
                  source("tenant-a", name="Iris Clinic", feature_role="TENANT"),
                  source("tenant-b", name="Copper Clinic", feature_role="TENANT"),
                  source("alternate", name="Kite Academy", aliases="पतंग विद्यालय", raw_types="school",
                         address="43 Kite Road", locality="East", lane="Kite Road"),
                  source("hindi", name="पतंग विद्यालय", raw_types="school", address="43 Kite Road",
                         locality="East", lane="Kite Road")]
        result, tables = self.build(inputs)
        membership = {row["observation_id"]: row["entity_id"] for row in tables["members.csv"]}
        self.assertEqual(membership["a"], membership["b"])
        self.assertNotEqual(membership["a"], membership["c"])
        self.assertNotEqual(membership["a"], membership["street"])
        self.assertNotEqual(membership["tenant-a"], membership["tenant-b"])
        self.assertEqual(membership["alternate"], membership["hindi"])
        self.assertEqual(result["merged_memberships"], 2)
        pairs = {(row["left"], row["right"]): row for row in tables["decisions.csv"]}
        self.assertIn("DIFFERENT_BRANCHES", pairs["a", "c"]["contradictions"])
        self.assertEqual(pairs["b", "c"]["result"], "CLUSTER_GUARD")
        self.assertTrue(any("CONTRADICTORY_ADDRESS" in row["contradictions"] for row in pairs.values()))
        self.assertTrue(any(row["selected"] == "YES" for row in tables["point_candidates.csv"]
                            if row["entity_id"] == membership["hindi"]))

    def test_rejects_camera_anchor_inaccurate_swapped_wrong_scope_and_private(self):
        samples = [source("camera", coordinate_role="VIEWPORT"), source("lane", name="Willow Lane", raw_types="lane",
                       feature_role="ROAD", coordinate_role="SURVEY_ANCHOR", landmark="Fixture School"),
                   source("swap", longitude="25.25", latitude="86.93"),
                   source("ward", longitude="86.96"), source("bad", latitude="95"),
                   source("crs", crs="EPSG:3857"), source("low", accuracy_m="65"),
                   source("private", name="PRIVATE SENTINEL", visibility="PRIVATE")]
        result, tables = self.build(samples)
        status = {row["observation_id"]: row["status"] for row in tables["point_candidates.csv"]}
        self.assertEqual(status, {"bad": "OUT_OF_RANGE_OR_PLACEHOLDER", "camera": "REFERENCE_ROLE_ONLY",
                                  "crs": "CRS_UNVERIFIED", "lane": "REFERENCE_ROLE_ONLY", "low": "LOW_PRECISION",
                                  "swap": "AXIS_ORDER_SUSPECT", "ward": "WARD_CONFLICT"})
        self.assertEqual(result["rejected_inputs"], 1)
        self.assertNotIn("PRIVATE SENTINEL", str(tables))
        self.assertTrue(all(not row["latitude"] for row in tables["entities.csv"]))
        self.assertEqual(next(row for row in tables["address_links.csv"] if row["kind"] == "landmark")
                         ["coordinate_assignment"], "NO")

    def test_actual_candidates_remain_conflicting_without_averaging(self):
        normalized = self.process([source("one"), source("two", longitude="86.9301"),
                                   source("other", longitude="86.933")])
        point, status = select_point(list(normalized.values()))
        self.assertIsNone(point)
        self.assertEqual(status, "COORDINATE_CONFLICT")
        point, status = select_point([normalized["one"], normalized["two"]])
        self.assertIn(point["observation_id"], {"one", "two"})
        self.assertEqual(point["location"]["point"], (float(point["longitude"]), float(point["latitude"])))

    def test_full_plus_code_produces_area_only_in_trusted_scope(self):
        bounds = plus_area("8FVC9G8F+6X")
        self.assertEqual(tuple(round(value, 6) for value in bounds), (8.524875, 47.3655, 8.525, 47.365625))
        self.assertIsNone(plus_area("9G8F+6X"))
        row = source("code", identity_basis="PUBLISHED_CODE", plus_code="8FVC9G8F+6X", longitude="", latitude="")
        result = evidence(row, box(8.5, 47.3, 8.6, 47.4), "01", code_allowed=True)
        self.assertEqual(result["status"], "CODE_AREA_REFERENCE")
        self.assertIsNone(result["point"])
        self.assertEqual(evidence(row, BOUNDARY, "01", code_allowed=True)["status"], "PLUS_CODE_REVIEW")
        self.assertEqual(evidence(row, box(8.5, 47.3, 8.6, 47.4), "01")["status"], "PLUS_CODE_REVIEW")

    def test_reversible_split_merge_redirects_and_rollback(self):
        initial, tables = self.build([source("left"), source("right", longitude="86.93003")])
        stable = tables["entities.csv"][0]["entity_id"]
        args = dict(synthetic=True, actor="fixture reviewer", reason="Exercise audited grouping")
        split = edit(self.root, self.config, "249630", "01", **args, action="split", entity=stable,
                     selected=["right"], expected=initial["revision"])
        self.assertEqual(split["entities"], 2)
        _, state = current(folder(self.root, "249630", "01", True), self.config)
        other = next(row["entity_id"] for row in state["entities.csv"] if row["entity_id"] != stable)
        merged = edit(self.root, self.config, "249630", "01", **args, action="merge", entity=stable,
                      other=other, expected=split["revision"])
        self.assertEqual(merged["entities"], 1)
        _, state = current(folder(self.root, "249630", "01", True), self.config)
        redirect = state["redirects.csv"][0]
        self.assertEqual(redirect["entity_id"], stable)
        self.assertEqual(inspect(self.root, self.config, "249630", "01", synthetic=True,
                                 entity=redirect["archived_id"])["resolved_id"], redirect["entity_id"])
        rollback = edit(self.root, self.config, "249630", "01", **args, action="rollback", revision=split["revision"],
                        expected=merged["revision"])
        self.assertEqual(rollback["entities"], 2)
        self.assertEqual(rollback["observations"], 2)

    def test_taxonomy_review_legacy_csv_remap_and_rollback_keep_uuid(self):
        _, original = self.build([source("tax")])
        identity = original["entities.csv"][0]["entity_id"]
        initial = revision(validated(self.config))
        legacy = self.root / "legacy-maps.csv"
        write_csv(legacy, ("source_id", "raw_type", "category"),
                  [{"source_id": "approved_directory", "raw_type": "clinic", "category": "GENERAL_LANDMARK"}])
        result = change(self.root, self.config, actor="fixture reviewer", reason="Test legacy conversion",
                        expected=initial, incoming=legacy)
        _, remapped = self.build([source("tax")])
        self.assertEqual(remapped["entities.csv"][0]["entity_id"], identity)
        self.assertEqual(remapped["entities.csv"][0]["category"], "GENERAL_LANDMARK")
        change(self.root, self.config, actor="fixture reviewer", reason="Restore original mapping",
               expected=result["revision"], rollback=initial)
        _, restored = self.build([source("tax")])
        self.assertEqual((restored["entities.csv"][0]["entity_id"], restored["entities.csv"][0]["category"]),
                         (identity, "HEALTHCARE"))

    def test_lifecycle_refresh_requires_independent_evidence_and_keeps_old_point(self):
        original = [source("one"), source("two", longitude="86.9301")]
        _, first = self.build(original)
        identity = first["entities.csv"][0]["entity_id"]
        missed = {**original[0], "observation_id": "one-missed", "observed_on": "2026-12-19",
                  "lifecycle": "NOT_OBSERVED", "longitude": "", "latitude": ""}
        _, state = self.build([missed])
        self.assertEqual(state["entities.csv"][0]["lifecycle"], "NOT_OBSERVED")
        _, state = self.build([source("unrelated", name="Anise Library", raw_types="library", address="",
                                      locality="", lane="", longitude="", latitude="", coordinate_role="UNKNOWN")])
        self.assertEqual(next(row for row in state["entities.csv"] if row["entity_id"] == identity)["lifecycle"],
                         "NOT_OBSERVED")
        def update(item, key, when, status, lon):
            return {**item, "observation_id": key, "observed_on": when, "lifecycle": status, "longitude": lon,
                    "address": "74 Ash Lane, Test Colony"}
        moved = [update(original[0], "one-moved", "2026-12-22", "MOVED", "86.9330"),
                 update(original[1], "two-moved", "2026-12-22", "MOVED", "86.9331")]
        _, state = self.build(moved)
        self.assertEqual(len(state["entities.csv"]), 2)
        row = next(row for row in state["entities.csv"] if row["entity_id"] == identity)
        self.assertEqual((row["entity_id"], row["lifecycle"]), (identity, "MOVED"))
        self.assertEqual(len([point for point in state["point_candidates.csv"] if point["status"] == "HISTORICAL_POSITION"]), 3)
        self.assertIn(row["longitude"], {"86.933", "86.9331"})
        _, state = self.build([update(moved[0], "one-closed", "2026-12-25", "CLOSED", "86.9330")])
        self.assertEqual(next(row for row in state["entities.csv"] if row["entity_id"] == identity)["lifecycle"], "MOVED")
        _, state = self.build([update(moved[1], "two-closed", "2026-12-27", "CLOSED", "86.9331")])
        self.assertEqual(next(row for row in state["entities.csv"] if row["entity_id"] == identity)["lifecycle"], "CLOSED")
        temporary = [update(moved[0], "one-temporary", "2026-12-28", "TEMPORARILY_CLOSED", "86.9330"),
                     update(moved[1], "two-temporary", "2026-12-28", "TEMPORARILY_CLOSED", "86.9331")]
        _, state = self.build(temporary)
        self.assertEqual(next(row for row in state["entities.csv"] if row["entity_id"] == identity)["lifecycle"],
                         "TEMPORARILY_CLOSED")
        reopened = [update(moved[0], "one-reopened", "2026-12-29", "OPEN", "86.9330"),
                    update(moved[1], "two-reopened", "2026-12-29", "OPEN", "86.9331")]
        _, state = self.build(reopened)
        self.assertEqual(next(row for row in state["entities.csv"] if row["entity_id"] == identity)["lifecycle"], "OPEN")

    def test_recovery_deduplicates_variants_and_labels_self_evidence(self):
        result, tables = self.build([source("quiet", coordinate_role="UNKNOWN", longitude="", latitude="",
                                          aliases="Saffron Nursing Room")])
        row = tables["entities.csv"][0]
        records = self.process([source("quiet", coordinate_role="UNKNOWN", longitude="", latitude="",
                                       aliases="Saffron Nursing Room")])
        index = {"saffron clinic": {("fixture_quiet", "record-quiet", "p08-fixture-receipt")},
                 "saffron nursing room": {("approved_directory", "new", "p08-candidate-receipt")}}
        variants, stopped = recovery_rows([row], {row["entity_id"]: ["quiet"]}, records, [], index, "p08-plan", set())
        self.assertEqual(stopped, 0)
        self.assertLessEqual(len(variants), 12)
        self.assertIn("NO_NEW_EVIDENCE_SELF_MATCH", {item["status"] for item in variants})
        self.assertIn("LOCAL_MATCH_REQUIRES_IDENTITY_REVIEW", {item["status"] for item in variants})
        self.assertEqual(result["import_ready"], 0)

    def test_blocking_benchmark_avoids_global_pairs(self):
        rows = [source(f"unique{index}", name=f"Identifier{index}", address="", locality="", lane="",
                       longitude="", latitude="", coordinate_role="UNKNOWN") for index in range(1500)]
        records = self.process(rows + [source("control1"), source("control2")])
        pairs, _ = blocking(records)
        self.assertEqual(pairs, [("control1", "control2")])
        self.assertLess(len(pairs), 1502 * 1501 // 2)

    def test_licensed_graph_line_is_kept_separate_from_business_pins(self):
        scope = [86.915, 25.235, 86.945, 25.265]
        item = {"source_id": "osm_eastern_zone", "record_id": "way-1", "kind": "river",
                "name": "Test Channel", "source_url": "https://www.openstreetmap.org/way/1",
                "declared_ward": "01", "observed_on": "2026-12-18", "attribution": "Synthetic",
                "geometry": {"type": "LineString", "coordinates": [[86.925,25.245],[86.926,25.246]]}}
        graph = assemble([item], ulb="249630", ward="01", extent=scope)
        proof = {"policies": [["osm_eastern_zone", "named_features"]], "scope": {"bbox": scope},
                 "ulb": "249630", "ward": "01", "coverage": []}
        package = commit_graph(self.root, self.config, graph, proof)
        bundle = Path(package["bundle"])
        rows, checksum = licensed(bundle, self.config, "249630", "01")
        self.assertEqual(len(checksum), 64)
        self.assertEqual((rows[0]["feature_role"], rows[0]["longitude"]), ("WATERWAY", ""))
        with self.assertRaises(InvalidData):
            licensed(bundle, self.config, "249630", "02")
        report = build(self.root, self.config, "249630", "01", source=[bundle])
        self.assertEqual(report["point_status"], {"NON_POINT_FEATURE": 1})
        self.assertEqual(report["recovery"], {})
