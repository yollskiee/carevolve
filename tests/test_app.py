"""Tests for the Carevolve prototype (Phase 9; screens redesigned in Phase 10). Run from the project folder:

    .venv/bin/python -m unittest discover -s tests -v

The screen tests use Streamlit's AppTest, which runs the app without a browser. AppTest cannot click inside the two
parts drawn in the browser (the skill studio and the career demand explorer): the tests read what Python sends them
and, for the studio, send back what it sends when a student clicks skills (studio_send). The clicks themselves were
checked in a real browser.
"""
import html
import json
import re
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit.testing.v1.app_test as app_test_module  # noqa: E402
from streamlit.runtime.memory_media_file_storage import MemoryMediaFileStorage  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from carevolve import services as ah  # noqa: E402
from carevolve import engine as rec  # noqa: E402

APP = str(ROOT / "app" / "Home.py")
ASSETS = rec.load_app_assets()


def start(**query):
    """Open the app (on its homepage since Phase 10) and go to My skills, where a student starts."""
    at = home(**query)
    return at.switch_page("screens/my_skills.py").run()


def home(**query):
    at = AppTest.from_file(APP, default_timeout=120)
    for k, v in query.items():
        at.query_params[k] = v
    return at.run()


def studio_catalogue(at):
    """The skills the skill studio on My skills offers (what Python sends it)."""
    return json.loads(at.get("component_instance")[0].proto.json_args)["catalogue"]


def studio_send(at, skills):
    """What the skill studio sends when the student clicks skills in it: the whole list and the next sequence number."""
    try:
        seq = at.session_state["_studio_seq"] + 1
    except KeyError:
        seq = 1
    at.session_state["studio"] = {"skills": list(skills), "seq": seq}
    return at.run()


def demand_charts(at):
    """Demand charts on a screen: the career charts students can explore (an iframe each, Phase 10) and the small charts."""
    explorers = [f for f in at.get("iframe") if "demand-explorer" in f.proto.srcdoc]
    return len(explorers) + len(at.get("vega_lite_chart"))


def assert_clean(tc, at):
    """No error and no warning box on the screen (for example Streamlit's widget-state warnings)."""
    tc.assertFalse(at.exception, [e.value for e in at.exception])
    tc.assertEqual([w.value for w in at.warning], [])


def to_careers(at):
    return at.button(key="to_careers")


# Since the 12 Dec 2026 redesign the career and job cards are drawn as HTML (ui.career_card, ui.job_card_head); each
# card names its career or job, rank, role and fit in data attributes, which these read.
CAREER_CARD = re.compile(r'<article class="cv-rank[^"]*" data-rank="(\d+)" data-name="([^"]*)" data-role="([^"]*)" '
                         r'data-fit="([^"]*)"')
JOB_CARD = re.compile(r'<article class="cv-job" data-rank="(\d+)" data-name="([^"]*)"')
JOB_ASKS = re.compile(r'<div class="cv-asks" data-job="(\d+)"[^>]*>(.*?)<p class="cv-foot">', re.S)   # data-skills since 15 Dec


# The career report (15 Dec 2026): a download button's file is kept in the media store of the AppTest run that drew
# it. The store of the last run is remembered here, so tests can open the report (and read its text with the standard
# library, which also works on Python 3.9 without pypdf).
# One store list for the whole test run, kept on Streamlit's module, so that this file imported under two names
# (test_app and tests.test_app) still reads the same store.
_LAST_MEDIA = getattr(app_test_module, "_carevolve_last_media", None)
if _LAST_MEDIA is None:
    _LAST_MEDIA = app_test_module._carevolve_last_media = []

    class _MediaStore(MemoryMediaFileStorage):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            _LAST_MEDIA[:] = [self]

    app_test_module.MemoryMediaFileStorage = _MediaStore


