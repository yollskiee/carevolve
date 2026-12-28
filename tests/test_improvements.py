"""Focused tests for the master prompt's improvements (15 Dec 2026), on the screens (AppTest) and on the helpers.

1 forecast wording, 2 career results (career, role fit and 2027 projection kept apart, the comparison, no "close call"),
4 one display name per skill, 5 the resume flow, 6 the learning plan (first three priorities, ties, learning
suggestions, "Practice task done"). The career report (3) is tested in tests/test_report.py, and the research results
are compared with the saved baseline in tests/test_baseline.py: none of these changes may alter them.

Run from the project folder: .venv/bin/python -m unittest tests.test_improvements -v
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "app"))

import resume_fixtures as fx  # noqa: E402
from carevolve.services import learning  # noqa: E402
from carevolve.domain import skill_names as sn  # noqa: E402
from test_app import (ASSETS, ah, assert_clean, career_cards_shown, home, html_bodies, rec,  # noqa: E402
                      start)
from test_resume import (ABOUT, CAREERS, GAPS, JOBS, add_button, boxes, needs_pdf, paste,  # noqa: E402
                         upload)

FICTIONAL = "\n".join(fx.FICTIONAL)
FICTIONAL_FILES = fx.fictional_samples()
# The brief's fictional resume: the skills it names are ticked, and "no experience with AWS or Kubernetes" is not.
FICTIONAL_TICKED = {"Python (computer programming)", "SQL", "use spreadsheets software", "business intelligence",
                    "MySQL", "tools for software configuration management", "JavaScript"}
FICTIONAL_NOT_USED = {"cloud technologies", "manage ICT virtualisation environments"}
# The same seven skills in the order the import adds them (as the resume names them)
FICTIONAL_SKILLS = ["Python (computer programming)", "SQL", "use spreadsheets software", "business intelligence",
                    "MySQL", "tools for software configuration management", "JavaScript"]
DATA = ah.EXAMPLES["Data science student"]
NETWORK = ah.EXAMPLES["Network (netcentric) student"]
THEME = (ROOT / "app" / "assets" / "theme.css").read_text(encoding="utf-8")


def go(at, page):
    return at.switch_page(page).run()


def with_skills(skills, page):
    at = home()
    at.session_state["skills"] = list(skills)
    return go(at, page)


def resume_pane(at):
    """My skills, switched to "Upload resume" (as a student does before pasting or uploading)."""
    return at.radio(key="skills_mode").set_value("Upload resume").run()


def imported(at):
    """Paste the fictional resume, keep the review as it is and add the skills."""
    paste(resume_pane(at), FICTIONAL)
    review = boxes(at)
    add_button(at).click().run()
    return at, review


def buttons(at, label):
    return [b.key for b in at.button if b.label == label]


def markdown(at):
    return [m.value for m in at.markdown]


def captions(at):
    return [c.value for c in at.caption]


def styles(at):
    return " ".join(b for b in html_bodies(at) if "<style" in b)


# ---------------------------------------------------------------- 5 the resume flow
class ResumeFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at, cls.review = imported(start())

    def test_review_ticks_the_skills_named_and_not_the_negated_ones(self):
        self.assertEqual({lab for lab, ticked in self.review.items() if ticked}, FICTIONAL_TICKED)
        for label in FICTIONAL_NOT_USED:
            self.assertIs(self.review.get(label), False, label)       # shown, not ticked ("You have not used these")
        self.assertEqual(set(self.at.session_state["skills"]), FICTIONAL_TICKED)

    def test_one_short_success_message_and_no_toast(self):
        self.assertEqual([s.value for s in self.at.success],
                         ["Added 7 skills from your resume. You now have **7 skills**, enough to see your careers."])
        self.assertEqual([t.value for t in self.at.toast], [])
        assert_clean(self, self.at)

    def test_upload_box_folds_away_with_change_resume(self):
        at = self.at
        self.assertEqual(len(at.get("file_uploader")), 0)
        self.assertEqual([t.key for t in at.text_area if t.key and t.key.startswith("resume_text_")], [])
        self.assertEqual(buttons(at, "Change resume"), ["resume_change"])
        before = list(at.session_state["skills"])
        at, _ = imported(start())
        at.button(key="resume_change").click().run()
        self.assertEqual(len(at.get("file_uploader")), 1)
        self.assertEqual(at.session_state["skills"], before)           # the skills stay as they are
        self.assertEqual([s.value for s in at.success], [])            # the message has done its job
        self.assertEqual(buttons(at, "Change resume"), [])

    def test_one_see_my_careers_per_screen_size(self):
        # Two buttons are drawn: the profile panel's (to_careers) and the one under the message (resume_to_careers).
        # theme.css hides the message's button on a wide screen, and the page hides the panel's on a phone, where
        # the panel is far down the page. The browser check counts the visible ones at 1366x768 and 390x844.
        self.assertEqual(sorted(buttons(self.at, "See my careers")), ["resume_to_careers", "to_careers"])
        self.assertIn("@container cv-main (min-width: 761px) { .st-key-resume_to_careers { display: none !important; } }",
                      THEME)
        self.assertIn('@container cv-main (max-width: 760px) { [data-testid="stMain"]:has(.st-key-resume_to_careers) '
                      '.st-key-to_careers { display: none !important; } }', styles(self.at))

    def test_below_the_threshold_says_how_many_more(self):
        at = start()
        paste(resume_pane(at), "Skills: Python and SQL.")
        add_button(at).click().run()
        self.assertEqual([s.value for s in at.success],
                         ["Added 2 skills from your resume. You have **2 skills**: choose **4 more** to see your careers."])
        self.assertEqual(buttons(at, "See my careers"), ["to_careers"])
        self.assertTrue(at.button(key="to_careers").disabled)

    def test_cancel_keeps_the_profile(self):
        at = with_skills(DATA, "screens/my_skills.py")
        paste(resume_pane(at), FICTIONAL)
        at.button(key="resume_cancel").click().run()
        self.assertEqual(at.session_state["skills"], DATA)

    def test_profile_names_the_tools_the_resume_named(self):
        at = go(imported(start())[0], CAREERS)
        profile = " ".join(captions(at))
        for words in ("Spreadsheets (Excel)", "Business intelligence (Power BI, Tableau)", "Version control (Git)",
                      "Python", "MySQL"):
            self.assertIn(words, profile)
        by_hand = with_skills(FICTIONAL_SKILLS, CAREERS)
        mine = " ".join(captions(by_hand))
        self.assertIn("Spreadsheets · Business intelligence · MySQL · Version control", mine)
        self.assertNotIn("Excel", mine)                                # only when the student's resume named it


class FictionalFiles(unittest.TestCase):
    """The same fictional resume as a Word file and as a text-based PDF gives the same review as the pasted text."""

    def review(self, name):
        at = upload(resume_pane(start()), name, FICTIONAL_FILES[name])
        assert_clean(self, at)
        return boxes(at)

    def check(self, review):
        self.assertEqual({lab for lab, ticked in review.items() if ticked}, FICTIONAL_TICKED)
        for label in FICTIONAL_NOT_USED:
            self.assertIs(review.get(label), False, label)

    def test_docx(self):
        self.check(self.review("fictional_resume.docx"))

    @needs_pdf
    def test_pdf(self):
        self.check(self.review("fictional_resume.pdf"))

    def test_fixtures_on_disk_are_the_same_files(self):
        for name, data in FICTIONAL_FILES.items():
            self.assertEqual((ROOT / "tests" / "fixtures" / "resumes" / name).read_bytes(), data, name)


class Errors(unittest.TestCase):
    def test_invalid_upload_keeps_the_profile_and_says_what_to_do(self):
        at = resume_pane(with_skills(DATA, "screens/my_skills.py"))
        upload(at, "old_format_resume.doc", (ROOT / "tests" / "fixtures" / "resumes" / "old_format_resume.doc").read_bytes())
        self.assertEqual([w.value for w in at.warning],
                         ["This looks like an older Word file (.doc) or one with a password. Save it as .docx without a "
                          "password, or paste your skills below. Your skills have not changed."])
        self.assertEqual(at.session_state["skills"], DATA)
        self.assertEqual(len(at.get("file_uploader")), 1)              # ready for another try

    def test_every_message_says_what_to_do(self):
        from resume_card import ERRORS
        for kind, text in ERRORS.items():
            self.assertRegex(text, r"\b(Choose|Save|Upload|paste|Paste|select)\b", kind)


# ---------------------------------------------------------------- 2 career results
class CareerResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at = with_skills(FICTIONAL_SKILLS, CAREERS)
        cls.html = " ".join(html_bodies(cls.at))
        cls.result = rec.recommend(FICTIONAL_SKILLS, ASSETS)

    def test_career_role_and_score_are_apart(self):
        self.assertEqual(career_cards_shown(self.at),
                         [(1, "Business Data Analyst", "Software Developer", "90%"),
                          (2, "Software & Data Specialist", "IT Support and Expertise", "4%"),
                          (3, "IT Consultant / Business Analyst", None, "2%")])
        self.assertIn('<h3>Business Data Analyst</h3>', self.html)
        self.assertIn('<span class="role">Software Developer role</span>', self.html)
        self.assertIn('<span class="score"><b>90%</b> fit</span>', self.html)
        self.assertIn("2027 projection · 1.5% of Luxembourg IT ads", self.html)

    def test_fit_explanation_matches_the_score(self):
        # The score is the role model's probability for the broad role (the career is the closest group in it)
        top = self.result["careers"].iloc[0]
        self.assertEqual((top["career"], top["role"], round(top["probability %"])), ("Business Data Analyst",
                                                                                     "Software Developer", 90))
        self.assertIn("What does 90% fit mean?", self.html)
        # "A model estimate:" first since 17 Dec 2026 (final improvement 2)
        self.assertIn("A model estimate: out of 100 job ads with skills like yours, about 90 were for the Software "
                      "Developer role. It shows how strongly your skills point to this broad role rather than the other 6 "
                      "IT roles. It does not predict your chance of being hired.", self.html)
        self.assertIn("skills like yours, fewer than 1 was for the IT Manager role.", ah.fit_meaning("IT Manager", 0.4))
        self.assertIn("skills like yours, about 1 was for the IT Manager role.", ah.fit_meaning("IT Manager", 1.2))

    def test_no_close_call(self):
        for skills in list(ah.EXAMPLES.values()) + [FICTIONAL_SKILLS]:
            cards = ah.career_cards(rec.recommend(skills, ASSETS), skills, ASSETS)
            for note in ah.careers_notes(cards):
                self.assertNotIn("close", note.lower())
        self.assertFalse(hasattr(ah, "CLOSE_RATIO"))
        for text in [i.value for i in self.at.info] + markdown(self.at):
            self.assertNotIn("close call", text.lower())

    def test_compare_one_skill_across_the_three(self):
        at = self.at
        box = at.selectbox(key="career_compare_skill")
        self.assertEqual(sorted(box.options), sorted(sn.name(s) for s in FICTIONAL_SKILLS))
        box.set_value("use spreadsheets software").run()
        body = next(b for b in html_bodies(at) if 'class="cv-bars"' in b and "Job ads in Luxembourg" in b)
        rows = body.split('class="cv-bar-row"')[1:]
        self.assertEqual([re.search(r"<span>(.*?)</span>", r).group(1) for r in rows],
                         ["1 · Business Data Analyst", "2 · Software &amp; Data Specialist",
                          "3 · IT Consultant / Business Analyst"])
        stars = ["one of your skills that raised this fit most" in r for r in rows]
        reasons = [c["reasons"] for c in ah.career_cards(self.result, FICTIONAL_SKILLS, ASSETS)]
        self.assertEqual(stars, ["use spreadsheets software" in r for r in reasons])
        self.assertEqual(stars, [True, False, True])

    def test_explanations_reachable_by_keyboard(self):
        # Streamlit's "?" beside a line of text cannot be reached with the Tab key (seen in the browser, 15 Dec 2026),
        # so the score's meaning on My skill gaps is a disclosure, and the MASCO note is also under More details.
        gaps = with_skills(FICTIONAL_SKILLS, GAPS)
        line = next(m for m in gaps.markdown if m.value.startswith("Your #1 career"))
        self.assertEqual((line.value, line.proto.help), ("Your #1 career · **Software Developer role · 90% fit**", ""))
        self.assertIn('<details class="cv-help"><summary>What does 90% fit mean?</summary><p>A model estimate: out of 100 '
                      'job ads with skills like yours, about 90 were for the Software Developer role.',
                      " ".join(html_bodies(gaps)))
        note = "- The Malaysian job group is a name to look up only: the demand on this page comes from job ads in Luxembourg."
        details = [e for e in self.at.expander if e.label == "More details"]
        self.assertEqual(len(details), 3)
        for e in details:
            self.assertEqual([m.value for m in e.markdown][-1], note)
        jobs = with_skills(DATA, JOBS)
        for e in [e for e in jobs.expander if e.label == "View details"]:
            self.assertEqual([m.value for m in e.markdown][-1], "- The Malaysian job group is a name to look up only: "
                             "the percentages come from job ads in Luxembourg.")

    def test_luxembourg_and_malaysia_are_kept_apart(self):
        helps = [m.proto.help for m in self.at.markdown if m.value.startswith("Malaysian job group:")]
        self.assertEqual(len(helps), 3)                                  # one in each career's tab
        for text in helps:
            self.assertIn("It is a name to look up only: the demand on this page comes from job ads in Luxembourg.",
                          text)


class JobsBeyondIT(unittest.TestCase):
    def test_three_chips_at_most_and_observed_mentions(self):
        at = with_skills(DATA, JOBS)
        assert_clean(self, at)
        cards = [m for b in html_bodies(at) for m in re.finditer(r'<div class="cv-asks" data-job="(\d+)" '
                                                                  r'data-skills="(\d+)">(.*?)<p class="cv-foot">', b, re.S)]
        self.assertTrue(cards)
        for m in cards:
            n, inner = int(m.group(2)), m.group(3)
            self.assertEqual(inner.count('class="cv-chip cv-share"'), min(n, 3))
            if n > 3:
                self.assertIn(f"+{n - 3} more in View details", inner)
            else:
                self.assertNotIn("more in View details", inner)
        self.assertTrue(any(c.startswith(":material/visibility: The percentages are observed mentions")
                            for c in captions(at)))


# ---------------------------------------------------------------- 6 the learning plan
class Ties(unittest.TestCase):
    def test_tie_ranks(self):
        items = [{"score": s} for s in (0.9, 0.8, 0.8, 0.7, 0.7, 0.7, 0.1)]
        self.assertEqual(ah.tie_ranks(items), [1, 2, 2, 4, 4, 4, 7])
        self.assertEqual(ah.tie_ranks([]), [])

    def test_first_shown_keeps_ties_with_the_third(self):
        def first(*scores):
            return ah.first_shown([{"score": s} for s in scores])
        self.assertEqual(first(5, 4, 3, 2, 1), 3)
        self.assertEqual(first(5, 4, 3, 3, 3, 1), 5)
        self.assertEqual(first(5, 5, 5, 5), 4)
        self.assertEqual(first(5, 4), 2)
        self.assertEqual(first(), 0)

    def test_tied_skills_share_a_number_and_say_so(self):
        # The network student's list for Telecom Network Engineer has two pairs with exactly the same score
        at = with_skills(NETWORK, GAPS)
        at.selectbox(key="gap_career").set_value("Telecom Network Engineer").run()
        names = [m for m in markdown(at) if re.match(r"\*\*\d+\. ", m)]
        numbers = [int(re.match(r"\*\*(\d+)\. ", m).group(1)) for m in names]
        res = rec.recommend(NETWORK, ASSETS)
        items = ah.gap_items(res["gaps"]["Telecom Network Engineer"]["technical & business"], NETWORK, ASSETS)
        expected = ah.tie_ranks(items)
        self.assertEqual(expected, [1, 2, 3, 4, 5, 6, 6, 8, 9, 9])
        self.assertEqual(numbers[:len(expected)], expected)
        self.assertEqual(sum("Tied: same score" in m for m in markdown(at)), 4)
        self.assertEqual([it["label"] for it in items], list(res["gaps"]["Telecom Network Engineer"]
                                                             ["technical & business"]["skill"]))   # order unchanged


class LearningPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at = with_skills(FICTIONAL_SKILLS, GAPS)

    def test_first_three_priorities_then_the_rest(self):
        at = self.at
        self.assertEqual(at.session_state["gap_career"], "Business Data Analyst")
        self.assertIn("Start with the first three: they matter most.", " ".join(captions(at)))
        self.assertTrue(any(m.startswith("**1. Microsoft Office**") for m in markdown(at)))
        self.assertTrue(any(m.startswith("**2. Statistics**") for m in markdown(at)))
        self.assertTrue(any(m.startswith("**3. Information security policies**") for m in markdown(at)))
        self.assertIn("Show 7 more", " ".join(html_bodies(at)))

    def test_why_this_skill_has_one_activity_and_a_checked_link(self):
        md = markdown(self.at)
        self.assertIn("**Try this:** Compare the mean and median of monthly sales. Explain which one better represents "
                      "a typical month.", md)
        self.assertIn("**Free resource:** [OpenIntro Statistics (free textbook)](https://www.openintro.org/book/os/) "
                      "(opens in a new tab)", md)
        heads = [b for b in html_bodies(self.at) if 'class="cv-learn-head"' in b]
        self.assertEqual(len(heads), 15)              # one in each "Why this skill and how to learn it" (10 + 5)
        self.assertIn("How to learn it <span>· picked by hand, not from the model</span>", heads[0])   # 17 Dec 2026
        # a skill with no checked link gets its activity only; a skill with no activity of its own, the general one
        policy = learning.suggestion("apply information security policies", "Business Data Analyst")
        self.assertTrue(policy["curated"])
        self.assertIsNone(policy["link"])
        self.assertIn(f"**Try this:** {policy['activity']}", md)
        after = md[md.index(f"**Try this:** {policy['activity']}") + 1]
        self.assertFalse(after.startswith("**Free resource:**"))
        self.assertIn("**Try this:** Read five recent Business Data Analyst job ads that mention NoSQL. Note what they "
                      "expect you to do with it, then try one of those tasks in a small project.", md)

    def test_practice_task_done_is_progress_only(self):
        at = with_skills(FICTIONAL_SKILLS, GAPS)
        career, skill = "Business Data Analyst", "statistics"
        cards_before = career_cards_shown(go(at, CAREERS))
        at = go(at, GAPS)
        at.button(key=f"save::{career}::{skill}").click().run()
        done = at.checkbox(key=f"done::{career}::{skill}")
        self.assertFalse(done.value)
        self.assertIn("<summary>Practice task</summary><p>Compare the mean and median of monthly sales.",
                      " ".join(html_bodies(at)))
        done.check().run()
        self.assertEqual(at.session_state["_plan_done"], {f"{career}::{skill}"})
        self.assertNotIn(skill, at.session_state["skills"])              # not a skill the student has
        self.assertEqual(career_cards_shown(go(at, CAREERS)), cards_before)
        at = go(at, GAPS)                                                # the mark survives moving between screens
        self.assertTrue(at.checkbox(key=f"done::{career}::{skill}").value)
        at.button(key=f"unplan::{career}::{skill}").click().run()        # removed from the plan: the mark goes too
        self.assertEqual(at.session_state["_plan_done"], set())
        at.button(key=f"save::{career}::{skill}").click().run()
        self.assertFalse(at.checkbox(key=f"done::{career}::{skill}").value)
        at.checkbox(key=f"done::{career}::{skill}").check().run()
        at.button(key="plan_clear").click().run()                       # clear the plan: no marks left
        at.button(key="confirm_ok").click().run()                       # (asks first since 17 Dec 2026)
        self.assertNotIn("_plan_done", at.session_state)
        at.button(key=f"save::{career}::{skill}").click().run()
        at.checkbox(key=f"done::{career}::{skill}").check().run()
        at.button(key=f"have::{skill}").click().run()                    # "I have this skill": a skill now, off the plan
        self.assertIn(skill, at.session_state["skills"])
        self.assertEqual(at.session_state["plan"], {})
        self.assertEqual(at.session_state["_plan_done"], set())


# ---------------------------------------------------------------- 3 no stale report while the app works out a change
class StaleDownloads(unittest.TestCase):
    """Found in the browser (15 Dec 2026): a report pressed within about a second of ticking "Practice task done"
    came from before the tick, because the old button stays on the screen while the app works out the change.
    AppTest cannot see this (it has no browser), so these check the guard; tests in a real browser check the effect."""

    def test_motion_holds_back_a_press_while_the_app_works(self):
        motion = (ROOT / "app" / "assets" / "motion.js").read_text(encoding="utf-8")
        # an open page installs the new version: the script, its export and the loader in ui.py name the same version,
        # at least 5 (the one that added this guard; 6 since the homepage film, 15 Dec 2026)
        version = int(re.search(r"window\.__cvMotion\.version >= (\d+)", motion).group(1))
        self.assertGreaterEqual(version, 5)
        self.assertRegex(motion, r"window\.__cvMotion = \{ queue, working, (film, )?version: %d \};" % version)
        self.assertIn("return state === 'running' || state === 'rerunRequested';", motion)
        self.assertIn("e.target.closest('[data-testid=\"stDownloadButton\"] button')", motion)
        self.assertIn("if (b && working()) { e.preventDefault(); e.stopImmediatePropagation(); }", motion)
        self.assertIn("}, true);", motion)                                 # before Streamlit's own handler
        self.assertIn(f"W.__cvMotion.version>={version}", (ROOT / "app" / "ui.py").read_text(encoding="utf-8"))

    def test_the_old_button_looks_busy(self):
        for state in ("running", "rerunRequested"):
            self.assertIn(f'[data-testid="stApp"][data-test-script-state="{state}"] [data-testid="stDownloadButton"] '
                          "button", THEME)
        self.assertIn("cursor: progress; opacity: .6;", THEME)

    def test_copy_my_plan_waits_too(self):
        at = with_skills(FICTIONAL_SKILLS, GAPS)
        at.button(key="save::Business Data Analyst::statistics").click().run()
        frame = next(f.proto.srcdoc for f in at.get("iframe") if "Copy my plan" in f.proto.srcdoc)
        self.assertIn('return s === "running" || s === "rerunRequested";', frame)
        self.assertIn("if (working()) { document.getElementById(\"m\").textContent = \"Your plan is being updated: press "
                      "again in a moment.\"; return; }", frame)


# ---------------------------------------------------------------- 1 forecast wording, and About
class Wording(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at = go(home(), ABOUT)
        cls.text = " ".join(markdown(cls.at) + captions(cls.at) + html_bodies(cls.at))

    def test_interval_sentence(self):
        self.assertIn("In historical tests, 74% of actual values fell within the model's 80% prediction intervals. "
                      "The 2027 projections have not been observed yet.", markdown(self.at))
        self.assertIn("Historical forecast tests", self.text)

    def test_never_called_accuracy(self):
        for sentence in re.split(r"(?<=[.|])\s", self.text):
            if re.search(r"forecast|interval|projection", sentence, re.I):
                self.assertNotRegex(sentence, r"(?i)accura", sentence)

    def test_report_and_privacy(self):
        self.assertIn("A career report you download is made in memory and stays on your device.", self.text)
        self.assertIn("If you download a career report", [e.label for e in self.at.expander])
        self.assertIn("the downloaded file stays on your device", self.text)


if __name__ == "__main__":
    unittest.main()
