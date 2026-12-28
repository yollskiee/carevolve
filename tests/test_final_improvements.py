"""Tests of the final prototype improvements (17 Dec 2026, Carevolve-Final-Improvements-Master-Prompt.md; RO3):

1. the student's work is protected: an example over their own skills or plan, an ?example= link, Clear all skills
   and Clear my plan ask first in one dialog; Cancel (and Escape or a click outside, which drop the request) changes
   nothing; the action is done once; ordinary edits never ask; the learning plan says it lasts for the session;
2. "Why 6 skills?" speaks of the broad IT role, as the Phase 8 table measured it, and About keeps the specific
   career as a separate result; the fit is called a model estimate;
3. "Why this skill and how to learn it" starts with the activity (Try this) and the free resource;
4. the skill studio's search hint fits the box (Node runs the function with a stub box, when Node is installed);
5. "What if I learn this skill?" on My careers compares the app's own engine on copies of the skills.

All checks use the example students (simulated profiles) and pre-set cases; no real students (ERC4). Results are
compared with direct calls to the engine (carevolve/engine.py), never with typed numbers, except the two checks the
brief gives (77.7% -> 80.1%; Angular), which are recomputed here and must hold for the saved models.

Run with the other tests:   .venv/bin/python -m unittest discover -s tests
"""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_app import ASSETS, ROOT, ah, assert_clean, home, rec, start, studio_send  # noqa: E402
from test_resume import add_button, box, boxes  # noqa: E402  (the resume review's tick boxes and Add button)
from carevolve.services import learning  # noqa: E402
from carevolve.domain import skill_names as sn  # noqa: E402

APP_DIR = ROOT / "app"
TABLES = ROOT / "reports" / "tables"
DATA = ah.EXAMPLES["Data science student"]
CS = ah.EXAMPLES["Second-year computer science student"]
SKILLS, CAREERS, GAPS, ABOUT, HOME = ("screens/my_skills.py", "screens/my_careers.py", "screens/my_skill_gaps.py",
                                      "screens/about.py", "screens/home.py")


def go(at, page):
    return at.switch_page(page).run()


def _apply_twice(app_dir):
    """An AppTest script: confirm one request twice, with the student starting again in between."""
    import sys
    from pathlib import Path
    for p in (app_dir, str(Path(app_dir).parent)):
        if p not in sys.path:
            sys.path.insert(0, p)
    import streamlit as st
    import common
    if "outcome" not in st.session_state:
        common.set_skills(["Python", "Teamwork"])
        common._ask("example", name="Data science student", then=None)
        req = st.session_state[common.CONFIRM_KEY]
        common._apply(req)
        first = list(common.skills())
        common.set_skills(["English"])
        common._apply(req)
        st.session_state["outcome"] = (first, list(common.skills()))


def keys(at, prefix):
    return [b.key for b in at.button if b.key and b.key.startswith(prefix)]


def state(at, key, default=None):
    return at.session_state[key] if key in at.session_state else default


def dialog(at):
    """The open dialog's block (title, dismissible, id), or None."""
    def walk(node):
        if getattr(node, "type", None) == "dialog":
            return node
        for child in getattr(node, "children", {}).values():
            found = walk(child)
            if found is not None:
                return found
        return None
    if "_confirm" not in at.session_state:       # AppTest can keep a closed dialog's elements until its next run
        return None
    return walk(at._tree)


def dialog_text(at):
    node = dialog(at)
    if node is None:
        return ""
    out = []

    def walk(n):
        if getattr(n, "type", None) in ("markdown", "caption"):
            out.append(n.value)
        for c in getattr(n, "children", {}).values():
            walk(c)
    walk(node)
    return "\n".join(out)


def work(at):
    """Everything a replacement could throw away, as plain values."""
    return (list(state(at, "skills", [])), {k: list(v) for k, v in state(at, "plan", {}).items()},
            set(state(at, "_plan_done", set())), state(at, "_gap_last"), bool(state(at, "_resume_review")))


def with_saved_task(example="cs", second_career=True):
    """A student with saved work: an example's skills, the second career as target, one skill saved to the plan and
    its practice task marked done."""
    at = go(start(example=example), GAPS)
    if second_career:
        skills = list(at.session_state["skills"])
        options = list(ah.career_options(ah.career_cards(rec.recommend(sorted(skills), ASSETS), skills, ASSETS), ASSETS))
        at.selectbox(key="gap_career").select(options[1]).run()
    career = at.selectbox(key="gap_career").value
    first = keys(at, "save::")[0]
    label = first.split("::", 2)[2]
    at.button(key=first).click().run()
    at.checkbox(key=f"done::{career}::{label}").check().run()
    return at, career, label


def paste_review(at, text="Python, SQL, teamwork, Docker"):
    at = go(at, SKILLS)
    key = next(t.key for t in at.text_area if t.key and t.key.startswith("resume_text_"))
    at.text_area(key=key).input(text)
    return at.button(key="resume_find").click().run()