def report_bytes(url=None):
    """The PDF behind a download button of the last run (by its url), or the last PDF of that run."""
    if not _LAST_MEDIA:
        return None
    files = _LAST_MEDIA[0]._files_by_id
    if url:
        try:
            return _LAST_MEDIA[0].get_file(url.rsplit("/", 1)[-1]).content
        except Exception:
            return None
    pdfs = [f.content for f in files.values() if f.mimetype == "application/pdf"]
    return pdfs[-1] if pdfs else None


def pdf_text(data):
    """The text of a PDF this app wrote, page by page: the strings it shows (hex strings in compressed streams)."""
    pages = []
    for m in re.finditer(rb"stream\n(.*?)\nendstream", data or b"", re.S):
        try:
            content = zlib.decompress(m.group(1)).decode("latin-1")
        except zlib.error:
            continue                                       # a picture
        if " Tj" in content:
            pages.append(" ".join(bytes.fromhex(h).decode("cp1252") for h in re.findall(r"<([0-9a-f]*)> Tj", content)))
    return pages


def html_bodies(at):
    return [e.proto.body for e in at.get("html")]


def career_cards_shown(at):
    """My careers: the career cards, as [(rank, career, role or None for a whole role, fit)]."""
    return [(int(m.group(1)), html.unescape(m.group(2)), html.unescape(m.group(3)) or None, html.unescape(m.group(4)))
            for body in html_bodies(at) for m in CAREER_CARD.finditer(body)]


def job_cards_shown(at):
    """Jobs beyond IT: the occupation cards, as [(rank, occupation)]."""
    return [(int(m.group(1)), html.unescape(m.group(2))) for body in html_bodies(at) for m in JOB_CARD.finditer(body)]


def job_asks_shown(at):
    """Jobs beyond IT: each card's 'Its ads ask for your' chips, as [[(skill, % of its ads)]]."""
    chip = re.compile(r'<span class="cv-chip cv-share" data-share="(\d+)">(.*?)<b>')
    return [[(html.unescape(n), int(v)) for v, n in chip.findall(m.group(2))]
            for body in html_bodies(at) for m in JOB_ASKS.finditer(body)]


def tab_labels(at):
    return [t.label for t in at.tabs]


class Helpers(unittest.TestCase):
    def test_display_name(self):
        self.assertEqual(ah.display_name("use microsoft office"), "Use microsoft office")
        self.assertEqual(ah.display_name("iOS"), "iOS")
        self.assertEqual(ah.display_name("SQL"), "SQL")

    def test_search_name(self):
        """Everyday names where students choose skills (Phase 9 Step 6, case T1-3). Since 15 Dec 2026 (master prompt
        improvement 4) the recognisable name of carevolve/domain/skill_names.py with examples, e.g. 'Markup languages (e.g. HTML)';
        before, the ESCO name and the everyday name, 'Use markup languages (HTML)'."""
        self.assertEqual(ah.search_name("use markup languages"), "Markup languages (e.g. HTML)")
        self.assertEqual(ah.search_name("operating systems"), "Operating systems (e.g. Linux, Windows, macOS)")
        self.assertEqual(ah.search_name("SQL"), "SQL")
        choosable = set(ah.skill_table(ASSETS["features"]).label)
        self.assertTrue(set(ah.EVERYDAY_NAMES) <= choosable, set(ah.EVERYDAY_NAMES) - choosable)

    def test_skill_table(self):
        t = ah.skill_table(ASSETS["features"])
        self.assertEqual(len(t), len(ASSETS["features"]) - len(rec.HIDDEN_LABELS))   # 436: the mislabelled ML skill is hidden
        self.assertNotIn("ML (computer programming)", set(t.label))
        self.assertEqual(t.area.isna().sum(), 0)
        self.assertEqual(list(ah.areas_by_kind(t)), ah.KIND_ORDER)

    def test_examples_are_real_skills(self):
        known = set(ASSETS["features"].label)
        for name, skills in ah.EXAMPLES.items():
            self.assertGreaterEqual(len(skills), ah.MIN_SKILLS, name)
            self.assertTrue(set(skills) <= known, (name, set(skills) - known))

    def test_month_text(self):
        self.assertEqual(ah.month_text("2026-07"), "July 2026")

    def test_readiness(self):
        self.assertFalse(ah.readiness(5)[0])
        self.assertTrue(ah.readiness(6)[0])
        self.assertIn("Choose 6 more", ah.readiness(0)[1])
        self.assertEqual(ah.readiness(4)[1], "4 of 6 skills selected. Choose 2 more to continue.")

    def test_merge_area_choice(self):
        self.assertEqual(ah.merge_area_choice(["a", "x", "b"], ["x", "y"], ["y"]), ["a", "b", "y"])
        self.assertEqual(ah.merge_area_choice(["a", "x"], ["x", "y"], ["x", "y"]), ["a", "x", "y"])

    def test_implied_notes(self):
        self.assertEqual(ah.implied_notes(["SQL Server"], ASSETS), [("SQL", ["SQL Server"])])
        self.assertEqual(ah.implied_notes(["SQL Server", "SQL"], ASSETS), [])


