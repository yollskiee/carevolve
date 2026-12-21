"""Screen: My careers (Phase 9 Step 2; redesigned in Phase 10 and simplified on 12 Dec 2026, RO3).

The top 3 IT careers for the student's skills (role model, Phase 7; engine, Phase 8) as three comparable cards: rank,
the career, its broad role and the role's fit ("Software Developer role · 90% fit", with what the fit means beside it),
the career's 2027 projection as a share of Luxembourg IT job ads and its trend (demand, kept apart from the fit), the
student's skills that raised the fit most (its SHAP reasons), and the way to its skill gaps (15 Dec 2026). Under them,
one of the student's skills compared across the three careers (share of each career's recent ads, ★ where it raised
that fit most). Then one career at a time (tabs): its Malaysian job group (MASCO 2020 name; the code under More details),
what its ads ask for, and its demand: the yearly share of IT job ads in Luxembourg 2015-2025 (RO1) and the 2027
projection with its likely range (Theta, the best tested method, RO2), in a chart the student can explore year by year
with the mouse, a finger or the keyboard. The table of the student's skills across the three careers and the reading
notes are optional (expanders). The "Close call" note was removed on 15 Dec 2026 (an untested display rule).

17 Dec 2026 (final improvement 5): under the cards and their actions, "What if I learn this skill?" (closed at first,
whatif.py) compares the estimated fit of each broad role now and with one more skill, on copies of the skills; the
student's profile and the results on this screen do not change.
"""
import streamlit as st

import common
import report
import ui
import whatif
from src import app_helpers as ah
from src import skill_names as sn

a = common.load_assets()
skills = common.skills()
fig = common.figures()

lede = (f"The IT careers that fit your <b>{len(skills)} skills</b> best, learned from {a['ads']:,} job ads in Luxembourg."
        if len(skills) >= ah.MIN_SKILLS else "The IT careers your skills point to, and their demand.")
with ui.header("career", "My careers", lede, step="Step 2 of 3", image="glass-career.webp"):
    common.profile_menu()

if len(skills) < ah.MIN_SKILLS:
    common.locked("your careers")

cards = common.current_result()["cards"]
name = next((k for k, v in ah.EXAMPLES.items() if v == skills), None)
if name:
    st.html(f'<p class="cv-example">{ui.chip("Example", "cv-proj")} You are looking at the example '
            f'<b>{ui.esc(name.lower())}</b>. Use your own skills on <i>My skills</i>.</p>')
for note in ah.careers_notes(cards):
    st.info(note, icon=":material/compare_arrows:")

GROUP_HELP = ("The matching group in MASCO 2020, Malaysia's official list of occupations: look it up on e-MASCO or in "
              "DOSM reports. The code is under More details. It is a name to look up only: the demand on this page comes "
              "from job ads in Luxembourg.")

# ---------------------------------------------------------------- the three careers side by side
rows = ah.support_matrix(cards, skills, a)
for c, col in zip(cards, st.columns(len(cards), gap="medium")):
    # the skills that raised the role's score most (SHAP, at most 3), strongest first; when none, what its ads ask for
    backing = list(c["reasons"]) or [lab for lab, _ in c["asks"]][:2]
    with col:
        with st.container(key=f"cv-rank-{c['rank']}"):
            st.html(ui.career_card(c, backing, from_reasons=bool(c["reasons"])))
            if st.button("Skills to learn", icon=":material/arrow_forward:", key=f"gaps_{c['rank']}", width="stretch",
                         type="primary" if c["rank"] == 1 else "secondary"):
                st.session_state["target_career"] = {"career": c["career"], "role": c["role"], "group": c["group"]}
                st.switch_page("screens/my_skill_gaps.py")
note_col, report_col = st.columns([3, 1.15], gap="medium", vertical_alignment="center")
with note_col:
    st.html('<p class="cv-fit-note"><b>Role fit</b> is a model estimate that compares the 7 broad IT roles for your '
            'skills: it is not your chance of being hired. <b>2027 projection</b> is the career\'s projected share of IT '
            'job ads in Luxembourg.</p>')
with report_col:
    report.actions("careers")

# ---------------------------------------------------------------- what if I learn one more skill? (closed at first)
whatif.render()

