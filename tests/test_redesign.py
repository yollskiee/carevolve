"""Tests of the Phase 10 redesign (RO3): the homepage, the skill studio's link to the student's list, the learning
plan, the career demand explorer, the comparison views, the evidence views, the empty state of Jobs beyond IT, the About
story, and the page files (nothing is loaded from the internet).

Run with the other tests:   .venv/bin/python -m unittest discover -s tests

The results themselves (careers, fits, skill gaps, jobs beyond IT) are checked by test_app.py, test_functional.py and
test_simulated_profiles.py, which run on the redesigned screens. AppTest cannot click inside the studio or the
explorer (they are drawn in the browser); these tests read what Python sends them, and the studio's messages are sent
the way the studio sends them (test_app.studio_send). The clicks themselves were checked in a real browser.
"""
import json
import re
import sys
import unittest
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_app import (ASSETS, ROOT, ah, assert_clean, demand_charts, home, rec, start, studio_catalogue,  # noqa: E402
                      studio_send)
from src import skill_names as sn  # noqa: E402

APP_DIR = ROOT / "app"
DATA = ah.EXAMPLES["Data science student"]
CS = ah.EXAMPLES["Second-year computer science student"]
CAREERS, GAPS, JOBS, ABOUT = ("screens/my_careers.py", "screens/my_skill_gaps.py", "screens/other_jobs.py",
                              "screens/about.py")
FIGURES = ah.research_figures(ROOT / "models")


def go(at, page):
    return at.switch_page(page).run()


def bodies(at):
    """The HTML the screen draws with st.html (comparison cards, evidence, story)."""
    return [e.proto.body for e in at.get("html")]


def explorers(at):
    return [f for f in at.get("iframe") if "demand-explorer" in f.proto.srcdoc]


def explorer_data(frame):
    return json.loads(re.search(r"const DATA = (.*?);\n", frame.proto.srcdoc).group(1))


def keys(at, prefix):
    return [b.key for b in at.button if b.key and b.key.startswith(prefix)]


def cards_for(skills):
    return ah.career_cards(rec.recommend(skills, ASSETS), skills, ASSETS)


def layout(at):
    """The kinds of the screen's top-level parts, in order (what the browser matches when it updates the page)."""
    return [getattr(c, "type", type(c).__name__) for c in at.main.children.values()]


def ids(node, out=None):
    """The ids of every part of the screen; a keyed container's id ends with its key."""
    out = [] if out is None else out
    for c in getattr(node, "children", {}).values():
        pid = getattr(getattr(c, "proto", None), "id", "")
        if isinstance(pid, str) and pid:
            out.append(pid)
        ids(c, out)
    return out


class Navigation(unittest.TestCase):
    """Since 14 Dec 2026: one top bar and no sidebar. Streamlit 1.50 keeps a sidebar open once it has been shown with the
    top menu, so the profile that used to sit there on every screen but Home left an empty sidebar on the homepage after
    a visit to another screen. Nothing is drawn in a sidebar now; the profile is on the screens themselves."""
    ROUND = ["screens/home.py", "screens/my_skills.py", CAREERS, GAPS, JOBS, ABOUT, "screens/home.py"]

    def test_round_trip_twice_keeps_the_skills_and_never_draws_a_sidebar(self):
        at = start(example="data")
        for _ in range(2):
            for page in self.ROUND:
                go(at, page)
                assert_clean(self, at)
                self.assertFalse(at.sidebar.children, page)
                self.assertEqual(at.session_state["skills"], DATA, page)
                notes = " ".join(c.value for c in at.caption)
                on_home = page.endswith("home.py")
                self.assertEqual("not professional career advice" in notes, not on_home, page)    # the footer
                profile = "**Your skills (7)**" in [m.value for m in at.markdown]
                self.assertEqual(profile, page in (CAREERS, GAPS, JOBS), page)                     # "Your profile"
            self.assertEqual([b.key for b in at.button][:2], ["home_start", "home_example"])     # back on Home

    def test_clear_all_from_the_profile_menu(self):
        at = go(start(example="data"), CAREERS)
        at.button(key="clear_all").click().run()
        at.button(key="confirm_ok").click().run()            # since 17 Dec 2026 the dialog asks first
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], [])
        self.assertTrue(any(i.value.startswith("Add at least 6 skills") for i in at.info))         # locked again
        self.assertIn("not professional career advice", " ".join(c.value for c in at.caption))   # footer when locked

    def test_full_logo_in_the_top_bar(self):
        """No icon_image: Streamlit would show only that small icon in the top bar when there is no sidebar."""
        src = (APP_DIR / "Home.py").read_text()
        self.assertRegex(src, r'st\.logo\(str\(APP_DIR / "static" / "logo\.png"\), size="large"\)')
        self.assertNotIn("icon_image", src)
        self.assertNotIn("st.sidebar", "".join(p.read_text() for p in (APP_DIR / "screens").glob("*.py")))
        self.assertNotIn("st.sidebar", (APP_DIR / "common.py").read_text())


