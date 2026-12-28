"""Skills with the same score are listed in one fixed order, so every computer shows the same list."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from carevolve import engine as rec  # noqa: E402


class TiedSkills(unittest.TestCase):
    def test_equal_scores_keep_the_order_of_the_skill_table(self):
        assets = rec.load_app_assets()
        ties = 0
        for career, info in assets["spec_info"].iterrows():
            table = rec.skill_gap(info.role, int(info.group), [], assets, n=10_000)
            for score, same in table.groupby("score", sort=False):
                with self.subTest(career=career, score=score):
                    self.assertEqual(same.col.tolist(), sorted(same.col))
                ties += len(same) > 1
        self.assertGreater(ties, 0)                      # or this test would prove nothing


if __name__ == "__main__":
    unittest.main()