def imported_without_java():
    """The review's case (17 Dec 2026): paste 'SQL, Python, Java', untick Java, add SQL and Python. Both are in the
    data science example, so an example used to replace this profile without asking and forget that Java was left
    out. Returns the app on My skills and Java's label."""
    at = paste_review(start(), "SQL, Python, Java")
    found = boxes(at)
    java = next(lab for lab in found if lab.lower().startswith("java"))
    others = sorted(lab for lab in found if lab != java)
    assert len(found) == 3 and all(found.values()), found        # three clear matches, all ticked
    box(at, java).uncheck().run()
    add_button(at).click().run()
    assert sorted(at.session_state["skills"]) == others and set(others) <= set(DATA), at.session_state["skills"]
    return at, java


def resume_memory(at):
    return set(state(at, "_resume_declined", set())), set(state(at, "_resume_files", set()))


# ---------------------------------------------------------------- 1. protect the student's work
class ProtectWork(unittest.TestCase):
    def test_example_opens_at_once_in_an_empty_session(self):
        at = home()
        at.button(key="home_example").click().run()
        assert_clean(self, at)
        self.assertIsNone(dialog(at))
        self.assertEqual(at.title[0].value, "My careers")
        self.assertEqual(at.session_state["skills"], DATA)

    def test_try_an_example_asks_and_says_what_goes(self):
        at, career, label = with_saved_task()
        before = work(at)
        at = go(at, HOME)
        at.button(key="home_example").click().run()
        d = dialog(at)
        self.assertIsNotNone(d)
        self.assertEqual(d.proto.dialog.title, "Replace your current profile?")
        self.assertTrue(d.proto.dialog.dismissible)
        self.assertTrue(d.proto.dialog.id)            # dismissing it (Escape, x, outside) reruns with _dismissed
        text = dialog_text(at)
        self.assertIn("The example **data science student** will replace your profile. This removes:", text)
        self.assertIn(f"**Your {len(CS)} skills:**", text)          # all of them: the whole profile is replaced
        self.assertIn(f"**Your learning plan:** 1 saved skill ({sn.name(label)})", text)
        self.assertIn("**Your progress:** 1 practice task marked done", text)
        self.assertEqual([at.button(key=k).label for k in ("confirm_cancel", "confirm_ok")], ["Cancel", "Use example"])
        self.assertEqual(work(at), before)            # nothing changes while it asks

    def test_cancel_keeps_everything_across_screens_and_reruns(self):
        at, career, label = with_saved_task()
        at = paste_review(at)                         # a resume review waiting too
        before = work(at)
        self.assertTrue(before[4])
        at = go(at, HOME)
        at.button(key="home_example").click().run()
        at.button(key="confirm_cancel").click().run()
        assert_clean(self, at)
        self.assertNotIn("_confirm", at.session_state)
        for page in (GAPS, CAREERS, SKILLS, HOME, GAPS):
            at = go(at, page)
            at.run()                                  # and a rerun on each screen
            self.assertIsNone(dialog(at), page)
            self.assertEqual(work(at), before, page)
        self.assertEqual(at.selectbox(key="gap_career").value, career)
        self.assertEqual(at.button(key=f"save::{career}::{label}").label, "Saved to my plan")
        self.assertTrue(at.checkbox(key=f"done::{career}::{label}").value)

    def test_confirm_replaces_once_and_opens_my_careers(self):
        at, _, _ = with_saved_task()
        at = paste_review(at)
        at = go(at, HOME)
        at.button(key="home_example").click().run()
        at.button(key="confirm_ok").click().run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My careers")
        self.assertEqual(at.session_state["skills"], DATA)
        self.assertEqual(at.session_state["plan"], {})
        self.assertFalse(state(at, "_plan_done"))
        self.assertNotIn("_confirm", at.session_state)
        self.assertNotIn("_go", at.session_state)
        self.assertTrue(state(at, "_resume_review"))       # the waiting resume review is not thrown away
        self.assertEqual(sum("Showing the example" in t.value for t in at.toast), 1)
        # a rerun of My careers (AppTest reruns its own current screen, so it is opened again): nothing happens twice
        at = go(at, CAREERS)
        at.run()
        self.assertEqual((at.title[0].value, at.session_state["skills"]), ("My careers", DATA))
        self.assertFalse([t for t in at.toast if "Showing the example" in t.value])
        self.assertIsNone(dialog(at))

    def test_a_second_press_does_nothing(self):
        """The request is taken out before the action, so a press that arrives after it finds nothing to do."""
        at, _, _ = with_saved_task()
        at = go(at, SKILLS)
        at.button(key="clear_all").click().run()
        at.button(key="confirm_ok").click().run()
        self.assertEqual(at.session_state["skills"], [])
        studio_send(at, ["English"])                         # the student starts again
        at.run()
        self.assertEqual(at.session_state["skills"], ["English"])
        self.assertIsNone(dialog(at))

    def test_the_same_confirmed_request_is_applied_once(self):
        """A second confirm of the same request (a fast double click reaching the app) must not apply it again: here
        the student starts again between the two, and the late second press must not bring the example back."""
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_function(_apply_twice, args=(str(APP_DIR),), default_timeout=60).run()
        self.assertFalse(at.exception)
        first, second = at.session_state["outcome"]
        self.assertEqual(first, list(dict.fromkeys(DATA)))  # the first confirm applied the example
        self.assertEqual(second, ["English"])               # the second found nothing to do

    def test_example_link_asks_and_a_cancelled_link_stays_cancelled(self):
        at, _, _ = with_saved_task()
        before = work(at)
        at.query_params["example"] = "data"
        at.run()
        self.assertIsNotNone(dialog(at))
        self.assertEqual(work(at), before)
        at.button(key="confirm_cancel").click().run()
        for _ in range(3):
            at.run()
            self.assertIsNone(dialog(at))
            self.assertEqual(work(at), before)
        at = go(at, CAREERS)
        self.assertIsNone(dialog(at))
        self.assertEqual(work(at), before)

    def test_imported_skills_inside_the_example_still_ask(self):
        """The review's reproduction: Home, 'Try an example' over SQL and Python imported from a resume (Java left
        out) must ask; Cancel keeps the skills and the left-out Java, so the same resume again leaves Java unticked."""
        at, java = imported_without_java()
        before, memory = work(at), resume_memory(at)
        self.assertIn(java, memory[0])
        at = go(at, HOME)
        at.button(key="home_example").click().run()
        self.assertIsNotNone(dialog(at))
        self.assertEqual(dialog(at).proto.dialog.title, "Replace your current profile?")
        text = dialog_text(at)
        self.assertIn("**Your 2 skills:**", text)
        self.assertIn(f"**Your resume choices:** {sn.name(java)} left out", text)
        self.assertEqual(work(at), before)                        # nothing applied while it asks
        at.button(key="confirm_cancel").click().run()
        self.assertIsNone(dialog(at))
        self.assertEqual(work(at), before)
        self.assertEqual(resume_memory(at), memory)
        at = go(at, SKILLS)
        at.button(key="resume_change").click().run()              # the paste box folds after an import
        at = paste_review(at, "SQL, Python, Java")                # the same resume again
        self.assertEqual(boxes(at), {java: False})                # SQL and Python already in the profile; Java unticked
        self.assertEqual(sorted(at.session_state["skills"]), sorted(before[0]))

    def test_imported_skills_ask_on_every_example_path(self):
        """The same profile asks for 'Use these skills' on My skills and for an ?example= link; Cancel, and a dismissal
        (Escape, the close button or a click outside: the dialog's on_dismiss drops the request, see
        test_dismissing_drops_the_request), keep the skills and the resume choices."""
        for path, answer in (("use_these", "cancel"), ("link", "cancel"), ("use_these", "dismiss")):
            with self.subTest(path=path, answer=answer):
                at, java = imported_without_java()
                before, memory = work(at), resume_memory(at)
                if path == "link":
                    at.query_params["example"] = "data"
                    at.run()
                else:                                             # the data science student: it has SQL and Python
                    at.selectbox(key="example_choice").select("Data science student").run()
                    at.button(key="use_example").click().run()
                self.assertIsNotNone(dialog(at))
                self.assertIn("The example **data science student**", dialog_text(at))
                self.assertEqual(work(at), before)
                if answer == "cancel":
                    at.button(key="confirm_cancel").click().run()
                else:
                    del at.session_state["_confirm"]
                    at.run()
                self.assertIsNone(dialog(at))
                self.assertEqual(work(at), before)
                self.assertEqual(resume_memory(at), memory)
                self.assertIn(java, resume_memory(at)[0])

    def test_resume_choices_alone_ask(self):
        """No skills left, but the resume choices remain (the imported skills removed one by one are remembered as left
        out): the session is not empty, so an example asks, and Cancel keeps them."""
        at, java = imported_without_java()
        studio_send(at, [])
        at.run()
        self.assertEqual(state(at, "skills", []), [])
        memory = resume_memory(at)
        self.assertGreaterEqual(memory[0], {java})
        at = go(at, HOME)
        at.button(key="home_example").click().run()
        self.assertIsNotNone(dialog(at))
        self.assertIn("Your resume choices:", dialog_text(at))
        at.button(key="confirm_cancel").click().run()
        self.assertEqual(state(at, "skills", []), [])
        self.assertEqual(resume_memory(at), memory)

    def test_confirming_resets_what_the_dialog_named(self):
        """'Use example' replaces the profile and forgets the resume choices, as the dialog said."""
        at, java = imported_without_java()
        at = go(at, HOME)
        at.button(key="home_example").click().run()
        at.button(key="confirm_ok").click().run()
        self.assertEqual(at.session_state["skills"], DATA)
        self.assertEqual(resume_memory(at), (set(), set()))

    def test_example_link_confirmed_applies_once_and_stays_on_its_screen(self):
        at, _, _ = with_saved_task()
        at = go(at, CAREERS)
        at.query_params["example"] = "data"
        at.run()
        at.button(key="confirm_ok").click().run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My careers")
        self.assertEqual(at.session_state["skills"], DATA)
        studio_send(go(at, SKILLS), DATA + ["data models"])
        at.run()
        self.assertEqual(at.session_state["skills"], DATA + ["data models"])     # the link is not applied again

    def test_example_link_in_an_empty_session_opens_at_once(self):
        at = start(example="data")
        self.assertIsNone(dialog(at))
        self.assertEqual(at.session_state["skills"], DATA)

    def test_example_picker_on_my_skills_is_harmless_and_use_asks(self):
        at, _, _ = with_saved_task()
        at = go(at, SKILLS)
        before = work(at)
        at.selectbox(key="example_choice").select("Web and mobile student").run()      # opening and choosing
        self.assertIsNone(dialog(at))
        self.assertEqual(work(at), before)
        at.button(key="use_example").click().run()
        self.assertEqual(dialog(at).proto.dialog.title, "Replace your current profile?")
        self.assertIn("The example **web and mobile student** will replace your profile.", dialog_text(at))
        at.button(key="confirm_ok").click().run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My skills")                               # stays, as before
        self.assertEqual(at.session_state["skills"], ah.EXAMPLES["Web and mobile student"])
        self.assertEqual(at.session_state["plan"], {})
        self.assertTrue(any("Loaded the example" in t.value for t in at.toast))

    def test_clear_all_warns_about_the_plan_and_tasks(self):
        at, career, label = with_saved_task()
        at = go(at, CAREERS)                                   # the profile menu's button
        before = work(at)
        at.button(key="clear_all").click().run()
        self.assertEqual(dialog(at).proto.dialog.title, "Clear all skills?")
        text = dialog_text(at)
        self.assertIn("This removes all your skills. It also resets your learning plan and any completed practice "
                      "tasks.", text)
        self.assertIn("**Your learning plan:** 1 saved skill", text)
        self.assertIn("**Your progress:** 1 practice task marked done", text)
        self.assertEqual(at.button(key="confirm_ok").label, "Clear all skills")
        at.button(key="confirm_cancel").click().run()
        self.assertEqual(work(at), before)
        at.button(key="clear_all").click().run()
        at.button(key="confirm_ok").click().run()
        self.assertEqual((at.session_state["skills"], at.session_state["plan"], state(at, "_plan_done", set())),
                         ([], {}, set()))
        self.assertTrue(any(i.value.startswith("Add at least 6 skills") for i in at.info))

    def test_clear_all_on_my_skills_with_an_empty_plan(self):
        at = start(example="network")
        at.button(key="clear_all").click().run()
        self.assertIn("**Your learning plan:** empty", dialog_text(at))
        at.button(key="confirm_ok").click().run()
        self.assertEqual(at.session_state["skills"], [])

    def test_clear_my_plan_keeps_the_skills(self):
        at, career, label = with_saved_task()
        target = at.selectbox(key="gap_career").value
        at.button(key="plan_clear").click().run()
        self.assertEqual(dialog(at).proto.dialog.title, "Clear your learning plan?")
        text = dialog_text(at)
        self.assertIn(f"Your {len(CS)} skills stay as they are. Only your saved plan and its progress will be removed:",
                      text)
        self.assertIn("To keep a copy of your plan, cancel and download your career report first.", text)
        self.assertEqual(at.button(key="confirm_ok").label, "Clear my plan")
        at.button(key="confirm_ok").click().run()
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], CS)
        self.assertEqual(at.session_state["plan"], {})
        self.assertFalse(state(at, "_plan_done"))
        self.assertEqual(at.selectbox(key="gap_career").value, target)        # the target career stays

    def test_a_request_from_another_screen_is_dropped(self):
        at, _, _ = with_saved_task()
        before = work(at)
        at.button(key="plan_clear").click().run()
        self.assertIsNotNone(dialog(at))
        at = go(at, ABOUT)                     # e.g. the browser's back button while it asked
        self.assertIsNone(dialog(at))
        self.assertNotIn("_confirm", at.session_state)
        self.assertEqual(work(at), before)

    def test_dialogs_are_named_by_their_question(self):
        """Streamlit 1.50 labels every dialog "dialog"; motion.js (version 9) names a modal dialog by its title, so a
        screen reader announces the question (checked in Chrome: aria-label "Replace your current profile?")."""
        motion = (APP_DIR / "assets" / "motion.js").read_text(encoding="utf-8")
        self.assertIn("""doc.querySelectorAll('[role="dialog"][aria-modal="true"]')""", motion)
        self.assertIn("d.setAttribute('aria-label', title)", motion)
        self.assertLess(motion.index("function nameDialogs"), motion.index("nameDialogs();"))

    def test_dismissing_drops_the_request(self):
        """What Escape, the close button and a click outside do (the dialog's on_dismiss), checked in the browser too."""
        sys.path.insert(0, str(APP_DIR))
        from state import confirm
        fake = {"_confirm": {"kind": "clear_all", "page": "My skills"}, "skills": list(CS)}
        real = confirm.st.session_state
        try:
            confirm.st.session_state = fake
            confirm._dismissed()
        finally:
            confirm.st.session_state = real
        self.assertEqual(fake, {"skills": CS})
        self.assertIn("on_dismiss=_dismissed", (APP_DIR / "state" / "confirm.py").read_text())

    def test_ordinary_edits_never_ask(self):
        at, career, label = with_saved_task()
        at = go(at, SKILLS)
        at.multiselect(key="picker").set_value(CS[1:]).run()           # one skill removed
        self.assertIsNone(dialog(at))
        studio_send(at, CS[1:] + ["data models"])                     # one skill added in the studio
        self.assertIsNone(dialog(at))
        at = go(at, GAPS)
        at.button(key=f"unplan::{career}::{label}").click().run()      # out of the plan: no question
        self.assertIsNone(dialog(at))
        self.assertEqual(at.session_state["plan"], {})

    def test_plan_note_only_with_entries(self):
        at = go(start(example="data"), GAPS)
        note = "Your plan lasts for this session. Download your career report to keep a copy."
        html = lambda: " ".join(e.proto.body for e in at.get("html"))  # noqa: E731
        self.assertNotIn(note, html())
        at.button(key=keys(at, "save::")[0]).click().run()
        self.assertIn(note, html())
        self.assertEqual(len([b for b in at.get("download_button") if b.proto.id and "report_plan" in b.proto.id]), 1)

    def test_every_replacing_path_goes_through_the_dialog(self):
        """No screen replaces the profile or clears the plan directly any more."""
        sources = "".join(p.read_text() for p in [APP_DIR / "Home.py", *(APP_DIR / "screens").glob("*.py")])
        for direct in ("common.set_skills(", "common.clear_all,", "common.clear_plan,", "on_click=common.clear_all)",
                       "on_click=common.clear_plan)", "common.load_example"):
            self.assertNotIn(direct, sources)
        common_src = "".join(p.read_text() for p in [APP_DIR / "common.py", APP_DIR / "layout.py",
                                                      *(APP_DIR / "state").glob("*.py")])
        self.assertEqual(len(re.findall(r"on_click=clear_all\b", common_src)), 0)
        self.assertIn("on_click=clear_all_pressed", common_src)


