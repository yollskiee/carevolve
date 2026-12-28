"""Tests for the usability-test scoring (Phase 9 Step 6; the kit is kept for possible future work, not used in this
study). Run with the other tests:

    .venv/bin/python -m unittest discover -s tests

They use made-up answers written to a temporary folder: they check the arithmetic and the checks, they are not results.
"""
import io
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from carevolve.pipeline import usability as us  # noqa: E402

PACK = ROOT / "docs" / "usability" / "participant_pack.md"
GUIDE = ROOT / "docs" / "usability" / "researcher_guide.md"


def answers(rows):
    """Typed answers as the script reads them: every template column, every cell text, blanks empty."""
    return pd.DataFrame([{**{c: "" for c in us.COLUMNS}, **r} for r in rows]).astype(str)


def sus(code, values, **cells):
    return {"participant": code, **{q: str(v) for q, v in zip(us.SUS_ITEMS, values)}, **cells}


class SusScore(unittest.TestCase):
    def test_known_scores(self):
        t = answers([sus("P01", [3] * 10), sus("P02", [5, 1] * 5), sus("P03", [1, 5] * 5), sus("P04", [4, 2] * 5)])
        self.assertEqual(list(us.sus_scores(t)), [50.0, 100.0, 0.0, 75.0])   # neutral, best, worst, mixed

    def test_blank_answer(self):
        t = answers([sus("P01", [3] * 9 + [""])])
        with self.assertRaisesRegex(ValueError, "P01 sus10"):
            us.sus_scores(t)
        self.assertEqual(list(us.sus_scores(t, missing_as_centre=True)), [50.0])  # Brooke's centre point

    def test_answers_outside_the_codebook(self):
        cases = [(sus("P01", [3] * 9 + [6]), "sus10='6'"), (sus("P01", [3] * 10, t2="yes"), "t2='yes'"),
                 (sus("P01", [3] * 10, e6="card"), "e6='card'"), (sus("P01", [3] * 10, e1="7"), "e1='7'"),
                 (sus("P01", [3] * 10, t1_sec="1m30"), "t1_sec='1m30'")]
        for row, message in cases:
            with self.assertRaisesRegex(ValueError, re.escape(message)):
                us.check(answers([row]))
        with self.assertRaisesRegex(ValueError, "used twice"):
            us.check(answers([sus("P01", [3] * 10), sus("P01", [3] * 10)]))
        with self.assertRaisesRegex(ValueError, "columns missing"):
            us.check(answers([sus("P01", [3] * 10)]).drop(columns=["e9"]))


class Intervals(unittest.TestCase):
    def test_adjusted_wald(self):
        rate, low, high = us.adjusted_wald(7, 10)        # Sauro & Lewis (2005): about 39% to 90%
        self.assertAlmostEqual(rate, 0.7)
        self.assertAlmostEqual(low, 0.392, places=3)
        self.assertAlmostEqual(high, 0.897, places=3)
        self.assertEqual(us.adjusted_wald(10, 10)[2], 1.0)   # never above 100%
        self.assertTrue(all(pd.isna(x) for x in us.adjusted_wald(0, 0)))   # no students, no rate

    def test_acceptability(self):
        self.assertEqual([us.acceptability(s) for s in (49.9, 50, 69.9, 70, 100)],
                         ["not acceptable", "marginal", "marginal", "acceptable", "acceptable"])


FOUR = [  # made-up answers of four students, for the arithmetic only
    sus("P01", [4, 2] * 5, programme="CS", year="2", profile="own", n_skills="8", t1="S", t2="S", t3="H", t4="F", t5="S",
        t6="S", t1_sec="95", t2_sec="40", e1="4", e2="5", e3="4", e4="2", e5="3", e6="details", e7="yearly", e8="yes",
        e8_which="SQL", e9="5", liked="The charts"),
    sus("P02", [5, 1] * 5, programme="IS", year="3", profile="own", n_skills="7", t1="S", t2="H", t3="S", t4="S", t5="S",
        t6="S", t1_sec="120", e1="5", e2="4", e3="3", e4="4", e5="2", e6="details", e7="trend", e8="yes", e9="4",
        e3_unclear="Software & Data Specialist"),
    sus("P03", [3] * 10, programme="CS", year="1", profile="example", n_skills="7", t1="s", t2="S", t3="F", t4="",
        t5="H", t6="S", e1="3", e2="3", e3="4", e4="5", e5="4", e6="main", e7="monthly", e8="no", e9="2"),
    sus("P04", [4, 2] * 5, programme="Data science", year="2", profile="own", n_skills="9", t1="S", t2="S", t3="S",
        t4="S", t5="F", t6="H", e1="4", e2="4", e3="5", e4="2", e5="5", e6="not_needed", e7="yearly", e8="yes", e9="5",
        e8_which="MySQL and SQL", confusing="The More details part"),
]


