"""Screen: My skill gaps (Phase 9 Step 3; redesigned in Phase 10 and simplified on 12 Dec 2026, RO2 and RO3).

For the target career (one of the student's top 3, or any other IT career), the skills its recent ads ask for that the
student does not list yet: technical & business skills (top 10) and soft skills & languages (top 5), each list in a tab,
ranked by the gap ranker chosen in Phase 8 Step 4 (share of the career's ads, weighted by the Phase 6 market category).
A row of numbers sums up the lists (all counted from them: the student's skills, the skills to learn, how many of those
are in demand, how many are saved). The first five skills show, the rest behind "Show 5 more" (always drawn, shown with
no rerun). Each skill shows how often the career's ads ask for it, its market category in words and the student's
skills it goes with (Phase 5); "Why this skill" opens the evidence: the ad counts, the ranker's score, and the skill's
share of all IT job ads 2015-2025 with the 2027 projection (Theta, the best tested method, RO2) when the skill was
common enough to forecast.

Two separate actions: "Save to my plan" keeps a skill the student wants to learn in a learning plan that stays for the
session; "I have this skill" adds it to the student's skills, so the careers and gaps are worked out again.

15 Dec 2026 (master prompt improvements 2, 4 and 6): the target career shows its broad role and the role's fit
("Software Developer role · 90% fit"); skills have recognisable names (carevolve/domain/skill_names.py; the job data's name is in
"Why this skill"); the first three priorities show first, with any skill tied with the third, and the rest behind
"Show N more"; skills with exactly the same score share a number and say "tied"; "Why this skill" ends with a learning
suggestion (one beginner activity and, where checked by hand, one free link; carevolve/services/learning.py), labelled apart from the
model's evidence; a saved skill's practice task can be marked done for the session, which changes no result.
"""
import streamlit as st

import common
import report
import ui
from charts import demand_chart, inline_spec
from carevolve import services as ah
from carevolve.services import learning
from carevolve.domain import skill_names as sn

a = common.load_assets()
fig = common.figures()
skills = common.skills()

with ui.header("gap", "My skill gaps", "Skills to learn next for your target career, most useful first.",
               step="Step 3 of 3", image="glass-gap.webp"):
    common.profile_menu()

if len(skills) < ah.MIN_SKILLS:
    common.locked("the skills to learn")


def gap_row(kind, it, opt, shown_rank, tied):
    """One skill to learn: name, market label and share of the career's ads; the two actions; the evidence and a
    learning suggestion when opened."""
    label, career = it["label"], opt["career"]
    saved = label in common.plan().get(career, [])
    row = f"{'tech' if kind == 'technical & business' else 'soft'}-{it['rank']}"
    with st.container(key=f"cv-gap-{row}"):
        info, act = st.columns([3.1, 1.45], gap="medium", vertical_alignment="center")
        with info:
            with st.container(key=f"cv-gname-{row}", horizontal=True):
                st.markdown(f"**{shown_rank}. {sn.name(label)}**", width="content")
                words, icon, color = ah.category_badge(it["category"])
                st.badge(words, icon=icon, color=color)
                if tied:
                    st.badge("Tied: same score", color="gray")
            st.progress(min(it["career_share"], 100.0) / 100, text=f"In {it['career_share']:.0f}% of its ads")
            if it["goes_with"]:
                st.caption(f"Goes with your {ah.join_words(sn.name(g) for g in it['goes_with'])}.")
        with act:
            # The button keeps one type, so the browser keeps the same button and keyboard focus stays on it after
            # pressing; the saved look comes from the name of the box around it (theme.css, cv-save-on).
            with st.container(key=f"cv-save-{'on' if saved else 'off'}-{row}"):
                st.button("Saved to my plan" if saved else "Save to my plan", key=f"save::{career}::{label}",
                          icon=":material/bookmark_added:" if saved else ":material/bookmark_add:",
                          type="secondary", width="stretch", on_click=common.toggle_plan, args=(career, label),
                          help="Saved: press again to take it out of your learning plan." if saved else
                               "A skill you want to learn: it stays in your learning plan on every screen.")
            st.button("I have this skill", key=f"have::{label}", icon=":material/check:", type="tertiary", width="stretch",
                      on_click=common.have_skill, args=(label,),
                      help="Adds it to your skills, so your careers and skill gaps are worked out again.")
        # how to learn it first, then why (17 Dec 2026): the activity no longer waits at the end of the evidence
        with st.expander(WHY_AND_HOW):
            learn_box(learning.suggestion(label, career), row)
            st.html('<p class="cv-why-head">Why this skill <span>· from the job ads and the model</span></p>')
            st.html(ui.evidence(ah.gap_evidence(it, opt, a), it, opt))
            st.vega_lite_chart(inline_spec(demand_chart(it["demand"], height=64, compact=True)), width="stretch")
            st.caption(ah.skill_demand_text(it["demand"]))