class MySkillsScreen(unittest.TestCase):
    def test_opens_empty(self):
        at = start()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My skills")
        self.assertEqual(at.session_state["skills"], [])
        self.assertTrue(to_careers(at).disabled)                     # careers locked until 6 skills
        self.assertIn("Spreadsheets (e.g. Excel)", at.multiselect(key="picker").options)   # everyday name (15 Dec 2026)

    def test_search_and_implied_skill(self):
        at = start()
        at.multiselect(key="picker").select("SQL Server").select("Python (computer programming)").run()
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], ["SQL Server", "Python (computer programming)"])
        self.assertTrue(any("**SQL**" in i.value for i in at.info))  # "We also count SQL, because you know SQL Server"
        self.assertTrue(to_careers(at).disabled)

    def test_example_student_unlocks_careers(self):
        at = start()
        at.selectbox(key="example_choice").select("Data science student").run()
        at.button(key="use_example").click().run()
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], ah.EXAMPLES["Data science student"])
        self.assertEqual(at.multiselect(key="picker").value, ah.EXAMPLES["Data science student"])
        self.assertFalse(to_careers(at).disabled)
        to_careers(at).click().run()                                 # goes to the careers screen
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My careers")

    def test_studio_adds_to_search_box(self):
        at = start()
        at.multiselect(key="picker").select("English").run()
        offered = {(c["k"], c["a"], c["l"]) for c in studio_catalogue(at)}            # type and area filters
        self.assertTrue({("Technical", "Data & AI", "machine learning"), ("Technical", "Data & AI", "statistics")} <= offered)
        studio_send(at, ["English", "machine learning", "statistics"])
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], ["English", "machine learning", "statistics"])
        self.assertEqual(at.multiselect(key="picker").value, ["English", "machine learning", "statistics"])

    def test_link_with_example_and_clear_all(self):
        at = start(example="network")
        self.assertEqual(at.session_state["skills"], ah.EXAMPLES["Network (netcentric) student"])
        at.button(key="clear_all").click().run()                     # Clear all skills, under "Your skills"
        self.assertEqual(at.session_state["skills"], ah.EXAMPLES["Network (netcentric) student"])   # asks first
        at.button(key="confirm_ok").click().run()                    # (17 Dec 2026: confirmed in a dialog)
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], [])
        self.assertEqual(at.multiselect(key="picker").value, [])

    def test_unknown_example_link_is_ignored(self):
        at = start(example="nonsense")
        assert_clean(self, at)
        self.assertEqual(at.session_state["skills"], [])


def cards_for(key_or_skills):
    skills = ah.EXAMPLES[ah.EXAMPLE_KEYS[key_or_skills]] if isinstance(key_or_skills, str) else key_or_skills
    return ah.career_cards(rec.recommend(skills, ASSETS), skills, ASSETS)


SOFT_ONLY = ["communication", "work in teams", "English", "manage time", "think critically", "show initiative"]


