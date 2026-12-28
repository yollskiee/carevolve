"""The changes from docs/UI_REVIEW.md (26 December 2026)."""
import re
import unittest

from test_app import ROOT, assert_clean, start

APP_DIR = ROOT / "app"

GAPS, CAREERS, ABOUT = "screens/my_skill_gaps.py", "screens/my_careers.py", "screens/about.py"


def screen(path):
    at = start(example="data")
    at.switch_page(path).run()
    assert_clean(unittest.TestCase(), at)
    return at


def html(at):
    return " ".join(e.proto.body for e in at.get("html"))


class Findings(unittest.TestCase):
    def test_1_the_percentage_is_read_with_its_role_before_the_career(self):
        cards = re.findall(r'<article class="cv-rank.*?</article>', html(screen(CAREERS)), re.S)
        self.assertEqual(len(cards), 3)
        for card in cards:
            self.assertLess(card.index("cv-fitline"), card.index("<h3>"))
            self.assertIn("Closest career in this role", card)

    def test_2_captions_are_not_faded(self):
        css = (APP_DIR / "assets" / "theme.css").read_text()
        self.assertRegex(css, r'\[data-testid="stCaptionContainer"\][^{]*\{[^}]*opacity: 1')

    def test_3_the_two_comparisons_are_one_closed_section(self):
        at = screen(CAREERS)
        labels = [e.label for e in at.expander]
        self.assertEqual([x for x in labels if x.startswith("Compare")], ["Compare your skills across the three careers"])
        self.assertNotIn("Compare one skill across your top 3", html(at))

    def test_4_one_sentence_instead_of_four_tiles(self):
        page = html(screen(GAPS))
        self.assertNotIn("cv-gap-stats", page)
        self.assertRegex(page, r"<b>15</b> skills to learn, <b>7</b> of them growing in demand")

    def test_7_student_information_comes_before_the_research_results(self):
        heads = [h.value for h in screen(ABOUT).subheader]
        self.assertLess(heads.index("Privacy"), heads.index("Model performance"))
        self.assertLess(heads.index("Limitations"), heads.index("Model performance"))

    def test_8_jobs_beyond_it_is_not_in_the_main_menu(self):
        home = (APP_DIR / "Home.py").read_text()
        self.assertRegex(home, r'other_jobs\.py[^\n]*\n?[^\n]*visibility="hidden"')


class HomeWelcome(unittest.TestCase):
    def test_the_headline_is_light_on_the_dark_welcome(self):
        """Removing the film once took the headline's own colour with it: dark green on dark green (26 Dec 2026)."""
        css = (APP_DIR / "assets" / "theme.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.cv-hero-copy h1 \{[^}]*color: var\(--h-text\) !important")


if __name__ == "__main__":
    unittest.main()
