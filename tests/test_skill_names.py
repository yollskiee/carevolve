"""Recognisable skill names (carevolve/domain/skill_names.py; 15 Dec 2026, master prompt improvement 4).

One display mapping keyed by the skill IDs of the job data. Checks: every key is a real skill; no two of the 436
skills share a shown name; a tool appears in brackets only when the student's resume named it, never from the broad
skill alone; the formal (ESCO) name stays available; names never change a skill's ID, label or the model's inputs.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from carevolve import services as ah  # noqa: E402
from carevolve import engine as rec  # noqa: E402
from carevolve.domain import skill_names as sn  # noqa: E402

ASSETS = rec.load_app_assets()
FEATS = ASSETS["features"]
OFFERED = list(ah.skill_table(FEATS).label)


class Mapping(unittest.TestCase):
    def test_keys_are_skill_ids_of_the_job_data(self):
        ids = set(FEATS.skill)
        for table in (sn.NAMES, sn.TOOLS, sn.HINTS):
            self.assertEqual(sorted(set(table) - ids), [])
        for label, sid in sn.LABEL_IDS.items():
            self.assertIn(label, set(FEATS.label))
            self.assertEqual(FEATS.set_index("label").skill[label], sid)

    def test_every_label_maps_to_its_own_id(self):
        by_label = FEATS.set_index("label").skill
        for label in FEATS.label:
            self.assertEqual(sn.skill_id(label), by_label[label], label)

    def test_shown_names_are_unique(self):
        names = [sn.name(s).lower() for s in OFFERED]
        dupes = sorted({n for n in names if names.count(n) > 1})
        self.assertEqual(dupes, [])
        pickers = [ah.search_name(s).lower() for s in OFFERED]
        self.assertEqual(len(set(pickers)), len(pickers))

    def test_examples_from_the_brief(self):
        self.assertEqual(sn.name("use spreadsheets software"), "Spreadsheets")
        self.assertEqual(sn.name("use spreadsheets software", ["Excel"]), "Spreadsheets (Excel)")
        self.assertEqual(sn.name("tools for software configuration management"), "Version control")
        self.assertEqual(sn.name("tools for software configuration management", ["Git"]), "Version control (Git)")
        self.assertEqual(sn.name("business intelligence", ["Power BI", "Tableau"]), "Business intelligence (Power BI, Tableau)")
        self.assertEqual(sn.name("Python (computer programming)"), "Python")
        self.assertEqual(sn.name("work in teams"), "Teamwork")

    # "Word processing" is the general name of the skill: its first word is not the product Microsoft Word.
    GENERAL_WORDS = {("use word processing software", "Word")}

    def test_a_broad_skill_alone_never_names_a_product(self):
        for sid, tools in sn.TOOLS.items():
            label = next(lab for lab in FEATS.label if sn.skill_id(lab) == sid)
            self.assertEqual(sn.name(label), sn.name(label, ()))
            for tool in set(tools.values()):
                if (label, tool) in self.GENERAL_WORDS:
                    self.assertEqual(sn.name(label), "Word processing")
                    continue
                self.assertNotIn(tool.lower(), sn.name(label).lower(), label)

    def test_tools_come_only_from_the_resume_words(self):
        self.assertEqual(sn.tools_found("use spreadsheets software", ["Microsoft Excel"]), ["Excel"])
        self.assertEqual(sn.tools_found("use spreadsheets software", ["spreadsheets"]), [])
        self.assertEqual(sn.tools_found("business intelligence", ["Power BI", "Tableau", "power bi"]), ["Power BI", "Tableau"])
        self.assertEqual(sn.tools_found("tools for software configuration management", ["Git"]), ["Git"])
        self.assertEqual(sn.tools_found("SQL", ["SQL"]), [])

    def test_grouping_note(self):
        self.assertEqual(sn.grouping_note("business intelligence", ["Power BI", "Tableau"]),
                         "Power BI and Tableau both count as Business intelligence: the job ads name the skill, not the tool.")
        self.assertIsNone(sn.grouping_note("use spreadsheets software", ["Excel"]))

    def test_formal_name_kept(self):
        self.assertEqual(sn.formal("use spreadsheets software"), "Use spreadsheets software")
        self.assertTrue(sn.renamed("use spreadsheets software"))
        self.assertFalse(sn.renamed("SQL"))

    def test_picker_hints_help_search(self):
        self.assertEqual(sn.picker_name("use spreadsheets software"), "Spreadsheets (e.g. Excel)")
        self.assertEqual(sn.picker_name("use markup languages"), "Markup languages (e.g. HTML)")
        cat = {c["l"]: c for c in ah.studio_catalogue(ah.skill_table(FEATS), ASSETS)}
        self.assertIn("Excel", cat["use spreadsheets software"]["e"])
        self.assertEqual(cat["use spreadsheets software"]["f"], "Use spreadsheets software")

    def test_names_do_not_change_model_inputs(self):
        """The same labels give the same model columns, whatever their shown names."""
        by_label = dict(zip(FEATS.label, FEATS.col))
        for skills in ah.EXAMPLES.values():
            cols, unknown = rec.skill_columns(skills, FEATS)
            self.assertEqual(unknown, [])
            self.assertEqual(cols, sorted({by_label[s] for s in skills}))


if __name__ == "__main__":
    unittest.main()
