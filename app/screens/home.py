"""Screen: Home (Phase 10 redesign, RO3; simplified on 12 Dec 2026; film replaced on 26 Dec 2026).

The welcome page: one headline, one sentence and the two ways in (get started, or try an example student), beside it
one real result (the example data science student's best fit, worked out by the app itself), then the screens in a few
words and the facts behind the app, read from the project. Methods and test results are on About. The sections below
the welcome rise into view (assets/motion.js).
"""
import streamlit as st

import common
import ui
from common import ah


@st.cache_resource(show_spinner=False)
def example_card():
    """The example student's best fit. Shared by every visitor: it is the app's own example, not anyone's skills
    (those stay in the student's own session, see state/results.py)."""
    a = common.load_assets()
    skills = list(ah.EXAMPLES[ah.EXAMPLE_KEYS["data"]])
    return ah.career_cards(common.rec.recommend(skills, a), skills, a)[0]

a = common.load_assets()
table = common.load_skill_table()
info = a["spec_info"]
lk = a["other_jobs"]
first, last = a["period"]

with st.container(key="cv-hero"):
    welcome, example = st.columns([1.35, 1], gap="large", vertical_alignment="center")
    with welcome:
        # one heading in two lines ("next step." on its own line); the sentence breaks after "skills" where there is room
        st.html('<div class="cv-hero-copy"><h1>Find your <em>next step.</em></h1>'
                '<p><span>Discover careers that match your skills</span> <span>and learn what to develop next.</span></p></div>')
        with st.container(key="cv-hero-actions", horizontal=True):
            start = st.button("Get started", type="primary", icon=":material/arrow_forward:", key="home_start")
            # at once in an empty session; over the student's own skills or plan the dialog asks first (17 Dec 2026)
            st.button("Try an example", icon=":material/person:", key="home_example",
                      help=f"See the results of an example {common.EXAMPLE_ON_HOME.lower()}.",
                      on_click=common.example_pressed, args=(common.EXAMPLE_ON_HOME, "screens/my_careers.py"))
        st.html('<p class="cv-hero-note">Runs on this computer. Nothing you enter is saved.</p>')
    with example, st.container(key="cv-hero-example"):
        name = ah.EXAMPLE_KEYS["data"]
        card = example_card()
        st.html(f'<p class="cv-label">Example result · {ui.esc(name.lower())}</p>'
                + ui.career_card(card, list(card["reasons"]) or [lab for lab, _ in card["asks"]][:2],
                                 from_reasons=bool(card["reasons"])))

if start:
    st.switch_page("screens/my_skills.py")

body = st.container(key="cv-home-body")       # the sections under the welcome, at the working screens' width

# ---------------------------------------------------------------- the four screens
body.html(ui.section("How it works"))
STEPS = [
    ("glass-skills.webp", "1", "Add your skills", "Pick them, or upload your resume.", "screens/my_skills.py", "My skills"),
    ("glass-career.webp", "2", "See careers that fit", "Your top 3 IT careers and their demand.", "screens/my_careers.py",
     "My careers"),
    ("glass-gap.webp", "3", "Know what to learn", "The skills to learn next, most useful first.",
     "screens/my_skill_gaps.py", "My skill gaps"),
    ("glass-other.webp", "more", "Look beyond IT", "Other jobs that use your skills.", "screens/other_jobs.py",
     "Jobs beyond IT"),
]
for col, (img, step, title, text, target, link) in zip(body.columns(4, gap="medium"), STEPS):
    with col:
        with st.container(key=f"cv-tile-{step}"):
            st.html(f'<div class="cv-tile"><div class="cv-tile-ico"><img src="{ui.static(img)}" alt="" width="36" height="36">'
                    f'</div><h3>{ui.esc(title)}</h3><p>{ui.esc(text)}</p></div>')
            st.page_link(target, label=link, icon=":material/arrow_forward:")

# ---------------------------------------------------------------- the facts behind it
body.html(ui.section("Built on real job ads"))
body.html(ui.stats([(f"{a['ads']:,}", f"IT job ads, {first[:4]} to {ah.month_text(last)}"),
                    (f"{len(table)}", "skills to choose from"),
                    (f"{len(info)}", f"IT careers in {info.role.nunique()} roles"),
                    (f"{len(lk['table'])}", "jobs beyond IT")], "cv-home-facts"))
body.html('<div class="cv-labels">' + ui.chip("Job ads: Luxembourg (ADEM)", "cv-lux")
          + ui.chip("Job groups: Malaysia's MASCO 2020", "cv-my") + "</div>")
body.page_link("screens/about.py", label="About the data and its limits", icon=":material/info:")