class HomePage(unittest.TestCase):
    def test_opens_on_home(self):
        at = home()
        assert_clean(self, at)
        self.assertEqual([b.key for b in at.button], ["home_start", "home_example"])
        self.assertFalse(at.sidebar.children)                                     # nothing in a sidebar (14 Dec 2026)
        self.assertEqual([b.label for b in at.button], ["Get started", "Try an example"])
        text = " ".join(bodies(at))
        for fact in (f"{ASSETS['ads']:,}", ">436<", ">17<", ">89<", "Luxembourg (ADEM)", "MASCO 2020"):
            self.assertIn(fact, text)
        self.assertIn('<figure class="cv-film"', text)       # the film in place of the glass C (15 Dec 2026, test_home_film)
        # since 12 Dec 2026 the method, its range and the note on testing are on About only (AboutStory)

    def test_try_an_example(self):
        at = home()
        at.button(key="home_example").click().run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My careers")
        self.assertEqual(at.session_state["skills"], DATA)
        self.assertTrue(any("Showing the example" in t.value for t in at.toast))
        self.assertTrue(any("You are looking at the example" in b for b in bodies(at)))


class SkillStudio(unittest.TestCase):
    def test_receives_the_list(self):
        at = start(example="data")
        args = json.loads(at.get("component_instance")[0].proto.json_args)
        self.assertEqual(args["selected"], DATA)
        self.assertEqual(args["ack"], 0)
        self.assertEqual(args["kinds"], ah.KIND_ORDER)
        self.assertEqual(args["min_skills"], ah.MIN_SKILLS)
        self.assertEqual(args["colours"], ah.KIND_COLOURS)

    def test_catalogue(self):
        cat = studio_catalogue(start())
        self.assertEqual(sorted(c["l"] for c in cat), sorted(ah.skill_table(ASSETS["features"]).label))   # the 436 skills
        every = {c["l"]: c["e"] for c in cat if c["e"]}
        # the everyday names (HTML, Linux, Excel, contacts) and, since 15 Dec 2026, the examples of src/skill_names.py
        # (Git, Docker, Power BI...), so that a search for a tool finds its broad skill
        want = {lab: ", ".join(w for w in dict.fromkeys([ah.EVERYDAY_NAMES.get(lab, ""), sn.hint_words(lab)]) if w)
                for lab in set(ah.EVERYDAY_NAMES) | {c["l"] for c in cat if sn.HINTS.get(sn.skill_id(c["l"]))}}
        self.assertEqual(every, want)
        self.assertEqual(every["use spreadsheets software"], "Excel")
        self.assertEqual(every["tools for software configuration management"], "Git")
        names = {c["l"]: c["n"] for c in cat}
        self.assertEqual((names["use spreadsheets software"], names["work in teams"]), ("Spreadsheets", "Teamwork"))
        self.assertTrue(all(c["k"] in ah.KIND_ORDER and c["a"] in ah.AREA_ORDER and c["p"] >= 0 for c in cat))

    def test_newest_change_wins(self):
        at = start()
        studio_send(at, ["English", "statistics"])                                 # seq 1
        self.assertEqual(at.session_state["skills"], ["English", "statistics"])
        at.multiselect(key="picker").set_value(["English"]).run()                 # removed in the "Your skills" box
        at.run()
        self.assertEqual(at.session_state["skills"], ["English"])                 # the old studio message does not return
        at.session_state["studio"] = {"skills": ["English", "statistics", "SQL"], "seq": 1}   # a late, older message
        at.run()
        self.assertEqual(at.session_state["skills"], ["English"])
        studio_send(at, ["English", "SQL"])                                        # seq 2
        self.assertEqual(at.session_state["skills"], ["English", "SQL"])
        args = json.loads(at.get("component_instance")[0].proto.json_args)
        self.assertEqual((args["selected"], args["ack"]), (["English", "SQL"], 2))
        assert_clean(self, at)

    def test_unknown_names_are_dropped(self):
        at = studio_send(start(), ["English", "Not a skill"])
        self.assertEqual(at.session_state["skills"], ["English"])

    def test_example_then_studio_keeps_the_list(self):
        """The old screen could lose the list after an example was loaded and the browse area changed."""
        at = start()
        at.selectbox(key="example_choice").select("Data science student").run()
        at.button(key="use_example").click().run()
        studio_send(at, DATA + ["data models"])
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], DATA + ["data models"])
        self.assertEqual(at.multiselect(key="picker").value, DATA + ["data models"])


