"""Carevolve: career suggestions and skill gaps for students (Phase 9 prototype, RO3; redesigned in Phase 10).

Run it from the project folder:
    .venv/bin/python -m streamlit run app/Home.py
It opens in the browser at http://localhost:8501 and runs on this computer only (.streamlit/config.toml).
"""
import sys
from pathlib import Path

import streamlit as st

# The tab icon is a file stored with the app: a Material icon name here would make the browser fetch the icon
# from Google's font server, the only request that would leave this computer (found on 10 Dec 2026).
st.set_page_config(page_title="Carevolve", page_icon=str(Path(__file__).resolve().parent / "assets" / "favicon.png"),
                   layout="wide")

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:     # `streamlit run` adds it, but the AppTest runner does not
    sys.path.insert(0, str(APP_DIR))

import common  # noqa: E402  (after set_page_config, which must be the first Streamlit call)
import ui  # noqa: E402

pages = [
    st.Page("screens/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("screens/my_skills.py", title="My skills", icon=":material/checklist:"),
    st.Page("screens/my_careers.py", title="My careers", icon=":material/work:"),
    st.Page("screens/my_skill_gaps.py", title="My skill gaps", icon=":material/trending_up:"),
    st.Page("screens/other_jobs.py", title="Jobs beyond IT", icon=":material/travel_explore:",
            visibility="hidden"),     # reached from My skill gaps and Home (UI review, finding 8)
    st.Page("screens/about.py", title="About", icon=":material/info:"),
]
# The full logo in the top bar on every screen (given a second, small icon image, Streamlit shows only that icon
# when there is no sidebar, which is now always the case on a computer).
st.logo(str(APP_DIR / "static" / "logo.png"), size="large")
page = st.navigation(pages, position="top")
# Streamlit puts a loading message where it is needed only on the first run (models not yet loaded): in a fixed
# slot of its own, so the elements after it keep their place and the page is updated, not rebuilt, on each run.
common.drop_stale_results()
with st.container(), common.database_errors():
    common.load_assets()
common.consume_studio()        # a change made in the skill studio, before anything is drawn
common.on_screen(page.title)   # a request to confirm made on another screen is dropped (17 Dec 2026)
common.apply_example_link()
common.go_on()                 # after "Try an example" on the homepage: open My careers
ui.inject()
common.show_flash()
common.confirm_pending()       # the dialog that asks before work is thrown away, while a request waits
with common.database_errors():
    page.run()
if page.title != "Home":       # the homepage is the full-screen welcome; the other screens end with the data note
    common.footer()
