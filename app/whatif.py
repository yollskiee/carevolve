"""'What if I learn this skill?' on My careers (17 Dec 2026, final improvement 5; RO3).

A small section, closed at first, under the three career cards and their actions. The student picks one skill they do
not have (the same list and names as the search box, less their own and implied skills) and presses Simulate impact.
The app's own engine is run on two copies of the skills, as they are and with that skill added
(app_helpers.what_if), and each broad IT role is compared with itself: the roles in either top 3, with the fit now,
the fit with the skill and the change in percentage points, and which role would enter or leave the top 3.

It is a model comparison only. The student's skills, results, target career, learning plan, resume review, practice
marks and career report do not change: the comparison lives in this session's state under its own key, is dropped as
soon as the chosen skill or the student's skills change, and is worked out only when the button is pressed. If it
fails, a message says so and the rest of the screen keeps working.
"""
import streamlit as st

import common
import ui
from carevolve import services as ah
from state.keys import WHATIF_KEY

SKILL = "whatif_skill"     # the skill chosen (a selectbox; Streamlit forgets it when the student leaves the screen)
RESULT = WHATIF_KEY        # {"profile": skills as a sorted tuple, "skill": label, "res": ... or "error": True}
INTRO = "See how adding one skill could change your estimated role fit. Your profile stays the same."
CAUTION = ("This compares two model estimates. A higher fit does not guarantee a job, and it does not show that "
           "learning the skill would lead to one. The 7 role fits share 100%, so when one rises others fall. The "
           "2027 market projections do not change.")


def _profile():
    return tuple(sorted(common.skills()))


def _simulate():
    """Simulate impact: run the engine on the two copies (only now, when the student asks)."""
    label = st.session_state.get(SKILL)
    if not label:
        st.session_state.pop(RESULT, None)
        return
    out = {"profile": _profile(), "skill": label}
    try:
        out["res"] = ah.what_if(list(common.skills()), label, common.load_assets())
    except Exception:                      # never break the live results: say so and keep the screen usable
        out["error"] = True
    st.session_state[RESULT] = out


def _reset():
    st.session_state.pop(RESULT, None)
    st.session_state[SKILL] = None


def current():
    """The comparison for the skill now chosen and the student's skills now, or None (a stale one is dropped)."""
    out = st.session_state.get(RESULT)
    if out and (out["profile"] != _profile() or out["skill"] != st.session_state.get(SKILL)):
        st.session_state.pop(RESULT, None)
        return None
    return out


def render():
    with st.expander("What if I learn this skill?", icon=":material/science:"):
        with st.container(key="cv-whatif"):
            st.markdown(INTRO)
            options = ah.what_if_options(common.skills(), common.load_skill_table(), common.load_assets())
            if not options:
                st.info("There is no skill left to try: you have, or your skills imply, every skill Carevolve knows.",
                        icon=":material/info:")
                st.session_state.pop(RESULT, None)
                return
            if st.session_state.get(SKILL) not in options:
                st.session_state[SKILL] = None
            st.selectbox("A skill you do not have yet", options, key=SKILL, index=None, format_func=ah.search_name,
                         placeholder="Type to search, for example Docker",
                         help="Your own skills, and the skills they imply, are left out.")
            chosen = st.session_state.get(SKILL)
            with st.container(key="cv-whatif-actions", horizontal=True, vertical_alignment="center"):
                st.button("Simulate impact", key="whatif_run", type="primary", icon=":material/play_arrow:",
                          disabled=not chosen, on_click=_simulate)
                st.button("Reset simulation", key="whatif_reset", type="tertiary", icon=":material/restart_alt:",
                          on_click=_reset)
            out = current()
            if not out:
                if not chosen:
                    st.caption("Choose a skill, then press Simulate impact.")
                return
            if out.get("error"):
                st.warning("The simulation could not be run just now. Your careers above are unchanged.",
                           icon=":material/error:")
                return
            res = out["res"]
            st.markdown(ah.what_if_summary(res))
            st.html(ui.what_if_table(res))
            st.caption(CAUTION)
