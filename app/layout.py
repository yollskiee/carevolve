"""Pieces shared by the screens: the profile menu, the footer and the 'add more skills' stop."""
import logging
from contextlib import contextmanager

import streamlit as st

from carevolve import services as ah
from carevolve.data import store
from carevolve.domain import skill_names as sn
from state.confirm import clear_all_pressed
from state.plan import plan_size
from state.profile import my_name
from state.results import load_assets
from state.session import plan, skills


@contextmanager
def database_errors():
    """A database that cannot be used: say so and offer to try again. The details go to the log only."""
    try:
        yield
    except (store.Unavailable, store.OutOfDate) as error:
        logging.getLogger("carevolve.app").exception("database unavailable")
        if isinstance(error, store.OutOfDate):
            message = "The data is newer than this app. Rebuild it (docker compose up --build), then try again."
        else:
            message = ("Carevolve cannot reach its database. Check that it is running (docker compose up), "
                       "or see docker compose logs app, then try again.")
        st.error(message, icon=":material/cloud_off:")
        st.button("Try again", icon=":material/refresh:", key="database_retry")     # any press runs the page again
        st.stop()


# ---------------------------------------------------------------- layout
# Nothing is drawn in Streamlit's sidebar (since 14 Dec 2026). The profile used to sit there on every screen but Home;
# Streamlit 1.50 keeps a sidebar open once it has been shown with the top menu, so after visiting another screen the
# homepage got an empty sidebar that pushed it to the right. On a phone Streamlit still puts the menu in a side panel.
def profile_menu():
    """The student's skills and learning plan, in a small menu on the right of a result screen's header: what the
    results are worked out from, a way back to edit them, and Clear all skills (also on My skills)."""
    s, n = skills(), plan_size()
    with st.popover("Your profile", icon=":material/person:"):
        st.markdown(f"**Your skills ({len(s)})**")
        if s:
            st.caption(" · ".join(my_name(x) for x in s))
        else:
            st.caption("None yet: start on *My skills*.")
        with st.container(key="cv-profile-actions", horizontal=True, vertical_alignment="center"):
            st.page_link("screens/my_skills.py", label="Edit my skills", icon=":material/checklist:")
            if s:
                st.button("Clear all skills", on_click=clear_all_pressed, key="clear_all", icon=":material/delete:",
                          type="tertiary", help="Asks first: this also resets your learning plan.")
        st.divider()
        st.markdown(f"**Learning plan ({n})**")
        if n:
            st.caption(" · ".join(sn.name(x) for labels in plan().values() for x in labels))
        else:
            st.caption("Empty. Save skills to learn on *My skill gaps*.")


def footer():
    """Where the data come from, and that this is a prototype: the foot of every screen but Home."""
    a = load_assets()
    with st.container(key="cv-footer"):
        st.caption(f"Data: {a['ads']:,} IT job ads from Luxembourg (ADEM), {a['period'][0][:4]} to "
                   f"{ah.month_text(a['period'][1])}. A student prototype, not professional career advice.")


def locked(what):
    """The message and button on a results screen when the student has fewer than 6 skills."""
    n = len(skills())
    need = ah.MIN_SKILLS - n
    st.info(f"Add at least {ah.MIN_SKILLS} skills to see {what} ({'no skills yet' if not n else f'{need} more needed'}).",
            icon=":material/lock:")
    if st.button("Go to My skills", type="primary", icon=":material/arrow_back:", key="to_skills"):
        st.switch_page("screens/my_skills.py")
    footer()               # the screen stops here, before Home.py draws the footer
    st.stop()