WHY_AND_HOW = "Why this skill and how to learn it"


def learn_box(s, row):
    """How to learn it, set apart from the model's evidence: one beginner activity ("Try this") and, when one was
    checked by hand, one free link (Streamlit opens a link in a new tab, so the app and the student's skills stay
    open). Shown once per skill, at the top of its disclosure."""
    with st.container(key=f"cv-learn-{row}"):
        st.html('<p class="cv-learn-head">How to learn it <span>· picked by hand, not from the model</span></p>')
        st.markdown(f"**Try this:** {s['activity']}")
        if s["link"]:
            st.markdown(f"**Free resource:** [{s['link']['title']}]({s['link']['url']}) (opens in a new tab)")


def plan_panel():
    """The learning plan: the saved skills by career, each with a button to take it out again."""
    p, n = common.plan(), common.plan_size()
    with st.container(key="cv-plan"):
        st.html(f'<div class="cv-panel-head"><h3>My learning plan</h3><span class="cv-plan-count" '
                f'aria-label="{n} skills saved">{n}</span></div>')
        if not n:
            st.html('<p class="cv-note">Save the skills you want to learn. They stay here on every screen while the app '
                    'is open.</p>')
        else:      # nothing is saved after the session (17 Dec 2026): the report button below keeps a copy
            st.html('<p class="cv-note cv-plan-keep">Your plan lasts for this session. Download your career report to '
                    'keep a copy.</p>')
        for career, labels in p.items():
            st.html(f'<p class="cv-plan-career">{ui.esc(career)}</p>')
            for lab in labels:
                name_col, button_col = st.columns([5, 1.2], vertical_alignment="center", gap="small")
                with name_col:
                    st.html(f'<span class="cv-plan-skill">{ui.esc(sn.name(lab))}</span>'
                            + ui.practice_task(learning.suggestion(lab, career)))
                with button_col:
                    st.button("Remove", key=f"unplan::{career}::{lab}", icon=":material/close:", type="tertiary",
                              on_click=common.toggle_plan, args=(career, lab),
                              help=f"Take {sn.name(lab)} out of your learning plan")
                done_key = f"done::{career}::{lab}"
                st.session_state[done_key] = common.activity_done(career, lab)     # the box shows the session's mark
                st.checkbox("Practice task done", key=done_key, on_change=common.mark_done, args=(career, lab, done_key),
                            help="Your own progress for this session. It does not add the skill to your skills, so your "
                                 "results stay the same: use 'I have this skill' for that.")
        if n:
            st.button("Clear my plan", key="plan_clear", icon=":material/delete:", type="tertiary",
                      on_click=common.clear_plan_pressed, help="Asks first. Your skills stay as they are.")
        report.actions("plan")


# ---------------------------------------------------------------- which career
options = ah.career_options(common.current_result()["cards"], a)
target = st.session_state.pop("target_career", None)          # set by "Skills to learn" on My careers
if target and target["career"] in options:
    st.session_state["gap_career"] = target["career"]
elif st.session_state.get("gap_career") not in options:       # coming back from another screen: the career seen last
    last = st.session_state.get(common.GAP_LAST_KEY)
    st.session_state["gap_career"] = last if last in options else next(iter(options))