class Results(unittest.TestCase):
    def setUp(self):
        self.r = us.summarise(answers(FOUR))

    def test_sus_summary(self):
        s = dict(zip(self.r["sus"].measure, self.r["sus"].value))
        self.assertEqual(list(self.r["students"].sus), [75.0, 100.0, 50.0, 75.0])
        self.assertEqual((s["students"], s["SUS mean"], s["SUS median"]), (4, 75.0, 75.0))
        self.assertEqual(s["students at or above 68 (%)"], 75.0)
        self.assertEqual(s["range of the mean (Bangor et al., 2008)"], "acceptable")
        self.assertEqual(s["students acceptable / marginal / not acceptable"], "3 / 1 / 0")
        self.assertAlmostEqual(s["SUS standard deviation"], 20.4, places=1)      # sd of 75, 100, 50, 75
        self.assertLess(s["SUS mean, 95% interval low"], 75)
        self.assertEqual(s["SUS mean, 95% interval high"], 100.0)                # 107.5 kept within the scale

    def test_tasks(self):
        t = self.r["tasks"].set_index("task")
        self.assertEqual(list(t.loc["t1", ["students", "done without help", "done with help", "not done"]]), [4, 4, 0, 0])
        self.assertEqual(list(t.loc["t4", ["students", "done without help", "not done"]]), [3, 2, 1])   # blank = not tried
        self.assertEqual(t.loc["t3", "done with or without help %"], 75.0)
        self.assertEqual((t.loc["t1", "median time (s)"], t.loc["t1", "timed"]), (107.5, 2))

    def test_ratings_and_choices(self):
        g = self.r["ratings"].set_index("question")
        self.assertEqual((g.loc["e4", "agree % (4 or 5)"], g.loc["e9", "agree % (4 or 5)"]), (50.0, 75.0))
        c = self.r["choices"].set_index(["question", "code"])
        self.assertEqual((c.loc[("e6", "details"), "students"], c.loc[("e8", "yes"), "%"]), (2, 75.0))

    def test_decision_rules(self):
        d = dict(zip(self.r["decisions"].question, self.r["decisions"].decision))
        self.assertEqual(d["e6"], "move the Malaysian job group under 'More details'")   # 2 details + 1 not needed > 4/2
        self.assertEqual(d["e7"], "keep the yearly chart and trend word")                # 1 of 4 monthly
        self.assertEqual(d["e4"], "keep the market labels")                              # 50% agree is not under 50%
        self.assertEqual(d["e9"], "keep the Luxembourg note as it is")                   # 75% agree is not under 75%
        self.assertEqual(d["e8"], "review the implied-skill rule in Phase 10")           # 3 said yes

    def test_comments(self):
        c = self.r["comments"]
        self.assertEqual(len(c), 5)
        self.assertIn(("P02", "Unclear career names", "Software & Data Specialist"), list(c.itertuples(index=False, name=None)))

    def test_files_and_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "responses.csv"
            answers(FOUR).to_csv(path, index=False)
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(us.main([str(path), "--out", tmp]), 0)
            self.assertIn("SUS: mean 75.0", out.getvalue())
            saved = sorted(p.name for p in Path(tmp).glob("09_usability_*.csv"))
            self.assertEqual(saved, sorted(f"09_usability_{k}.csv" for k in self.r))
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(us.main([str(Path(tmp) / "none.csv"), "--out", tmp]), 1)   # no answers yet
            self.assertIn("No answers yet", out.getvalue())


class KitInStep(unittest.TestCase):
    """The template, the questionnaire and the script must ask and expect the same things."""

    def test_template_columns(self):
        header = (ROOT / "data" / "usability" / "responses_template.csv").read_text().strip().split(",")
        self.assertEqual(header, us.COLUMNS)

    @unittest.skipUnless(PACK.exists(), "the usability kit's documents (future work) are kept outside the shared repo")
    def test_questionnaire_matches_the_script(self):
        pack = PACK.read_text()
        for statement in us.SUS_STATEMENTS:
            self.assertIn(statement, pack)
        for statement in us.RATINGS.values():
            self.assertIn(statement, pack)
        for question, options in us.CHOICES.values():
            self.assertIn(question, pack)
            for words in options.values():
                self.assertIn(words, pack)
        for code in [*us.RATINGS, *us.CHOICES]:
            self.assertIn(f"**{code.upper()}.**", pack)            # every extra question is numbered in the pack
        for task in us.TASKS:
            self.assertIn(f"**{task.upper()}.**", pack)

    @unittest.skipUnless(GUIDE.exists(), "the usability kit's documents (future work) are kept outside the shared repo")
    def test_guide_matches_the_script(self):
        guide = GUIDE.read_text()
        for rule in us.DECISION_RULES.values():                     # the rules as the script applies them
            self.assertIn(rule, guide)
        table = guide.split("| Column | From | Allowed values |")[1].split("\n\n")[0]
        names = set()
        for line in table.splitlines()[2:]:                         # the codebook covers every column, no more
            for part in line.split("|")[1].strip().split(", "):
                m = re.fullmatch(r"([a-z]+)(\d+)(_sec)? to [a-z]+(\d+)(?:_sec)?", part)
                names |= ({f"{m.group(1)}{i}{m.group(3) or ''}" for i in range(int(m.group(2)), int(m.group(4)) + 1)}
                          if m else {part})
        self.assertEqual(names, set(us.COLUMNS))


if __name__ == "__main__":
    unittest.main()
