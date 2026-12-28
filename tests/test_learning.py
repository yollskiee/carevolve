"""Learning suggestions (carevolve/services/learning.py, carevolve/services/learning_suggestions.json; 15 Dec 2026, master prompt improvement 6).

A small local file that can be edited: one beginner activity per skill, and a link only where its address and
content were checked by hand (with the date). Checks: keys are real skill IDs, every entry has an activity, every link
is https with a title and a check date, the common skills of the brief have one, the example of the brief is used for
statistics, other skills get a general practice task (never a made-up link), and the app never fetches a link.
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from carevolve.services import learning  # noqa: E402
from carevolve import engine as rec  # noqa: E402

DATA = json.loads(learning.PATH.read_text(encoding="utf-8"))
IDS = set(rec.load_app_assets()["features"].skill)
# the sites whose pages were opened and checked on 15 Dec 2026 (status 200 and a matching title)
CHECKED_HOSTS = {"sqlbolt.com", "docs.python.org", "www.learnfree.org", "www.openintro.org", "git-scm.com",
                 "developer.mozilla.org", "dev.java", "ubuntu.com", "developers.google.com", "r4ds.hadley.nz",
                 "www.postgresql.org", "scrumguides.org", "docs.ansible.com", "angular.dev", "learn.microsoft.com"}


class SuggestionFile(unittest.TestCase):
    def test_keys_are_skill_ids(self):
        self.assertEqual(sorted(set(DATA["skills"]) - IDS), [])

    def test_every_entry_has_a_short_activity(self):
        for sid, entry in DATA["skills"].items():
            self.assertTrue(entry["activity"].endswith("."), sid)
            self.assertLess(len(entry["activity"].split()), 40, sid)

    def test_links_are_checked_and_https(self):
        for sid, entry in DATA["skills"].items():
            link = entry.get("link")
            if link is None:
                continue
            self.assertEqual(set(link), {"title", "url", "checked"}, sid)
            self.assertRegex(link["url"], r"^https://[^\s]+$")
            self.assertIn(re.match(r"https://([^/]+)", link["url"]).group(1), CHECKED_HOSTS, sid)
            self.assertRegex(link["checked"], r"^\d{4}-\d{2}-\d{2}$")

    def test_common_skills_of_the_brief_have_a_link(self):
        for sid in ("SQL", "Python (computer programming)", "use spreadsheets software", "statistics"):
            self.assertIsNotNone(DATA["skills"][sid].get("link"), sid)

    def test_statistics_uses_the_example_of_the_brief(self):
        s = learning.suggestion("statistics", "Business Data Analyst")
        self.assertEqual(s["activity"], "Compare the mean and median of monthly sales. Explain which one better "
                                        "represents a typical month.")
        self.assertTrue(s["curated"])

    def test_other_skills_get_a_practice_task_and_no_link(self):
        s = learning.suggestion("Cisco", "Telecom Network Engineer")
        self.assertFalse(s["curated"])
        self.assertIsNone(s["link"])
        self.assertIn("Telecom Network Engineer job ads that mention Cisco", s["activity"])

    def test_labels_with_another_id_are_found(self):
        self.assertEqual(learning.suggestion("C++")["curated"], "C\\+\\+" in DATA["skills"])

    def test_nothing_is_fetched(self):
        code = (ROOT / "carevolve" / "services" / "learning.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^\s*(import|from)\s+(requests|urllib|http|socket)\b", code, re.M))


if __name__ == "__main__":
    unittest.main()
