import sys
import unittest
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "src" / "onegeo"))

from geometry_runtime import enable_geometry

enable_geometry(APP, True, lambda _: None)

from resolution import proposals


class ResolutionTests(unittest.TestCase):
    fixture = APP / "tests" / "fixtures" / "resolution.csv"

    def test_nearby_names_are_review_only_and_anchor_is_excluded(self):
        review = proposals(self.fixture)
        pairs = {(row["left"], row["right"]): row["reason"] for row in review["proposals"]}
        self.assertEqual(pairs, {
            ("alpha", "epsilon"): "SOURCE_ID_CONFLICT",
            ("alpha", "gamma"): "SAME_NAME_NEARBY_REVIEW",
            ("beta", "gamma"): "SAME_NAME_NEARBY_REVIEW",
        })
        self.assertEqual(review["automatic_merges"], 0)
        self.assertEqual(proposals(self.fixture), review)


if __name__ == "__main__":
    unittest.main(verbosity=2)
