"""Screen: Jobs beyond IT (Phase 9 Step 4; redesigned in Phase 10 and simplified on 12 Dec 2026, RO1 and RO3).

Where else the student's skills are wanted: up to 3 non-IT occupations whose recent ADEM ads (2023 to July 2026) ask
for the student's technical and business skills (Phase 8 Step 5 lookup, 89 occupations), as cards: an icon for its
kind of work (its MASCO 2020 major group), its Malaysian job group (name; a mixed mapping also names the second group),
the student's skills its ads ask for (share of its ads), and View details: each skill as a bar with the number of ads,
the MASCO code and the ADEM name. One of the student's skills can be compared across the occupations. These are counts
from job ads, not a prediction or a suggestion, as the page says at the top. Why it is here: Phase 5 Step 5 found that
about half of the ads asking for AI skills, and three in four asking for data skills, were for jobs outside IT.
When no occupation matches, the screen says so and offers next steps.

15 Dec 2026 (master prompt improvement 2): the percentages are named as what they are, the share of a job's ads in
Luxembourg that mention the skill (observed, not a prediction); a card shows at most three skill tags and only the main
Malaysian job group, and the rest (more skills, the second group of a mixed match, codes) is under View details.
Skills have recognisable names (carevolve/domain/skill_names.py).
"""
import streamlit as st

import common
import ui
from carevolve import services as ah
from carevolve import engine as rec
from carevolve.domain import skill_names as sn

a = common.load_assets()
fig = common.figures()
skills = common.skills()
lk = a["other_jobs"]
start, end = lk["period"].split(" - ")
n_jobs = len(lk["table"])

with ui.header("other", "Jobs beyond IT", "Other jobs whose ads ask for your skills.", step="Beyond IT",
               image="glass-other.webp"):
    common.profile_menu()

if len(skills) < ah.MIN_SKILLS:
    common.locked("where else your skills are wanted")

st.caption(f":material/visibility: The percentages are observed mentions, not a prediction or a suggestion: the share "
           f"of each job's ads in Luxembourg, {start[:4]} to {ah.month_text(end)}, that mention your skill.")

GROUP_HELP = ("The matching group in MASCO 2020, Malaysia's official list of occupations, found through official mappings "
              "of the job's titles. It is a name to look up only: the percentages come from job ads in Luxembourg. "
              "When the titles are split between groups, the second group is under View details.")

jobs = ah.other_job_cards(common.current_result()["result"]["other_jobs"], skills, a)
if not jobs:
    st.info(f"None of the {n_jobs} other occupations asks for enough of your technical and business skills, so your "
            "skills are mostly wanted in IT jobs.", icon=":material/info:")
    wide = ah.wide_other_skills(skills, a)
    with st.container(key="cv-panel-empty"):
        st.html('<div class="cv-empty"><span class="cv-job-ico" aria-hidden="true"></span><div><h3>What you can do next</h3>'
                '<p>Have one of the skills many other jobs ask for? Add it and the search runs again. Or see what would '
                'widen your options inside IT.</p></div></div>')
        if wide:
            with st.container(key="cv-wide-add", horizontal=True):
                for lab, k in wide:
                    st.button(f"{sn.name(lab)} · {k} jobs", key=f"addwide::{lab}", icon=":material/add:",
                              on_click=common.have_skill, args=(lab,),
                              help=f"Asked for by {k} of the {n_jobs} occupations outside IT, each in "
                                   f"{rec.OTHER_MIN_SHARE:.0f}% or more of its ads. Adds it to your skills.")
        links = st.container(horizontal=True)
        links.page_link("screens/my_skills.py", label="Add more skills", icon=":material/checklist:")
        links.page_link("screens/my_skill_gaps.py", label="See skills to learn", icon=":material/trending_up:")
