"""Screen: Home (Phase 10 redesign, RO3; simplified on 12 Dec 2026).

The welcome page: one headline, one sentence and the two ways in (get started, or try an example student), the four
screens in a few words, and the facts behind the app, read from the project (number of ads, skills, careers and
occupations). Methods and test results are on About.

Since 14 Dec 2026 the welcome fills the window from edge to edge. Since 16 Dec 2026 (the user's approved Homepage V3
design) a 25-second silent film fills it behind the top bar and the text: the student on the right, the left side
fading into deep forest green behind the headline, light waves under the buttons, and a seek bar, Pause/Play and the
time along the bottom. During the laptop close-up the film moves to the right of the headline, so the words on the
laptop stay readable. On a tablet held upright or a phone the text comes first and the whole film below it. The page
scrolls normally and the sections below rise into view (assets/motion.js, which also plays, pauses and frames the
film); with reduced motion the film waits on its first frame until the student presses Play.
"""
import streamlit as st

import common
import ui
from common import ah

a = common.load_assets()
table = common.load_skill_table()
info = a["spec_info"]
lk = a["other_jobs"]
first, last = a["period"]

with st.container(key="cv-hero"):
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
    # the film last in the page order, so the keyboard reaches the two buttons before the film's controls; theme.css
    # draws it behind everything else in the welcome (or below the text on a tablet or phone)
    st.html(ui.hero_film())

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