class LearningPlan(unittest.TestCase):
    def test_save_persist_remove_and_have(self):
        at = go(start(example="data"), GAPS)
        career = at.selectbox(key="gap_career").value
        first = keys(at, "save::")[0]
        label = first.split("::", 2)[2]
        at.button(key=first).click().run()
        assert_clean(self, at)
        self.assertEqual(at.session_state["plan"], {career: [label]})
        self.assertEqual(at.button(key=first).label, "Saved to my plan")
        self.assertIn("**Learning plan (1)**", [m.value for m in at.markdown])     # in "Your profile"

        go(at, CAREERS)                                                            # the plan stays across screens
        self.assertEqual(at.session_state["plan"], {career: [label]})
        go(at, GAPS)
        self.assertEqual(at.selectbox(key="gap_career").value, career)
        self.assertEqual(at.button(key=first).label, "Saved to my plan")

        at.button(key=f"unplan::{career}::{label}").click().run()                 # out of the plan again
        self.assertEqual(at.session_state["plan"], {})
        at.button(key=first).click().run()
        at.button(key=f"have::{label}").click().run()                             # "I have this skill"
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], DATA + [label])
        self.assertEqual(at.session_state["plan"], {})                             # a skill the student has is not a plan
        self.assertNotIn(f"save::{career}::{label}", keys(at, "save::"))           # and no longer a gap

    def test_save_button_keeps_its_kind(self):
        """Saved or not, the button stays the same kind, so the browser keeps the same button and keyboard focus stays
        on it; the saved look comes from the key of the box around it (theme.css, cv-save-on)."""
        at = go(start(example="data"), GAPS)
        first = keys(at, "save::")[0]
        self.assertEqual(at.button(key=first).proto.type, "secondary")
        self.assertTrue(any(i.endswith("cv-save-off-tech-1") for i in ids(at.main)))
        at.button(key=first).click().run()
        self.assertEqual((at.button(key=first).label, at.button(key=first).proto.type), ("Saved to my plan", "secondary"))
        self.assertTrue(any(i.endswith("cv-save-on-tech-1") for i in ids(at.main)))

    def test_editing_skills_keeps_the_rest_of_the_plan(self):
        at = go(start(example="data"), GAPS)
        a, b = keys(at, "save::")[:2]
        at.button(key=a).click().run()
        at.button(key=b).click().run()
        career, la, lb = a.split("::")[1], a.split("::", 2)[2], b.split("::", 2)[2]
        at = go(at, "screens/my_skills.py")
        at.multiselect(key="picker").set_value(DATA + [la]).run()                 # the student adds one saved skill
        self.assertEqual(at.session_state["plan"], {career: [lb]})

    def test_new_student_starts_a_new_plan(self):
        at = go(start(example="data"), GAPS)
        at.button(key=keys(at, "save::")[0]).click().run()
        at.button(key="plan_clear").click().run()
        at.button(key="confirm_ok").click().run()            # since 17 Dec 2026 both ask first, over a plan
        self.assertEqual(at.session_state["plan"], {})
        at.button(key=keys(at, "save::")[0]).click().run()
        at = go(at, "screens/my_skills.py")
        at.selectbox(key="example_choice").select("Web and mobile student").run()
        at.button(key="use_example").click().run()
        at.button(key="confirm_ok").click().run()
        self.assertEqual(at.session_state["plan"], {})


