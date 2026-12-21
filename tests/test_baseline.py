"""Regression against the baseline saved before the 15 Dec 2026 improvements (master prompt).

tests/fixtures/baseline_outputs.json was written once, before any screen changed (tests/baseline_outputs.py). These
tests work the same records out again with today's code and compare them field by field: the skills the resume
import finds (and why some are left unticked), the skill IDs, the top 3 careers with roles, groups, role fits and SHAP
reasons, their 2027 projections, the skills implied, both gap lists of all 17 careers with their scores and ties, and
the jobs beyond IT. The improvements change words and layout only, so every value must be identical.
Run: .venv/bin/python -m unittest tests.test_baseline (or with the system Python 3.9).
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import baseline_outputs as bo  # noqa: E402

SAVED = json.loads((ROOT / "tests" / "fixtures" / "baseline_outputs.json").read_text(encoding="utf-8"))


class SameResultsAsBaseline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.now = json.loads(json.dumps(bo.build(), ensure_ascii=False))     # the same JSON types as the saved file

    def test_fictional_resume_finds_the_same_skills(self):
        self.assertEqual(self.now["fictional_resume"], SAVED["fictional_resume"])
        self.assertEqual(self.now["fictional_resume_found"], SAVED["fictional_resume_found"])
        found = {s["label"]: (s["status"], s["reason"]) for s in SAVED["fictional_resume_found"]["suggestions"]}
        # the negated skills ("I have no experience with AWS or Kubernetes") stay unticked
        self.assertEqual(found["cloud technologies"][1], "not_used")
        self.assertEqual(found["manage ICT virtualisation environments"][1], "not_used")
        self.assertEqual(len(SAVED["fictional_resume_found"]["ticked"]), 7)

    def test_every_profile_is_unchanged(self):
        self.assertEqual(sorted(self.now["profiles"]), sorted(SAVED["profiles"]))
        for name, saved in SAVED["profiles"].items():
            now = self.now["profiles"][name]
            for field in ("skills", "ids", "added", "careers", "career_ties", "top_gaps", "other_jobs"):
                with self.subTest(profile=name, field=field):
                    self.assertEqual(now[field], saved[field])

    def test_all_gap_lists_and_ties_are_unchanged(self):
        n = 0
        for name, saved in SAVED["profiles"].items():
            for career, kinds in saved["all_gaps"].items():
                for kind, record in kinds.items():
                    with self.subTest(profile=name, career=career, kind=kind):
                        self.assertEqual(self.now["profiles"][name]["all_gaps"][career][kind], record)
                    n += 1
        self.assertEqual(n, 7 * 17 * 2)

    def test_fictional_resume_careers(self):
        """The observations the brief asks to investigate, as the engine gives them (not hard-coded in the app)."""
        careers = SAVED["profiles"]["Fictional resume (ticked skills)"]["careers"]
        self.assertEqual((careers[0]["career"], careers[0]["role"]), ("Business Data Analyst", "Software Developer"))
        self.assertEqual(round(careers[0]["probability"]), 90)
        self.assertAlmostEqual(careers[0]["projection_2027"]["outlook"], 1.54, places=2)
        gaps = SAVED["profiles"]["Fictional resume (ticked skills)"]["all_gaps"]["Business Data Analyst"]
        self.assertIn("statistics", [it["label"] for it in gaps["technical & business"]["items"]])


if __name__ == "__main__":
    unittest.main()