# ---------------------------------------------------------------- 2. six skills, broad role and specific career
class SixSkillsWording(unittest.TestCase):
    def test_the_sentence_matches_the_table(self):
        t = pd.read_csv(TABLES / "08_sensitivity_careers_by_skills.csv").set_index("skills given")
        top3 = t["true role in top 3 %"]
        self.assertEqual((top3["6-8"], top3["9 or more"]), (90.1, 93.2))
        for v in (top3["6-8"], top3["9 or more"]):
            self.assertEqual(round(v / 10), 9)                  # "about 9 times in 10"
        self.assertEqual(ah.SIX_SKILLS_TEXT, "In tests with simulated profiles containing at least six skills, the "
                         "correct broad IT role appeared in the top three suggestions about 9 times in 10.")
        self.assertEqual(ah.MIN_SKILLS, 6)

    def test_my_skills_shows_it_and_no_right_career_claim(self):
        at = start(example="data")
        text = " ".join(c.value for c in at.caption)
        self.assertIn(f"**Why 6?** {ah.SIX_SKILLS_TEXT}", text)
        self.assertIn("Finding the specific career within that role is harder: About shows both results.", text)
        for path in [*APP_DIR.rglob("*.py"), *(ROOT / "carevolve" / "services").glob("*.py"),
                     ROOT / "carevolve" / "reporting" / "career_report.py"]:
            self.assertNotIn("right career", path.read_text(), path)

    def test_about_keeps_role_and_career_apart(self):
        fig = ah.research_figures(ROOT / "models")
        c = pd.read_csv(TABLES / "08_specialisation_consistency.csv")
        c = c[c.split == "test"]
        self.assertEqual(fig["career_top3"], (c["exact career top-3 %"].min(), c["exact career top-3 %"].max()))
        self.assertEqual(fig["role_top3_by_skills"], {"6-8": 90.1, "9 or more": 93.2})
        at = go(home(), ABOUT)
        assert_clean(self, at)
        text = " ".join(m.value for m in at.markdown) + " ".join(e.proto.body for e in at.get("html"))
        self.assertIn("Broad IT role (1 of 7): the right one in the top 3", text)
        self.assertIn("| Broad IT role (1 of 7) |", text)
        self.assertIn("with 6-8 skills it was in the top 3 for **90%**, and with 9 or more for **93%**", text)
        self.assertIn("| Specific career (1 of 17) | A separate, harder test.", text)
        self.assertIn("matched the whole ad's for **57-79%** (against 29% for always naming the largest career), and "
                      "the exact career was in the top 3 for **53-74%**", text)

    def test_fit_is_a_model_estimate_not_a_hiring_chance(self):
        m = ah.fit_meaning("Software Developer", 77.7)
        self.assertTrue(m.startswith("A model estimate: out of 100 job ads with skills like yours, about 78 were for "
                                     "the Software Developer role."))
        self.assertIn("It does not predict your chance of being hired.", m)
        at = go(start(example="data"), CAREERS)
        html = " ".join(e.proto.body for e in at.get("html"))
        self.assertIn("<b>Role fit</b> is a model estimate", html)
        self.assertIn("Luxembourg", html)                     # the demand stays the Luxembourg ads' share