else:
    for j, col in zip(jobs, st.columns(3, gap="medium")):
        m = j["masco"]
        with col:
            with st.container(key=f"cv-job-{j['rank']}"):
                st.html(ui.job_card_head(j))
                st.markdown(f"Malaysian job group: **{m['title']}**", help=GROUP_HELP)
                st.html(ui.job_card_skills(j, start[:4], ah.month_text(end)))
                with st.expander("View details"):
                    st.html('<p class="cv-label">Your skills its ads mention (observed)</p>'
                            + ui.bars([(sn.name(lab), s, f"mentioned in about {round(s / 100 * j['ads']):,} of its "
                                                         f"{j['ads']:,} ads") for lab, s in j["asks"]]))
                    st.markdown(f"- MASCO 2020 code **{m['code']}** ({m['title']}), {ah.masco_strength_text(m)}.")
                    st.markdown(f"- In the ADEM data: *{j['label_fr']}* (ROME code {j['rome_code']}). The English name is a "
                                "translation made for this app.")
                    st.markdown(f"- Closeness to your skills: {j['closeness']:.2f} (0 = nothing in common, 1 = the same skill profile).")
                    st.markdown("- The Malaysian job group is a name to look up only: the percentages come from job "
                                "ads in Luxembourg.")

    choices = ah.compare_options(jobs, skills, a)
    if choices:
        st.html(ui.section("Compare one of your skills", "How often each job's recent ads mention it (observed)."))
        with st.container(key="cv-compare"):
            if st.session_state.get("compare_skill") not in choices:
                st.session_state["compare_skill"] = choices[0]
            pick_col, bars_col = st.columns([1, 1.7], gap="large")
            with pick_col:
                pick = st.selectbox("Your skill", choices, key="compare_skill", format_func=sn.name)
            rows, wide_n = ah.occupation_compare(jobs, pick, a)
            with bars_col:
                st.html(ui.bars([(occ, share, f"{n:,} of its {ads:,} recent ads") for occ, share, n, ads in rows])
                        + f'<p class="cv-note">Outside IT, {wide_n} of the {n_jobs} occupations mention '
                          f'{ui.esc(sn.name(pick))} in {rec.OTHER_MIN_SHARE:.0f}% or more of their ads.</p>')

with st.expander("How to read this page", icon=":material/help:"):
    st.markdown(
        f"- **Why look beyond IT:** many digital skills are wanted outside IT. In 2023-2025, about half of the job ads "
        f"asking for AI skills ({fig['ai_ads_outside_it']}%) and three in four asking for data skills ({fig['data_ads_outside_it']}%) "
        "were for jobs outside IT.\n"
        f"- **Which jobs:** {n_jobs} occupations outside IT with at least 100 recent ads that list at least 2 "
        "technical or business skills, ordered by how close their ads' skills are to yours. Soft skills and languages are "
        "left out, because nearly every job asks for them.\n"
        f"- **Shown only** when at least {rec.OTHER_MIN_COMMON} of your technical or business skills are each in at "
        f"least {rec.OTHER_MIN_SHARE:.0f}% of the job's ads, so at most 3 jobs appear and sometimes none.\n"
        "- **Outside IT** means outside the IT job codes the 7 IT roles come from, so technician jobs such as computer "
        "maintenance count as beyond IT here, even when their Malaysian job group is an ICT one.\n"
        "- **How well it works:** a light check on job ads from 2024 to 2026: the real occupation was in the top 3 for "
        f"{fig['other_jobs_top3']}% of ads, against {fig['other_jobs_baseline']}% for the three most common occupations. "
        "Treat it as a pointer to explore.\n"
        "- **Malaysian job group:** found through official tables (the job's titles, then the European ESCO list, then "
        "ISCO-08, which MASCO 2020 shares). *Clear* means at least 3 in 4 of its job titles fall in the group, *mostly* "
        "at least half; otherwise it is *mixed* and the second group is named too.\n"
        "- The job ads are from **Luxembourg** (see *About*).")