# ---------------------------------------------------------------- one skill across the three careers
recent_from, recent_to = a["recent"][:4], ah.month_text(a["period"][1])
everything = ah.support_matrix(cards, skills, a, n=None)
if everything:
    st.html(ui.section("Compare one skill across your top 3", "How often each career's recent ads ask for it."))
    with st.container(key="cv-compare"):
        choices = [r["label"] for r in everything]
        if st.session_state.get("career_compare_skill") not in choices:
            st.session_state["career_compare_skill"] = choices[0]
        pick_col, bars_col = st.columns([1, 1.7], gap="large")
        with pick_col:
            pick = st.selectbox("Your skill", choices, key="career_compare_skill", format_func=sn.name,
                                help="Your skills, the most asked-for first. ★ marks a career whose fit this skill raised "
                                     "most (one of the 3 skills on its card).")
        row = next(r for r in everything if r["label"] == pick)
        with bars_col:
            st.html(ui.skill_across(cards, row, [ah.career_ads(c["role"], c["group"], a) for c in cards])
                    + f'<p class="cv-note">Job ads in Luxembourg, {ui.esc(recent_from)} to {ui.esc(recent_to)}.</p>')

# ---------------------------------------------------------------- one career in detail
st.html(ui.section("Explore a career", "What its ads ask for, and its demand year by year."))
tabs = st.tabs([f"{c['rank']} · {c['career']}" for c in cards])      # "1. " would be read as a markdown list
for c, tab in zip(cards, tabs):
    m, d = c["masco"], c["demand"]
    with tab:
        with st.container(key=f"cv-detail-{c['rank']}"):
            left, right = st.columns([4, 5], gap="large")
            with left:
                st.markdown(f"Malaysian job group: **{m['title']}**", help=GROUP_HELP)
                st.markdown(f"**{ah.fit_text(c['role'], c['probability'])}**")
                if c["asks"]:
                    asks = [f"{sn.name(lab)} ({'in ' if i == 0 else ''}{s:.0f}%{' of its ads' if i == 0 else ''})"
                            for i, (lab, s) in enumerate(c["asks"])]
                    st.markdown(f"**Its ads ask for your:** {ah.join_words(asks)}.")
                if c["apart"]:
                    st.markdown(f"**What sets it apart:** {ah.sentence(c['apart'])}")
                for note in c["notes"]:
                    st.caption(f":material/info: {note}")
            with right:
                if d is not None:
                    st.html('<p class="cv-label">Share of all IT job ads in Luxembourg</p>')
                    ui.demand_explorer(d, c["career"], fig)
                    trend, outlook = ah.demand_text(d)
                    st.caption(f"{trend} {outlook}")
                else:
                    st.caption("Demand is shown for specific careers. Add more technical skills to see one.")
            with st.expander("More details"):
                src = ("its closest official occupation" if m["source"] != "role" else "the official mapping of its role")
                st.markdown(f"- MASCO 2020 code **{m['code']}** ({m['title']}), from {src}.")
                if m["esco_occupation"]:
                    st.markdown(f"- Closest ESCO occupation: {m['esco_occupation']} ({ah.esco_match_words(m['esco_match'])}).")
                if m["code"] != m["role_code"]:
                    st.markdown(f"- The {c['role']} role as a whole: MASCO 2020 code {m['role_code']} ({m['role_title']}).")
                if d is not None:
                    st.markdown(f"- Share of IT job ads by year: {ah.yearly_text(d)}.")
                st.markdown(f"- Skill percentages are from the career's recent ads ({recent_from} to {recent_to}).")
                # also here, because Streamlit's "?" beside the group name cannot be reached with the keyboard
                st.markdown("- The Malaysian job group is a name to look up only: the demand on this page comes from "
                            "job ads in Luxembourg.")

with st.expander("Compare all your skills across the three careers", icon=":material/table_chart:"):
    st.html(ui.support_table(cards, rows, recent_from, recent_to))

with st.expander("How to read this page", icon=":material/help:"):
    st.markdown(
        f"- **Role fit** belongs to the broad IT role (for example *Software Developer role · 90% fit*): out of 100 job "
        f"ads with skills like yours, about this many were for that role. It comes from a model ({fig['role_model']}) "
        f"trained on {a['ads']:,} IT job ads; the three need not add up to 100, because other roles share the rest. It "
        "does not predict your chance of being hired. The career named on the card is the group of that role's job ads "
        "closest to your skills.\n"
        "- **Your skills that raised this fit most** (on each card) are the skills that raised the role's score most "
        "(SHAP values), strongest first.\n"
        "- **Demand** is the career's share of all IT job ads each year, 2015-2025 (green). *Rising* or *falling* means "
        "a steady trend that passed a statistical test; *no clear trend* means the ups and downs could be chance.\n"
        f"- **2027 projection** (violet, dotted): {fig['method']}, the best tested method, with its likely range "
        f"(an {fig['range']} prediction interval). In historical tests, {fig['coverage']:.0f}% of actual values fell "
        "within such intervals. It is a projection from past ads, not a promise.\n"
        "- **Malaysian job group** is the career's MASCO 2020 group, found through the European (ESCO) and "
        "international (ISCO-08) occupation lists.\n"
        "- The job ads are from **Luxembourg**: demand in Malaysia can differ (see *About*).")