class CareerHelpers(unittest.TestCase):
    def test_masco_rule(self):
        def code(role, group):
            return ah.masco_for_career(role, group, ASSETS)["code"]
        self.assertEqual(code("Software Developer", 3), "2513")         # Web Developer: clear ESCO match (web developer)
        self.assertEqual(code("Software Developer", 4), "2511")         # Data Scientist / ML Engineer: clear (data analyst)
        self.assertEqual(code("Systems Administrator", 2), "2522")      # Database Administrator: weak ESCO match -> its role's group
        self.assertEqual(code("Telecom Network Engineer", 0), "2153")   # role kept whole -> its role's group, even with a clear match
        self.assertEqual(code("Software Developer", -1), "2512")        # no specific career -> its role's group
        m = ah.masco_for_career("Software Developer", 4, ASSETS)
        self.assertEqual((m["title"], m["source"], m["role_code"]), ("Systems analysts", "closest official occupation", "2512"))

    def test_text_helpers(self):
        self.assertEqual(ah.pct_text(0.4), "under 1%")
        self.assertEqual(ah.pct_text(62.4), "62%")
        self.assertEqual(ah.join_words(["a"]), "a")
        self.assertEqual(ah.join_words(["a", "b", "c"]), "a, b and c")
        self.assertEqual(ah.sentence("java and C++"), "Java and C++.")
        self.assertEqual(ah.esco_match_words("loose (best group for it)"), "loose match")
        self.assertEqual(ah.short_name("Java (computer programming)"), "Java")

    def test_data_student(self):
        cards = cards_for("data")
        self.assertEqual([c["rank"] for c in cards], [1, 2, 3])
        self.assertEqual(sorted((c["probability"] for c in cards), reverse=True), [c["probability"] for c in cards])
        first = cards[0]
        self.assertEqual((first["career"], first["role"]), ("Data Scientist / Machine Learning Engineer", "Software Developer"))
        self.assertEqual(first["masco"]["title"], "Systems analysts")
        self.assertEqual(first["demand"]["trend"], "rising")
        self.assertTrue(any("2019" in n for n in first["notes"]))
        self.assertTrue(first["reasons"] and first["asks"] and first["apart"])

    def test_demand_matches_phase7_table(self):
        import pandas as pd
        t = pd.read_csv(ROOT / "reports" / "tables" / "07_specialisation_trends.csv", index_col=0)
        for career, row in t.iterrows():
            d = ah.career_demand(career, ASSETS)
            self.assertAlmostEqual(d["start"], row["share 2015 (%)"], places=2, msg=career)
            self.assertAlmostEqual(d["end"], row["share 2025 (%)"], places=2, msg=career)
            self.assertEqual(d["trend"], row["trend"], career)
            self.assertEqual(list(d["yearly"].year), list(range(2015, 2026)))

    def test_network_student_no_close_call_and_small_role(self):
        """Since 15 Dec 2026 (master prompt improvement 2) there is no "Close call" note: it rested on an untested
        display rule (a second career at least half as likely as the first) and called 59% against 31% close. The
        cards show both fits; the ranking is the same."""
        cards = cards_for("network")
        self.assertEqual(ah.careers_notes(cards), [])
        self.assertEqual([round(c["probability"]) for c in cards[:2]], [53, 31])
        fake = [dict(cards[0], probability=59.0), dict(cards[1], probability=31.0), dict(cards[2], probability=5.0)]
        self.assertEqual(ah.careers_notes(fake), [])
        self.assertFalse(hasattr(ah, "CLOSE_RATIO"))
        telecom = [c for c in cards if c["role"] == "Telecom Network Engineer"][0]
        self.assertTrue(any("Few job ads" in n for n in telecom["notes"]))

    def test_weak_second_and_third(self):
        cards = cards_for("cs")
        self.assertGreater(cards[0]["probability"], 90)
        for c in cards[1:]:
            self.assertLess(c["probability"], ah.WEAK_FIT)
            self.assertIn("weak fit", c["notes"][0])

    def test_soft_skills_only(self):
        cards = cards_for(SOFT_ONLY)
        self.assertEqual(cards[0]["group"], -1)                          # no technical skill: no specific career
        self.assertIsNone(cards[0]["demand"])
        self.assertTrue(any("No role stands out" in n for n in ah.careers_notes(cards)))