class Careers(unittest.TestCase):
    def test_explorer_draws_the_saved_demand(self):
        at = go(start(example="data"), CAREERS)
        cards = cards_for(DATA)
        frames = explorers(at)
        self.assertEqual(len(frames), 3)
        for card, frame in zip(cards, frames):
            d = explorer_data(frame)
            self.assertEqual(d["career"], card["career"])
            self.assertEqual(d["series"], json.loads(json.dumps(ah.chart_series(card["demand"]))))
            self.assertEqual((d["observed"], d["projected"]), (ah.OBSERVED_COLOUR, ah.PROJECTED_COLOUR))
            self.assertEqual((d["range"], d["method"]), (FIGURES["range"], FIGURES["method"]))
            self.assertEqual(d["series"]["projection"]["year"], 2027)

    def test_compare_views(self):
        at = go(start(example="data"), CAREERS)
        text = " ".join(bodies(at))
        self.assertEqual(text.count('<article class="cv-rank'), 3)
        # since 15 Dec 2026: each card keeps the fit with its broad role, explains it, and puts the projection apart
        self.assertIn("<b>Role fit</b> is a model estimate that compares the 7 broad IT roles for your skills: it is "
                      "not your chance of being hired.", text)
        self.assertIn('<span class="role">Software Developer role</span>', text)
        self.assertIn("A model estimate: out of 100 job ads with skills like yours, about 78 were for the Software "
                      "Developer role.", text)
        self.assertIn('<p class="cv-projline">2027 projection · ', text)
        rows = ah.support_matrix(cards_for(DATA), DATA, ASSETS)
        self.assertEqual(rows[0]["label"], "statistics")
        self.assertEqual((rows[0]["shares"], rows[0]["reason"]), ([67.8, 16.7, 7.4], [True, False, False]))
        self.assertEqual(text.count('<td class="skill">'), len(rows))
        self.assertIn("68%", text)
        self.assertEqual([t.label for t in at.tabs], [f"{c['rank']} · {c['career']}" for c in cards_for(DATA)])

    def test_soft_skills_only_has_no_explorer(self):
        at = go(start(), "screens/my_skills.py")
        at.multiselect(key="picker").set_value(["communication", "work in teams", "English", "manage time",
                                                "think critically", "show initiative"]).run()
        at = go(at, CAREERS)
        assert_clean(self, at)
        self.assertEqual((len(explorers(at)), demand_charts(at)), (0, 0))


class SkillGaps(unittest.TestCase):
    def test_evidence_for_each_priority(self):
        at = go(start(example="data"), GAPS)
        ev = [b for b in bodies(at) if 'class="cv-evidence"' in b]
        self.assertEqual(len(ev), 15)
        self.assertIn("Asked for in 143 of 367 recent Data Scientist / Machine Learning Engineer ads", ev[0])
        self.assertIn("Priority score 0.39", ev[0])
        self.assertEqual(len([e for e in at.expander if e.label == "Why this skill and how to learn it"]), 15)

    def test_career_seen_last_is_kept(self):
        at = go(start(example="cs"), GAPS)
        at.selectbox(key="gap_career").set_value("Web Developer").run()
        go(at, JOBS)
        go(at, GAPS)
        self.assertEqual(at.selectbox(key="gap_career").value, "Web Developer")
        go(at, CAREERS)
        at.button(key="gaps_2").click().run()                                       # a career chosen on My careers wins
        self.assertEqual(at.selectbox(key="gap_career").value, cards_for(CS)[1]["career"])


class JobsBeyondIT(unittest.TestCase):
    def test_compare_one_skill(self):
        at = go(start(example="data"), JOBS)
        jobs = ah.other_job_cards(rec.recommend(DATA, ASSETS)["other_jobs"], DATA, ASSETS)
        box = at.selectbox(key="compare_skill")
        self.assertEqual(box.options, [ah.short_name(s) for s in ah.compare_options(jobs, DATA, ASSETS)])
        self.assertEqual(box.value, "statistics")
        text = " ".join(bodies(at))
        self.assertIn("158 of its 261 recent ads", text)
        self.assertIn("40 of the 89 occupations", text)
        box.set_value(ah.compare_options(jobs, DATA, ASSETS)[1]).run()
        assert_clean(self, at)
        self.assertEqual(len([e for e in at.expander if e.label == "View details"]), 3)

    def test_empty_state_offers_next_steps(self):
        at = go(start(example="cs"), JOBS)
        wide = [lab for lab, _ in ah.wide_other_skills(CS, ASSETS)]
        self.assertEqual(keys(at, "addwide::"), [f"addwide::{lab}" for lab in wide])
        self.assertTrue(any("What you can do next" in b for b in bodies(at)))
        at.button(key=f"addwide::{wide[0]}").click().run()                         # "Already have one of these?"
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], CS + [wide[0]])