# ---------------------------------------------------------------- 3. how to learn it, easy to find
class LearnIt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at = go(start(example="data"), GAPS)

    def test_disclosure_named_and_activity_first(self):
        exps = [e for e in self.at.expander if e.label == "Why this skill and how to learn it"]
        self.assertEqual(len(exps), 15)                            # 10 technical & business + 5 soft skills
        self.assertFalse([e for e in self.at.expander if e.label == "Why this skill"])
        career = self.at.selectbox(key="gap_career").value
        for e in exps:
            inner = list(e.children.values())
            box = inner[0]                                         # the learning box comes first
            self.assertIn(box.type, ("vertical", "flex_container"))
            inside = [n.value for n in box.children.values() if getattr(n, "type", "") == "markdown"]
            self.assertTrue(inside[0].startswith("**Try this:** "), inside)
            htmls = [n.proto.body for n in inner[1:] if getattr(n, "type", "") == "html"]
            self.assertIn("Why this skill <span>· from the job ads and the model</span>", htmls[0])
            self.assertIn('class="cv-evidence"', htmls[1])
        tries = [m.value for m in self.at.markdown if m.value.startswith("**Try this:** ")]
        self.assertEqual(len(tries), 15)                           # one activity per row, never twice
        self.assertTrue(career)

    def test_activity_and_link_are_the_curated_ones(self):
        career = self.at.selectbox(key="gap_career").value
        labels = [k.split("::", 2)[2] for k in keys(self.at, "save::")]
        tries = [m.value for m in self.at.markdown if m.value.startswith("**Try this:** ")]
        links = [m.value for m in self.at.markdown if m.value.startswith("**Free resource:** ")]
        for lab, shown in zip(labels, tries):
            self.assertEqual(shown, f"**Try this:** {learning.suggestion(lab, career)['activity']}")
        expected = [learning.suggestion(lab, career)["link"] for lab in labels]
        self.assertEqual(len(links), sum(1 for x in expected if x))
        head = [e.proto.body for e in self.at.get("html") if 'class="cv-learn-head"' in e.proto.body]
        self.assertIn("How to learn it <span>· picked by hand, not from the model</span>", head[0])

    def test_three_actions_stay_apart_and_practice_changes_no_result(self):
        at = go(start(example="data"), GAPS)
        career = at.selectbox(key="gap_career").value
        first = keys(at, "save::")[0]
        label = first.split("::", 2)[2]
        self.assertIn(f"have::{label}", keys(at, "have::"))
        at.button(key=first).click().run()
        result_before = rec.recommend(sorted(at.session_state["skills"]), ASSETS)
        lists_before = [k for k in keys(at, "save::")]
        at.checkbox(key=f"done::{career}::{label}").check().run()
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], DATA)         # practice done is not "I have this skill"
        self.assertEqual(keys(at, "save::"), lists_before)
        result_after = rec.recommend(sorted(at.session_state["skills"]), ASSETS)
        pd.testing.assert_frame_equal(result_before["careers"].drop(columns=["reasons"]),
                                      result_after["careers"].drop(columns=["reasons"]))


