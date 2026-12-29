import sys
import tempfile
import unittest
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))

from storage import InvalidData, write_csv
from taxonomy import FIELDS, classify, load_taxonomy, search_key


class TaxonomyTests(unittest.TestCase):
    path = APP / "config" / "taxonomy.csv"

    def test_baseline_and_exact_hindi_mapping(self):
        rows, _ = load_taxonomy(self.path)
        self.assertEqual(len(rows), 35)
        self.assertEqual(classify(self.path, "विद्यालय")["category"], "EDUCATION")
        self.assertEqual(classify(self.path, "ＰＯＬＩＣＥ－ＳＴＡＴＩＯＮ")["category"], "PUBLIC_SAFETY")
        self.assertNotEqual(search_key("दवा"), search_key("दव"))

    def test_unknown_input_is_preserved_without_fuzzy_guess(self):
        raw = "  School of thought  "
        result = classify(self.path, raw)
        self.assertEqual(result["source_type"], raw)
        self.assertEqual(result["category"], "UNKNOWN")
        self.assertEqual(result["mapping_status"], "UNMAPPED")

    def test_alias_collision_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "taxonomy.csv"
            write_csv(path, FIELDS, [
                {"category": "A", "english_alias": "a-place", "hindi_alias": "क"},
                {"category": "B", "english_alias": "A PLACE", "hindi_alias": "ख"},
            ])
            with self.assertRaises(InvalidData):
                load_taxonomy(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