class AboutStory(unittest.TestCase):
    def test_journey_sections_and_links(self):
        """About (12 Dec 2026): the student's path as three steps, one quick link per section, the research figures, the
        method and its range, and the note that the app has not been tested with real students (ERC4)."""
        at = go(start(), ABOUT)
        text = " ".join(bodies(at))
        self.assertEqual(text.count('class="cv-journey-step"'), 3)               # skills -> careers -> learning priorities
        # since 15 Dec 2026 the 74% is named as historical forecast tests (master prompt improvement 1)
        for fig in (f"{ASSETS['ads']:,}", ">436<", f"{FIGURES['top3']:.0f}%", f"{FIGURES['coverage']:.0f}%",
                    f"{FIGURES['gap_recall']:.0f}%", f"inside the {FIGURES['range']} prediction intervals",
                    "Historical forecast tests"):
            self.assertIn(fig, text)
        self.assertNotIn("2027 projections: real values", text)
        anchors = [h.proto.anchor for h in at.subheader]
        quick = re.findall(r'class="cv-chip" href="#([a-z-]+)"', text)
        self.assertEqual(quick, anchors)                                          # every section, in order
        self.assertEqual(len(anchors), 8)
        self.assertIn(f"made with {FIGURES['method']}", " ".join(m.value for m in at.markdown))
        self.assertTrue(any("it has not been tested with real students" in c.value for c in at.caption))
        self.assertEqual([e.label for e in at.expander if e.label == "Research objectives"], ["Research objectives"])


class StablePages(unittest.TestCase):
    """A loading message shows only when something is worked out for the first time. It has a fixed slot, so the parts
    after it keep their place: the browser then updates them instead of rebuilding them, and the skill studio keeps
    its search text, keyboard focus and scroll position (found in the browser on 11 Dec 2026)."""

    def test_new_careers_do_not_shift_the_screen(self):
        st.cache_data.clear()                       # so the first run works the careers out ("Finding your careers...")
        at = home()
        at.session_state["skills"] = DATA + ["NoSQL"]
        at = go(at, CAREERS)
        first = layout(at)
        at.run()                                    # the same careers again, now from the cache
        self.assertEqual(layout(at), first)
        self.assertNotIn("empty", first)

    def test_first_model_load_does_not_shift_the_skills_screen(self):
        at = home()
        sys.modules["common"].load_assets.clear()   # as on the first run after the app starts
        at = go(at, "screens/my_skills.py")
        first = layout(at)
        at.run()
        self.assertEqual(layout(at), first)
        self.assertNotIn("empty", first)