# ---------------------------------------------------------------- 4. the search hint fits the box
STUDIO = (APP_DIR / "components" / "skill_studio" / "index.html").read_text()


def node():
    return shutil.which("node")


HINT_HARNESS = r"""
const box = { clientWidth: Number(process.argv[process.argv.length - 1]), placeholder: 'Search skills…' };
const $ = id => box;
global.getComputedStyle = () => ({ paddingLeft: '1px', paddingRight: '1px', fontStyle: 'normal', fontWeight: '400',
                                   fontSize: '16px', fontFamily: 'sans-serif' });
global.document = { createElement: () => ({ getContext: () => ({ font: '', measureText: t => ({ width: t.length * 8 }) }) }) };
/*FIT*/
fitHint();
console.log(JSON.stringify(box.placeholder));
"""


class SearchHint(unittest.TestCase):
    def test_short_hint_by_default_long_one_where_it_fits(self):
        self.assertIn('placeholder="Search skills…"', STUDIO)
        self.assertIn("const HINT_LONG = 'Search skills, e.g. Python, Excel or teamwork', HINT_SHORT = 'Search "
                      "skills…';", STUDIO)
        self.assertIn("new ResizeObserver(fitHint).observe($('q'))", STUDIO)
        self.assertIn('<span class="sr">Search for a skill</span>', STUDIO)          # the label for screen readers
        self.assertIn('id="clear"', STUDIO)

    @unittest.skipUnless(node(), "Node is not installed")
    def test_measured_against_the_box(self):
        fit = STUDIO[STUDIO.index("const HINT_LONG"):STUDIO.index("  $('grid').addEventListener('click'")]
        script = HINT_HARNESS.replace("/*FIT*/", fit)
        long_px = len("Search skills, e.g. Python, Excel or teamwork") * 8 + 8 + 2
        for width, want in ((200, "Search skills…"), (long_px - 1, "Search skills…"), (long_px, "Search skills, e.g. "
                            "Python, Excel or teamwork"), (900, "Search skills, e.g. Python, Excel or teamwork"),
                            (0, "Search skills…")):
            out = subprocess.run(["node", "-e", script, str(width)], capture_output=True, text=True, timeout=30)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout), want, width)

    def test_area_box_shrinks_on_narrow_phones(self):
        """Found while checking 360px: the Area box kept the width of its longest option ('Programming & software
        engineering') and stuck out of the studio by 8px at 360px. On phones it may now shrink (min-width: 0)."""
        phone = STUDIO[STUDIO.index("@media (max-width: 760px)"):]
        phone = phone[:phone.index("\n")]
        self.assertRegex(phone, r"\.area select \{[^}]*flex: 1;[^}]*min-width: 0;")


