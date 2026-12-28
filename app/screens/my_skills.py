"""Screen 1: My skills (Phase 9 Step 1; redesigned in Phase 10 and simplified on 12 Dec 2026, RO3).

Two ways to build the profile, one at a time (the "Select skills | Upload resume" switch):
- Select skills: the skill studio (instant search that also knows everyday names such as HTML or Excel, filters by
  type of skill and area, the most asked-for skills first);
- Upload resume: the optional resume pane (resume_card.py): upload or paste, review the skills found, add the ones
  confirmed.
Both change the same list (common.py), shown on the right in "Your profile" with the skill mix, the progress to the
6 skills the careers need (as before), the "Your skills" box (type to add, x to remove) and Clear all skills. An
example student is a secondary action next to the switch.

Both panes are always drawn and the one not chosen is hidden by the page's style: switching keeps the studio's search
text and filters, and a file received or a review waiting is handled whichever pane is shown.

15 Dec 2026 (master prompt improvements 4 and 5): skills have recognisable names (carevolve/domain/skill_names.py), with the job
data's names listed under "Why 6 skills?"; after a resume import, "See my careers" shows once per screen size (in the
resume pane on a phone, in the profile panel on a wider screen).
"""
import streamlit as st

import common
import resume_card
import ui
from common import ah, sn

MODES = ["Select skills", "Upload resume"]
ICONS = {"Select skills": ":material/checklist:", "Upload resume": ":material/upload_file:"}
MODE_WIDGET = "skills_mode"

assets = common.load_assets()
table = common.load_skill_table()


def remember_mode():
    st.session_state[common.MODE_KEY] = st.session_state[MODE_WIDGET]


with ui.header("skills", "My skills", "Select your skills or upload your resume.", step="Step 1 of 3",
               image="glass-skills.webp"):
    pass

left, profile = st.columns([1.75, 1], gap="large")
with left:
    with st.container(key="cv-skills-left"):
        # the switch keeps its choice when the student moves between screens (Streamlit forgets a widget's state
        # when its screen is left); a resume review waiting opens on "Upload resume"
        if MODE_WIDGET not in st.session_state:
            st.session_state[MODE_WIDGET] = ("Upload resume" if resume_card.pending()
                                             else st.session_state.get(common.MODE_KEY, MODES[0]))
        # the switch, then an example student as a secondary action; the example's narrow panel opens over this
        # column, so "Your profile" (and its "See my careers" button) stays in view and can be pressed at once
        with st.container(key="cv-skills-bar", horizontal=True, vertical_alignment="center"):
            mode = st.radio("How to add your skills", MODES, key=MODE_WIDGET, horizontal=True,
                            label_visibility="collapsed", format_func=lambda m: f"{ICONS[m]} {m}", on_change=remember_mode)
            with st.popover("Try an example", icon=":material/person:"):
                example = st.selectbox("Example student", list(ah.EXAMPLES), key="example_choice")
                st.caption(" · ".join(sn.name(s) for s in ah.EXAMPLES[example]))
                # choosing here changes nothing; over the student's own work this button asks first (17 Dec 2026)
                st.button("Use these skills", on_click=common.example_pressed, args=(example,), icon=":material/check:",
                          key="use_example", type="primary")
        hidden = "upload" if mode == MODES[0] else "select"
        # one "See my careers" per screen size: with the resume pane shown on a phone (stacked layout), the pane's
        # button after an import is the one in reach, so the profile panel's (far below) is hidden meanwhile
        phone = ('@container cv-main (max-width: 760px) { [data-testid="stMain"]:has(.st-key-resume_to_careers) '
                 '.st-key-to_careers { display: none !important; } }') if hidden == "select" else ""
        st.html(f'<style>.st-key-cv-pane-{hidden}, [data-testid="stLayoutWrapper"]:has(> .st-key-cv-pane-{hidden}) '
                f'{{ display: none !important; }} {phone}</style>')
        with st.container(key="cv-pane-select"):
            ui.skill_studio(common.load_catalogue(), common.skills(), common.studio_seq(), key=common.STUDIO_KEY)
        with st.container(key="cv-pane-upload"):
            resume_card.render()

with profile:
    with st.container(key="cv-sticky"):
        with st.container(key="cv-panel-profile"):
            n = len(common.skills())
            ready, message = ah.readiness(n)
            st.html(ui.mix_ring(common.skills(), table, title="Your profile"))
            st.progress(min(n / ah.MIN_SKILLS, 1.0), text=message)
            if st.button("See my careers", type="primary", icon=":material/arrow_forward:", disabled=not ready,
                         key="to_careers", width="stretch"):
                st.switch_page("screens/my_careers.py")
            common.sync_picker()
            st.multiselect(
                "Your skills",
                ah.picker_options(table),
                format_func=ah.search_name, select_all=False,          # everyday names in brackets, e.g. Use markup languages (HTML)
                key=common.PICKER_KEY,
                on_change=common.picker_changed,
                placeholder="Type to add a skill",
                help="Type to add a skill, or press × to remove one. The same list as the skills you select or upload.",
            )
            if common.skills():
                st.button("Clear all skills", on_click=common.clear_all_pressed, key="clear_all",
                          icon=":material/delete:", type="tertiary", help="Asks first: this also resets your learning plan.")
            notes = ah.implied_notes(common.skills(), assets)
            if notes:
                st.info("We also count " + "; ".join(
                    f"**{sn.name(added)}**, because you know {', '.join(common.my_name(b) for b in because)}"
                    for added, because in notes) + ".", icon=":material/add_circle:")
            with st.expander(f"Why {ah.MIN_SKILLS} skills? Which languages?"):
                # the broad role, not the specific career (17 Dec 2026; 08_sensitivity_careers_by_skills.csv: 90.1%
                # with 6-8 skills, 93.2% with 9 or more; the specific career is a separate test, see About)
                st.caption(f"**Why {ah.MIN_SKILLS}?** {ah.SIX_SKILLS_TEXT} {ah.SIX_SKILLS_CAREER}")
                st.caption("**Languages:** only English skills can be chosen. The job ads come from Luxembourg, so French, "
                           "German and Luxembourgish were left out, and other languages such as Malay do not appear in "
                           "the data.")
                formal = [f"{sn.name(s)} = *{sn.formal(s)}*" for s in common.skills() if sn.renamed(s)]
                st.caption("**Names:** Carevolve uses everyday names. The job data uses the European ESCO names"
                           + (f"; yours: {'; '.join(formal)}." if formal else ", for example *use spreadsheets software* "
                              "for Spreadsheets."))