class PageFiles(unittest.TestCase):
    FILES = [*sorted((APP_DIR / "assets").glob("*.css")), *sorted((APP_DIR / "assets").glob("*.js")),
             *sorted((APP_DIR / "assets").glob("*.html")), *sorted((APP_DIR / "components").rglob("*.html")),
             APP_DIR / "ui.py", APP_DIR / "resume_card.py", *sorted((APP_DIR / "screens").glob("*.py"))]

    def test_nothing_from_the_internet(self):
        """No web fonts, scripts, styles or images from outside: only the SVG namespace name is a URL."""
        bad = re.compile(r"https?://(?!www\.w3\.org/2000/svg)|@import|fetch\(|XMLHttpRequest|<link\b", re.I)
        found = {p.name: bad.findall(p.read_text(encoding="utf-8")) for p in self.FILES}
        self.assertEqual({k: v for k, v in found.items() if v}, {})

    def test_images_are_stored_with_the_app(self):
        used = set()
        # static("name"), app/static/name, and (since the hologram's static("hologram.webp") went on 15 Dec 2026) any
        # image file named in a string, such as the glass icons that the screens pass to ui.static() from a list
        ref = re.compile(r'static\(["\']([\w.-]+)["\']\)|app/static/([\w.-]+)|["\']([\w-]+\.(?:webp|png|jpe?g|gif|svg))["\']')
        for p in self.FILES:
            used |= {name for found in ref.findall(p.read_text(encoding="utf-8")) for name in found if name}
        self.assertTrue(used)
        self.assertEqual([u for u in sorted(used) if not (APP_DIR / "static" / u).exists()], [])
        self.assertTrue((APP_DIR / "static" / "logo.png").exists())

    def test_layout_rules(self):
        """Layouts follow the width of the content area; an emptied loading slot takes no room; confirmations appear at
        the bottom, clear of the menu and the learning plan. Since 14 Dec 2026: the screens take a share of the window
        (about 92%, About 84%) up to a maximum, not a fixed 1200px, and keep the scroll bar's room, so moving between
        screens never shifts them sideways; the welcome fills the window under the top bar and nothing is pinned. Since
        16 Dec 2026 (Homepage V3) the welcome fills the whole window, behind the translucent top bar."""
        css = (APP_DIR / "assets" / "theme.css").read_text()
        self.assertIn("container: cv-main / inline-size", css)
        self.assertIn("--cv-gutter: max(16px, 4%, calc((100% - 1760px) / 2));", css)
        self.assertIn(':has(.st-key-cv-head-about) { --cv-gutter: max(16px, 8%, calc((100% - 1360px) / 2)); }', css)
        self.assertIn("scrollbar-gutter: stable", css)
        self.assertNotIn("max-width: 1200px", css)
        self.assertIn("background: var(--h-ink); min-height: 100vh; min-height: 100svh;", css)  # the whole window (V3)
        self.assertNotIn("position: sticky; top: 72px", css)                       # the welcome is no longer pinned
        self.assertIn('[data-testid="stEmpty"]:only-child) {\n  display: none;', css)
        self.assertRegex(css, r'\[data-testid="stToastContainer"\] \{ top: auto !important; bottom:')
        self.assertIn('[class*="st-key-cv-save-on-"]', css)

    def test_static_serving_and_reduced_motion(self):
        cfg = (ROOT / ".streamlit" / "config.toml").read_text()
        self.assertRegex(cfg, r"(?m)^\s*enableStaticServing\s*=\s*true")
        self.assertIn("@media (prefers-reduced-motion: reduce)", (APP_DIR / "assets" / "theme.css").read_text())
        self.assertIn("prefers-reduced-motion", (APP_DIR / "assets" / "motion.js").read_text())
        self.assertIn("prefers-reduced-motion", (APP_DIR / "components" / "skill_studio" / "index.html").read_text())


class Helpers(unittest.TestCase):
    def test_skill_mix(self):
        table = ah.skill_table(ASSETS["features"])
        self.assertEqual(ah.skill_mix(DATA, table), [("Technical", 6), ("Business & domain", 0), ("Soft skills", 0),
                                                     ("Languages", 1)])

    def test_gap_evidence(self):
        cards = cards_for(DATA)
        opt = ah.career_options(cards, ASSETS)[cards[0]["career"]]
        res = rec.recommend(DATA, ASSETS)
        item = ah.gap_items(res["gaps"][cards[0]["career"]]["technical & business"], DATA, ASSETS)[0]
        ev = ah.gap_evidence(item, opt, ASSETS)
        self.assertEqual((item["label"], ev["ads"], ev["asking"]), ("data models", 367, 143))
        self.assertAlmostEqual(ev["score"], item["career_share"] / 100 * ev["weight"], places=6)   # the ranker's formula
        self.assertEqual(ev["weight"], ASSETS["ranker"]["category_weight"][item["category"]])

    def test_plan_helpers(self):
        self.assertIn("SQL", ah.owned_labels(["SQL Server"], ASSETS))
        self.assertEqual(ah.plan_pruned({"A": ["SQL", "Python (computer programming)"], "B": ["SQL"]},
                                        ah.owned_labels(["SQL Server"], ASSETS)), {"A": ["Python (computer programming)"]})
        self.assertEqual(ah.plan_pruned(None, []), {})

    def test_occupation_compare(self):
        jobs = ah.other_job_cards(rec.recommend(DATA, ASSETS)["other_jobs"], DATA, ASSETS)
        rows, wide = ah.occupation_compare(jobs, "statistics", ASSETS)
        self.assertEqual((rows[0][0], round(rows[0][1], 1), rows[0][2], rows[0][3]),
                         ("Socio-economic studies and forecasting", 60.5, 158, 261))
        self.assertEqual(wide, 40)

    def test_research_figures(self):
        self.assertEqual((round(FIGURES["top3"]), round(FIGURES["coverage"]), round(FIGURES["gap_recall"])), (92, 74, 31))
        self.assertEqual((FIGURES["method"], FIGURES["range"], FIGURES["role_model"]), ("Theta", "80%", "XGBoost"))


if __name__ == "__main__":
    unittest.main()