class MyCareersScreen(unittest.TestCase):
    def open(self, example=None):
        at = start(**({"example": example} if example else {}))
        at.switch_page("screens/my_careers.py").run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My careers")
        return at

    def test_needs_six_skills(self):
        at = self.open()
        self.assertIn("Add at least 6 skills", at.info[0].value)
        self.assertEqual(career_cards_shown(at), [])
        at.button(key="to_skills").click().run()
        self.assertEqual(at.title[0].value, "My skills")

    def test_data_student(self):
        at = self.open("data")
        cards = career_cards_shown(at)
        self.assertEqual(cards[0], (1, "Data Scientist / Machine Learning Engineer", "Software Developer", "78%"))
        self.assertEqual(len(cards), 3)
        self.assertIn("Malaysian job group: **Systems analysts**", [m.value for m in at.markdown])
        self.assertEqual(demand_charts(at), 3)

    def test_network_student_notes(self):
        """No "Close call" note since 15 Dec 2026; both fits are on the cards, each with its broad role."""
        at = self.open("network")
        self.assertFalse(any("Close call" in i.value or "Telecom Network Engineer" in i.value for i in at.info))
        self.assertEqual([f for *_, f in career_cards_shown(at)][:2], ["53%", "31%"])
        self.assertTrue(any("Few job ads" in c.value for c in at.caption))

    def test_soft_skills_only(self):
        at = start()
        at.multiselect(key="picker").set_value(SOFT_ONLY).run()
        at.switch_page("screens/my_careers.py").run()
        assert_clean(self, at)
        self.assertEqual(len(career_cards_shown(at)), 3)
        self.assertEqual(demand_charts(at), 0)

    def test_skills_to_learn_button(self):
        at = self.open("network")
        at.button(key="gaps_2").click().run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My skill gaps")
        self.assertEqual(at.selectbox(key="gap_career").value, "Telecom Network Engineer")   # the career clicked
        self.assertNotIn("target_career", at.session_state)                                  # used once


class GapHelpers(unittest.TestCase):
    def test_skill_yearly_matches_phase6_outlook(self):
        import pandas as pd
        o = pd.read_parquet(ROOT / "data" / "processed" / "06_outlook_2027.parquet")
        o = o[o.kind == "skill"].set_index("label")
        y = ASSETS["skill_yearly"]
        y25 = y[y.year == 2025].set_index("skill")["share_%"]
        self.assertEqual(len(o), 105)
        self.assertLess((y25.reindex(o.index) - o["share_2025_%"]).abs().max(), 1e-9)   # the chart's 2025 = the outlook's
        self.assertEqual(y.skill.nunique(), 452)

    def test_skill_demand(self):
        d = ah.skill_demand("Python (computer programming)", ASSETS)
        self.assertEqual(list(d["yearly"].year), list(range(2015, 2026)))
        self.assertEqual(d["direction"], "likely higher")
        self.assertIn("likely higher", ah.skill_demand_text(d))
        rare = ah.skill_demand("cyber security", ASSETS)        # forecast only inside its group (too rare in 2015-2022)
        self.assertIsNone(rare["outlook"])
        self.assertIn("no 2027 projection", ah.skill_demand_text(rare))

    def test_category_words(self):
        self.assertEqual(ah.category_badge("Declining")[0], "Still asked for, but losing ground")   # Phase 8 hand-off
        self.assertEqual(set(ah.CATEGORY_WORDS), set(rec.CATEGORY_ORDER))

    def test_gap_items_data_student(self):
        skills = ah.EXAMPLES["Data science student"]
        res = rec.recommend(skills, ASSETS)
        gaps = res["gaps"]["Data Scientist / Machine Learning Engineer"]
        tech, soft = (ah.gap_items(gaps[k], skills, ASSETS) for k in ah.GAP_LISTS)
        self.assertEqual((len(tech), len(soft)), (10, 5))
        self.assertEqual(tech[0]["label"], "data models")
        self.assertEqual(tech[0]["goes_with"], ["statistics", "data mining"])
        self.assertFalse({i["label"] for i in tech + soft} & set(skills))          # nothing the student has
        self.assertEqual([i["career_share"] for i in tech], list(gaps["technical & business"]["share of the career's ads %"]))

    def test_career_options(self):
        cards = cards_for("cs")
        opts = ah.career_options(cards, ASSETS)
        self.assertEqual(len(opts), 17)
        self.assertEqual(list(opts)[:3], [c["career"] for c in cards])            # the top 3 first
        # since 15 Dec 2026 the fit is named with its broad role (master prompt improvement 2)
        self.assertEqual(ah.option_label(opts["Software Engineer (Java / C++)"]),
                         "#1 Software Engineer (Java / C++) · Software Developer role · 96% fit")
        self.assertEqual(ah.option_label(opts["Web Developer"]), "Web Developer · Software Developer role")
        self.assertEqual(ah.option_label(opts["IT Manager"]), "IT Manager")
        soft_only = ah.career_options(cards_for(SOFT_ONLY), ASSETS)              # role-level careers are added too
        self.assertIn("Software Developer", soft_only)
        self.assertEqual(len(soft_only), 17 + 3)