# ---------------------------------------------------------------- 5. what if I learn this skill?
def direct(skills):
    """The engine called directly for all 7 roles: {role: fit %}."""
    c = rec.recommend(sorted(skills), ASSETS, k=len(ASSETS["roles"]))["careers"]
    return dict(zip(c.role, c["probability %"]))


class WhatIfEngine(unittest.TestCase):
    def test_signature_and_all_seven_roles(self):
        import inspect
        self.assertEqual(list(inspect.signature(rec.recommend).parameters)[:3], ["skills", "assets", "k"])
        self.assertEqual(len(ah.role_fits(DATA, ASSETS)), 7)

    def test_data_science_student_and_data_models(self):
        res = ah.what_if(DATA, "data models", ASSETS)
        row = next(r for r in res["rows"] if r["role"] == "Software Developer")
        self.assertEqual((row["now"], row["after"], row["change"]), (77.7, 80.1, 2.4))   # the brief's check
        before, after = direct(DATA), direct(DATA + ["data models"])
        for r in res["rows"]:
            self.assertEqual((r["now"], r["after"]), (before[r["role"]], after[r["role"]]))
            self.assertEqual(r["change"], round(after[r["role"]] - before[r["role"]], 1))
        self.assertEqual((res["entered"], res["left"]), ([], []))
        self.assertEqual(ah.what_if_summary(res), "With Data models, your top 3 roles would stay the same.")

    def test_cs_student_and_angular(self):
        res = ah.what_if(CS, "Angular", ASSETS)
        self.assertEqual(res["entered"], ["IT Consultant / Business Analyst"])            # the brief's check
        self.assertEqual(res["left"], ["Systems Administrator"])
        before, after = direct(CS), direct(CS + ["Angular"])
        rows = {r["role"]: r for r in res["rows"]}
        self.assertEqual(len(rows), 4)                                                    # the union of both top 3s
        for role in ("IT Consultant / Business Analyst", "Systems Administrator"):
            self.assertEqual((rows[role]["now"], rows[role]["after"]), (before[role], after[role]))
            self.assertLess(rows[role]["change"], 0)              # both fall: a decrease is kept as a decrease
        self.assertEqual(rows["Systems Administrator"]["status"], "leaves")
        self.assertEqual(rows["IT Consultant / Business Analyst"]["status"], "enters")
        self.assertEqual(ah.what_if_summary(res), "With Angular, IT Consultant / Business Analyst would enter your top "
                         "3 and Systems Administrator would leave it.")

    def test_a_fall_for_the_first_role(self):
        res = ah.what_if(DATA, "Cisco", ASSETS)
        first = res["rows"][0]
        self.assertLess(first["change"], 0)
        self.assertEqual(first["after"], direct(DATA + ["Cisco"])[first["role"]])

    def test_now_matches_the_career_cards(self):
        cards = ah.career_cards(rec.recommend(sorted(DATA), ASSETS), DATA, ASSETS)
        res = ah.what_if(DATA, "data models", ASSETS)
        now = {r["role"]: (r["now"], r["rank_now"]) for r in res["rows"]}
        for c in cards:
            self.assertEqual(now[c["role"]], (c["probability"], c["rank"]))

    def test_options_leave_out_owned_and_implied_skills(self):
        table = ah.skill_table(ASSETS["features"])
        for skills in (DATA, CS, ah.EXAMPLES["Web and mobile student"], ["SQL Server", "English"]):
            opts = ah.what_if_options(skills, table, ASSETS)
            owned = set(ah.owned_labels(skills, ASSETS))
            self.assertFalse(owned & set(opts))
            self.assertEqual(len(opts), len(set(table.label) - owned))
        self.assertNotIn("SQL", ah.what_if_options(["SQL Server", "English"], table, ASSETS))      # implied

    def test_cells_keep_precision_and_never_invent_zero(self):
        self.assertEqual([ah.fit_cell(x) for x in (77.7, 80.1, 0.2, 0.0, None)],
                         ["77.7%", "80.1%", "0.2%", "under 0.1%", "–"])
        self.assertEqual([ah.change_cell(x) for x in (2.4, -1.1, 0.0, None)], ["+2.4", "−1.1", "0.0", "–"])

    def test_inputs_are_not_changed(self):
        skills = list(DATA)
        ah.what_if(skills, "data models", ASSETS)
        self.assertEqual(skills, DATA)