main, side = st.columns([2.4, 1], gap="large")
with main:
    with st.container(key="cv-target"):
        career = st.selectbox("Target career", list(options), key="gap_career",
                              format_func=lambda c: ah.option_label(options[c]),
                              help="Your top 3 careers come first. You can also pick any other IT career to see what it "
                                   "would take.")
        st.session_state[common.GAP_LAST_KEY] = career
        opt = options[career]
        if opt["rank"] is not None:
            # the score's meaning in a disclosure, as on My careers (keyboard, touch and screen readers can open it)
            st.markdown(f"Your #{opt['rank']} career · **{ah.fit_text(opt['role'], opt['probability'])}**")
            st.html(ui.fit_help(opt["role"], opt["probability"]))
        else:
            st.markdown(f"Not in your top 3 careers · part of the **{opt['role']}** role. The lists show what it would take.")
    if opt["role"] in ah.SMALL_ROLES:
        st.info(f"Few job ads are for the {opt['role']} role ({ah.SMALL_ROLE_ADS} in 2024 to mid-2026), so these lists are rough.",
                icon=":material/info:")
    if opt["group"] < 0:
        st.info(f"Shown for the whole {opt['role']} role, because your skills do not point to one of its careers yet.",
                icon=":material/info:")

    gaps = common.career_gaps(opt)
    lists = {kind: ah.gap_items(gaps[kind], skills, a) for kind in ah.GAP_LISTS}
    to_learn = [it for items in lists.values() for it in items]
    growing = sum(it["category"] in ("Priority", "Emerging") for it in to_learn)   # the two labels that say "growing"
    st.html(f'<p class="cv-gap-summary"><b>{len(to_learn)}</b> skills to learn, <b>{growing}</b> of them growing in demand. '
            f'You list {len(skills)} skills; {len(common.plan().get(career, []))} saved to your plan.</p>')
    st.caption(f"From {ah.career_ads(opt['role'], opt['group'], a):,} recent job ads in Luxembourg for this career "
               f"({a['recent'][:4]} to {ah.month_text(a['period'][1])}). Start with the first three: they matter most.")

    tabs = st.tabs([f"{title} ({len(lists[kind])})" for kind, title in ah.GAP_LISTS.items()])
    for (kind, title), tab in zip(ah.GAP_LISTS.items(), tabs):
        with tab:
            items = lists[kind]
            if not items:
                st.caption("Nothing to add here: you already have every skill of this kind that its ads ask for.")
            ranks = ah.tie_ranks(items)
            tied = {r for r in ranks if ranks.count(r) > 1}
            first = ah.first_shown(items)
            for it, r in zip(items[:first], ranks[:first]):
                gap_row(kind, it, opt, r, r in tied)
            if items[first:]:
                name = "tech" if kind == "technical & business" else "soft"
                with st.container(key=f"cv-morerows-{name}"):
                    for it, r in zip(items[first:], ranks[first:]):
                        gap_row(kind, it, opt, r, r in tied)
                st.html(ui.more_toggle(name, len(items[first:])))

with side:
    with st.container(key="cv-sticky"):
        plan_panel()

with st.expander("How to read this page", icon=":material/help:"):
    st.markdown(
        "- **Which skills:** those this career's recent job ads ask for that you do not list. Skills your skills already "
        "imply (for example SQL when you know SQL Server) are left out, and so are French, German and Luxembourgish, "
        "which matter only in Luxembourg.\n"
        "- **Order:** how often the career's ads ask for the skill, weighted a little up when it is in demand and "
        "growing, and down when it is in few IT ads or losing ground (weights chosen on 2023 job ads).\n"
        f"- **How well it works:** tested on job ads from 2024 to 2026, the top 10 held {fig['gap_recall']:.0f}% of the "
        f"skills an ad asked for that the student lacked ({fig['gap_recall_right_career']}% when the career was right), "
        f"against {fig['popular_skills_recall']}% for the most popular skills.\n"
        f"- **Labels:** *in demand* means in at least 3% of all IT job ads from {a['recent'][:4]} to "
        f"{ah.month_text(a['period'][1])}; *growing* or *losing ground* comes from the 2015-2025 trend or the 2027 "
        "projection. Losing ground does not mean unwanted: SQL is losing ground but is still in about 3 in 10 IT ads.\n"
        "- **Ties:** skills with exactly the same score share a number and say *tied*; the first three, and any skill "
        "tied with the third, show first.\n"
        "- **Why this skill:** the counts, the score, and a small chart of the skill's share of all IT job ads, "
        "2015-2025 (green), with the 2027 projection and its likely range (violet). It ends with a **learning "
        "suggestion** (a beginner activity, and a free link when one was checked by hand): picked for this app, not "
        "worked out by the model.\n"
        "- **Save to my plan** keeps a skill you want to learn; **Practice task done** marks your progress and changes "
        "nothing else; **I have this skill** adds it to your skills and works your results out again. Nothing is saved "
        "after you close the app.\n"
        "- The job ads are from **Luxembourg**: demand in Malaysia can differ (see *About*).")

st.page_link("screens/other_jobs.py", label="Jobs beyond IT that also use your skills", icon=":material/arrow_forward:")