class MySkillGapsScreen(unittest.TestCase):
    def open(self, example=None):
        at = start(**({"example": example} if example else {}))
        at.switch_page("screens/my_skill_gaps.py").run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My skill gaps")
        return at

    def test_needs_six_skills(self):
        at = self.open()
        self.assertIn("Add at least 6 skills", at.info[0].value)
        self.assertEqual(tab_labels(at), [])

    def test_data_student(self):
        at = self.open("data")
        self.assertEqual(at.selectbox(key="gap_career").value, "Data Scientist / Machine Learning Engineer")
        self.assertEqual(tab_labels(at), ["Technical & business skills (10)", "Soft skills & languages (5)"])
        self.assertEqual(len(at.get("vega_lite_chart")), 15)
        self.assertEqual(len(at.get("progress")), 15)
        self.assertIn("**1. Data models**", [m.value for m in at.markdown])

    def test_any_career(self):
        at = self.open("cs")
        at.selectbox(key="gap_career").set_value("Data Scientist / Machine Learning Engineer").run()
        assert_clean(self, at)
        self.assertTrue(any(m.value.startswith("Not in your top 3 careers") for m in at.markdown))
        self.assertIn("**1. Python**", [m.value for m in at.markdown])          # recognisable name (15 Dec 2026)

    def test_small_role_note(self):
        at = self.open("network")
        at.selectbox(key="gap_career").set_value("Telecom Network Engineer").run()
        assert_clean(self, at)
        self.assertTrue(any("so these lists are rough" in i.value for i in at.info))

    def test_role_level_career(self):
        at = start()
        at.multiselect(key="picker").set_value(SOFT_ONLY).run()
        at.switch_page("screens/my_skill_gaps.py").run()
        assert_clean(self, at)
        self.assertEqual(at.selectbox(key="gap_career").value, "Software Developer")
        self.assertTrue(any("Shown for the whole Software Developer role" in i.value for i in at.info))


def jobs_for(key):
    skills = ah.EXAMPLES[ah.EXAMPLE_KEYS[key]]
    return ah.other_job_cards(rec.recommend(skills, ASSETS)["other_jobs"], skills, ASSETS)