class WhatIfScreen(unittest.TestCase):
    def section(self, at):
        return next(e for e in at.expander if e.label == "What if I learn this skill?")

    def test_closed_at_first_with_one_sentence_and_no_extra_inference(self):
        calls = []
        real = ah.what_if
        ah.what_if = lambda *a, **k: calls.append(a) or real(*a, **k)
        try:
            at = go(start(example="data"), CAREERS)
            sec = self.section(at)
            self.assertFalse(sec.proto.expanded)
            self.assertIn("See how adding one skill could change your estimated role fit. Your profile stays the same.",
                          [m.value for m in at.markdown])
            self.assertTrue(at.button(key="whatif_run").disabled)                      # nothing chosen yet
            at.selectbox(key="whatif_skill").select("data models").run()
            self.assertEqual(calls, [])                                                # not until asked
            self.assertNotIn("_whatif", at.session_state)
        finally:
            ah.what_if = real

    def test_simulate_shows_the_comparison_and_changes_nothing_real(self):
        at, career, label = with_saved_task(example="data", second_career=False)
        at = go(at, CAREERS)
        keep = work(at)
        results_keys = list(state(at, "_results", {}))
        html = lambda: " ".join(e.proto.body for e in at.get("html"))                # noqa: E731
        cards_before = [b for b in html().split("cv-card") if "data-career" in b]
        at.selectbox(key="whatif_skill").select("data models").run()
        at.button(key="whatif_run").click().run()
        assert_clean(self, at)
        table = next(e.proto.body for e in at.get("html") if 'class="cv-matrix cv-wi"' in e.proto.body)
        self.assertIn("<th scope=\"row\">Software Developer</th><td>77.7% <small>#1</small></td><td>80.1% <small>#1</small>"
                      "</td><td class=\"cv-wi-up\">+2.4</td>", table)
        self.assertIn("With Data models, your top 3 roles would stay the same.", [m.value for m in at.markdown])
        self.assertTrue(any("does not guarantee a job" in c.value for c in at.caption))
        self.assertEqual(work(at), keep)                                       # profile, plan, tasks, target, review
        self.assertEqual(list(state(at, "_results", {})), results_keys)        # the live results are not touched
        self.assertEqual([b for b in html().split("cv-card") if "data-career" in b], cards_before)
        at.button(key="whatif_reset").click().run()
        self.assertNotIn("_whatif", at.session_state)
        self.assertIsNone(at.selectbox(key="whatif_skill").value)
        self.assertFalse([e for e in at.get("html") if 'class="cv-matrix cv-wi"' in e.proto.body])

    def test_angular_table_names_both_roles(self):
        at = go(start(example="cs"), CAREERS)
        at.selectbox(key="whatif_skill").select("Angular").run()
        at.button(key="whatif_run").click().run()
        table = next(e.proto.body for e in at.get("html") if 'class="cv-matrix cv-wi"' in e.proto.body)
        before, after = direct(CS), direct(CS + ["Angular"])
        for role, tag in (("IT Consultant / Business Analyst", "Enters your top 3"), ("Systems Administrator",
                                                                                        "Leaves your top 3")):
            self.assertIn(f'{role} <span class="cv-wi-tag', table)
            self.assertIn(tag, table)
            self.assertIn(f"<td>{ah.fit_cell(before[role])}", table)
            self.assertIn(f"<td>{ah.fit_cell(after[role])}", table)

    def test_stale_results_are_dropped(self):
        at = go(start(example="data"), CAREERS)
        at.selectbox(key="whatif_skill").select("data models").run()
        at.button(key="whatif_run").click().run()
        at.selectbox(key="whatif_skill").select("Angular").run()                 # another skill: old answer goes
        self.assertFalse([e for e in at.get("html") if 'class="cv-matrix cv-wi"' in e.proto.body])
        at.button(key="whatif_run").click().run()
        self.assertTrue([e for e in at.get("html") if 'class="cv-matrix cv-wi"' in e.proto.body])
        studio_send(go(at, SKILLS), DATA + ["Cisco"])                            # the real profile changes
        at = go(at, CAREERS)
        self.assertNotIn("_whatif", at.session_state)
        self.assertFalse([e for e in at.get("html") if 'class="cv-matrix cv-wi"' in e.proto.body])

    def test_a_failure_leaves_the_live_results_usable(self):
        real = ah.what_if

        def broken(*a, **k):
            raise RuntimeError("test")
        ah.what_if = broken
        try:
            at = go(start(example="data"), CAREERS)
            at.selectbox(key="whatif_skill").select("data models").run()
            at.button(key="whatif_run").click().run()
            self.assertFalse(at.exception)
            self.assertEqual([w.value for w in at.warning],
                             ["The simulation could not be run just now. Your careers above are unchanged."])
            self.assertEqual(len(keys(at, "gaps_")), 3)                          # the three cards still work
            at.button(key="gaps_1").click().run()
            self.assertEqual(at.title[0].value, "My skill gaps")
        finally:
            ah.what_if = real

    def test_no_skill_left_to_try(self):
        table = ah.skill_table(ASSETS["features"])
        self.assertEqual(ah.what_if_options(list(table.label), table, ASSETS), [])


if __name__ == "__main__":
    unittest.main()