class OtherJobHelpers(unittest.TestCase):
    def test_data_student(self):
        jobs = jobs_for("data")
        self.assertEqual([j["occupation"] for j in jobs], ["Socio-economic studies and forecasting",
                                                           "Scientific researcher (natural and physical sciences)", "Actuary (insurance)"])
        first = jobs[0]
        self.assertEqual((first["masco"]["code"], first["masco"]["title"], first["masco"]["strength"]), ("2631", "Economists", "mostly"))
        self.assertEqual(first["asks"][0][0], "statistics")
        self.assertTrue(all(s >= rec.OTHER_MIN_SHARE for j in jobs for _, s in j["asks"]))
        self.assertTrue(all(len(j["asks"]) >= rec.OTHER_MIN_COMMON for j in jobs))
        self.assertEqual(jobs[1]["masco"]["strength"], "mixed")
        self.assertEqual(jobs[1]["masco"]["second_title"], "Physicists and astronomers")

    def test_none_for_cs_student(self):
        self.assertEqual(jobs_for("cs"), [])
        self.assertEqual(ah.other_job_cards(None, [], ASSETS), [])

    def test_masco_strength_text(self):
        jobs = jobs_for("data")
        self.assertNotIn("next is", ah.masco_strength_text(jobs[2]["masco"]))      # clear
        self.assertIn("next is 2111", ah.masco_strength_text(jobs[1]["masco"]))    # mixed

    def test_wide_other_skills(self):
        wide = ah.wide_other_skills(ah.EXAMPLES[ah.EXAMPLE_KEYS["cs"]], ASSETS)
        self.assertEqual(len(wide), 5)
        self.assertEqual(wide[0], ("use microsoft office", 85))                  # in >= 5% of the ads of 85 of the 89
        self.assertEqual([k for _, k in wide], sorted((k for _, k in wide), reverse=True))
        types = ASSETS["features"].set_index("label").skill_type
        self.assertTrue(all(types[lab] in rec.OTHER_TYPES for lab, _ in wide))
        labels = [lab for lab, _ in ah.wide_other_skills(ah.EXAMPLES["Information systems student"], ASSETS, n=10)]
        self.assertNotIn("use microsoft office", labels)                         # the student's own skills are left out
        self.assertNotIn("project management", labels)


class OtherJobsScreen(unittest.TestCase):
    def open(self, example=None):
        at = start(**({"example": example} if example else {}))
        at.switch_page("screens/other_jobs.py").run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "Jobs beyond IT")
        return at

    def test_needs_six_skills(self):
        at = self.open()
        self.assertIn("Add at least 6 skills", at.info[0].value)

    def test_data_student(self):
        at = self.open("data")
        self.assertEqual([n for _, n in job_cards_shown(at)], [j["occupation"] for j in jobs_for("data")])
        md = [m.value for m in at.markdown]
        self.assertIn("Malaysian job group: **Economists**", md)
        # since 15 Dec 2026 a card names the main group only; a mixed match's second group is under View details
        self.assertIn("Malaysian job group: **Biologists, botanists, zoologists and related professionals**", md)
        self.assertTrue(any(v.startswith("- MASCO 2020 code") and "next is" in v and "Physicists and astronomers" in v
                            for v in md))
        self.assertEqual(job_asks_shown(at)[0][:2], [("Statistics", 61), ("SQL", 36)])
        self.assertTrue(any("not a prediction or a suggestion" in c.value for c in at.caption))

    def test_cs_student_sees_none(self):
        at = self.open("cs")
        self.assertEqual(job_cards_shown(at), [])
        none = [i.value for i in at.info if i.value.startswith("None of the 89 other occupations")]
        self.assertEqual(len(none), 1)
        offers = [b.label for b in at.button if (b.key or "").startswith("addwide::")]
        self.assertEqual(offers[:2], ["Microsoft Office · 85 jobs", "Customer service · 67 jobs"])   # names, 15 Dec


class AboutScreen(unittest.TestCase):
    def test_opens_without_skills(self):
        at = start()
        at.switch_page("screens/about.py").run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "About")
        self.assertEqual([h.value for h in at.subheader], ["What is Carevolve?", "How it works", "Data sources",
                                                           "Limitations", "Privacy", "Model performance",
                                                           "Project information", "References"])
        self.assertIn("4.5% to 6.0%", at.info[0].value)                            # Phase 5 Step 6 (DOSM)
        md = " ".join(m.value for m in at.markdown)
        self.assertIn(f"{ASSETS['ads']:,} job ads for 7 IT roles", md)
        self.assertIn("**92%**", md)


if __name__ == "__main__":
    unittest.main()
