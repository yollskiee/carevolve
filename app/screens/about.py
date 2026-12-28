"""Screen: About (Phase 9 Step 4; redesigned in Phase 10 and simplified on 12 Dec 2026, RO1-RO3).

The student's path through the app at a glance (your skills -> career suggestions -> learning priorities), links to
the sections (since 14 Dec 2026 a list that stays beside them on a wide screen), and eight short sections: what
Carevolve is, how it works, the data sources, how well each part did in its tests (read from the saved model files),
its limits, privacy, the project and its references. Each section shows the essentials; methods, test details and
the full privacy note open on demand. States clearly that the trends and projections describe Luxembourg's job market
(Phase 5 Step 6: the IT sector's share of job ads moved differently in Malaysia and Luxembourg), that the Malaysian
job groups come from MASCO 2020 through ESCO and ISCO-08, so students can look them up on e-MASCO or in DOSM reports,
and that the app has not been tested with real students (ERC4 exemption).
"""
import streamlit as st

import common
import ui
from carevolve import services as ah

a = common.load_assets()
lk = a["other_jobs"]
first, last = a["period"]
lk_start, lk_end = lk["period"].split(" - ")
fig = common.figures()
n_skills = len(common.load_skill_table())
n_careers = len(a["spec_info"])

with ui.header("about", "About", "What Carevolve is, how it works, the data behind it and its limits.",
               image="glass-about.webp"):
    pass

st.html(ui.journey([
    ("glass-skills.webp", "Your skills", f"Choose from {n_skills} skills, or upload your resume"),
    ("glass-career.webp", "Career suggestions", f"Your top 3 of {n_careers} IT careers, with their demand"),
    ("glass-gap.webp", "Learning priorities", "The skills to learn next, saved to your plan"),
]))
SECTIONS = [("what-is-carevolve", "What is Carevolve?"), ("how-it-works", "How it works"), ("data-sources", "Data sources"),
            ("limitations", "Limitations"), ("privacy", "Privacy"), ("model-performance", "Model performance"),
            ("project", "Project information"), ("references", "References")]
heads = dict((title, anchor) for anchor, title in SECTIONS)

# On a wide screen the links stay in view beside the sections; on a narrow one they come first, as a row of chips.
nav_col, body_col = st.columns([1, 3.6], gap="large")
with nav_col:
    with st.container(key="cv-sticky"):
        st.html('<nav class="cv-quick" aria-label="Jump to a section">'
                + "".join(f'<a class="cv-chip" href="#{anchor}">{ui.esc(title)}</a>' for anchor, title in SECTIONS)
                + "</nav>")

with body_col, st.container(key="cv-about"):
    st.subheader("What is Carevolve?", anchor=heads["What is Carevolve?"])
    st.markdown("Carevolve suggests IT careers that fit your skills and shows the skills to learn next, using real job "
                "ads. It is a UiTM final-year project prototype that runs only on this computer, and it is **not "
                "professional career advice**.")

    st.subheader("How it works", anchor=heads["How it works"])
    st.markdown(
        "- **Careers:** a model learned from real job ads which skills go with which IT role.\n"
        "- **Demand:** each career's and skill's share of IT job ads by year, with a projection for 2027.\n"
        "- **Skill gaps:** the skills a career's ads ask for that you do not list yet, most useful first.\n"
        "- **Jobs beyond IT:** other jobs whose ads ask for your technical and business skills.")
    with st.expander("Method details"):
        st.markdown(
            f"- **Careers:** a model ({fig['role_model']}) learned which skills go with which of 7 IT roles. The bigger "
            f"roles are split into more specific careers ({n_careers} in all), found by grouping ads with similar skills.\n"
            "- **Trends:** a trend is called rising or falling only when a statistical test (Mann-Kendall) finds a "
            "steady change from 2015 to 2025.\n"
            f"- **2027 projections:** made with {fig['method']}, the method that predicted 2024-2026 best among those "
            "tested, including four machine learning models. Each projection has an 80% prediction interval (the "
            "likely range).\n"
            "- **Skill gaps:** ranked by how often the career's recent ads ask for a skill, with a little more weight "
            "for skills in demand and growing, and less for skills in few IT ads or losing ground. You can save them "
            "to a learning plan, kept only while the app is open.\n"
            "- **Jobs beyond IT:** occupations whose ads ask for the same technical and business skills as yours.\n"
            "- **Malaysian job groups:** the MASCO 2020 group of each career or job, found through official tables "
            "(the European ESCO list and the international ISCO-08, whose 4-digit groups MASCO 2020 shares). The names "
            "shown are the ISCO-08 English names; e-MASCO has the official Malaysian wording.")

    st.subheader("Data sources", anchor=heads["Data sources"])
    st.html(ui.stats([(f"{a['ads']:,}", f"IT job ads, {first[:4]} to {ah.month_text(last)}"),
                      (f"{n_skills}", "skills you can choose"),
                      (f"{lk['ads']:,}", f"job ads for {len(lk['table'])} jobs beyond IT")]))
    st.markdown(
        f"- **{a['ads']:,} job ads for 7 IT roles** from ADEM, Luxembourg's public employment service "
        f"({ah.month_text(first)} to {ah.month_text(last)}; open data, free to reuse). Each ad lists the skills it asks "
        "for, tagged with ESCO, the European list of skills.\n"
        "- **Malaysian job groups** come from MASCO 2020, Malaysia's official list of occupations, linked through ESCO "
        "and ISCO-08, so you can look them up on e-MASCO or in DOSM reports.")
    st.info(
        "**Luxembourg is not Malaysia.** The trends and 2027 projections describe Luxembourg's job market. Between "
        "2020-2022 and 2023-2025, the information and communication sector's share of job ads rose in Malaysia "
        f"({fig['ict_share_malaysia'][0]}% to {fig['ict_share_malaysia'][1]}%, DOSM) but fell in Luxembourg "
        f"({fig['ict_share_luxembourg'][0]}% to {fig['ict_share_luxembourg'][1]}%); neither change was statistically clear. Check "
        "Malaysian sources such as DOSM's *Job Market Insights* and e-MASCO (emasco.mohr.gov.my) before you decide.",
        icon=":material/public:")
    with st.expander("Data details"):
        st.markdown(
            f"- **IT careers:** {a['ads']:,} job ads for 7 IT roles, {ah.month_text(first)} to {ah.month_text(last)}. "
            "The last months of the file were left out because they were not yet complete.\n"
            f"- **Jobs beyond IT:** {lk['ads']:,} job ads for {len(lk['table'])} other occupations, "
            f"{ah.month_text(lk_start)} to {ah.month_text(lk_end)}.\n"
            f"- **Skills:** the {n_skills} skills you can choose are those the IT ads use, after very rare, very broad "
            "and near-duplicate skills were removed. Each skill is counted as a share of each month's IT ads, so busy "
            "and quiet months compare fairly.")

    st.subheader("Limitations", anchor=heads["Limitations"])
    st.markdown(
        "- Job ads show what employers ask for, not who gets hired or salaries.\n"
        "- The data are from Luxembourg, and Malaysia can differ.\n"
        "- Small roles (IT Manager, Telecom Network Engineer, IT Operations) have few ads, so their results are rough.\n"
        "- This is a student project prototype, **not professional career advice**.")
    with st.expander("More limits"):
        st.markdown(
            "- ADEM tags skills automatically, so some tags are wrong (for example, the abbreviation ML is sometimes "
            "read as a programming language; that tag is hidden here).\n"
            "- The specific careers are soft groups: they overlap, and they shift a little over time.\n"
            "- The data end in July 2026 and the lists get weaker with time, so the data should be refreshed about "
            "once a year.\n"
            "- Languages: only English is offered. French, German and Luxembourgish matter only in Luxembourg, and the "
            "data have no Malay.")

    st.subheader("Privacy", anchor=heads["Privacy"])
    st.markdown("The app runs only on this computer. It has no login, and it stores nothing about you: the skills you "
                "enter are not saved and are forgotten when you close the page, and nothing is sent anywhere. A career report you "
                "download is made in memory and stays on your device.")
    with st.expander("If you upload a resume"):
        st.markdown("**If you upload a resume** (optional, on *My skills*): the file is read in this app's memory on "
                    "this computer, by the app's own rules (no AI service). As soon as it arrives it is taken out of "
                    "the upload box and read once; neither the file nor its text is saved to disk, kept for other "
                    "users, written to the app's logs or sent anywhere. While you review the skills found, the app "
                    "keeps only the file's name and those skills, each with a short quote of where it was found; when "
                    "you add them or cancel, these go too. Only the skills you confirm are added to your skills. For "
                    "this session the app also remembers which skills came from a resume and which you left out, the "
                    "names of tools your resume gave for them (such as Excel, shown as *Spreadsheets (Excel)*), and "
                    "a fingerprint of each file you imported (a SHA-256 code, from which the file cannot be rebuilt), "
                    "so that the same file uploaded again adds nothing by itself.")
    with st.expander("If you download a career report"):
        st.markdown("The report (PDF) is made in this app's memory from the results on your screen, and *Copy my "
                    "plan* copies only when you press it. They hold your skills, careers, skill gaps and learning plan, "
                    "never your resume's text, its file name or contact details. Nothing is saved on the computer "
                    "running the app; the downloaded file stays on your device. Your results are kept for your own "
                    "session only and are not shared with anyone else using the app.")

    st.html(ui.section("For examiners", "How each part was tested, the project and its sources."))
    st.subheader("Model performance", anchor=heads["Model performance"])
    st.html(ui.stats([(f"{fig['top3']:.0f}%", "Broad IT role (1 of 7): the right one in the top 3 (held-out job ads)"),
                      (f"{fig['coverage']:.0f}%", f"Historical forecast tests: actual values inside the {fig['range']} "
                                                  "prediction intervals"),
                      (f"{fig['gap_recall']:.0f}%",
                       f"Skill gaps: missing skills in the top 10 ({fig['popular_skills_recall']}% for popular skills)"),
                      (f"{fig['other_jobs_top3']}%",
                       f"Jobs beyond IT: right job in the top 3 ({fig['other_jobs_baseline']}% for common jobs)")]))
    st.markdown(f"In historical tests, {fig['coverage']:.0f}% of actual values fell within the model's {fig['range']} "
                "prediction intervals. The 2027 projections have not been observed yet.")
    st.caption("Each part was tested on data kept aside while it was built (2024 to July 2026): careers on real job "
               "ads, skill gaps and jobs beyond IT on simulated students made from real ads. The app itself was checked "
               "with simulated student profiles and pre-set test cases; it has not been tested with real students.")
    n_fc = f"{fig['coverage_forecasts']:,} forecasts of" if fig.get("coverage_forecasts") else "forecasts of"
    # the broad role and the specific career are two results (17 Dec 2026), both read from the Phase 8 tables
    by = fig.get("role_top3_by_skills") or {}
    role_by_skills = (f" On simulated students with 6-8 skills it was in the top 3 for **{by['6-8']:.0f}%**, and with 9 "
                      f"or more for **{by['9 or more']:.0f}%**, which is why the app asks for at least 6 skills."
                      if {"6-8", "9 or more"} <= set(by) else "")
    career_row = (f"| Specific career (1 of 17) | A separate, harder test. On simulated students given 30-70% of a real "
                  f"ad's skills (2024 to July 2026), the career inside the right role matched the whole ad's for "
                  f"**{fig['career_same'][0]:.0f}-{fig['career_same'][1]:.0f}%** (against {fig['career_baseline']:.0f}% "
                  "for always naming the largest career), and the exact career was in the top 3 for "
                  f"**{fig['career_top3'][0]:.0f}-{fig['career_top3'][1]:.0f}%**. |\n"
                  if fig.get("career_same") and fig.get("career_top3") else "")
    with st.expander("Test details"):
        st.markdown(
            "| Part | Result of the test |\n"
            "| --- | --- |\n"
            f"| Broad IT role (1 of 7) | On held-out job ads (2024 to July 2026), the right role was in the top 3 for "
            f"**{fig['top3']:.0f}%** of ads, and the percentages were close to reality (off by about "
            f"{fig['role_calibration_points']} points on "
            f"average).{role_by_skills} |\n"
            f"{career_row}"
            "| Small roles (IT Manager, Telecom Network Engineer, IT Operations) | Found much less often, because few ads "
            "are for them. |\n"
            f"| Historical forecast tests | **{fig['coverage']:.0f}%** of actual values fell within the {fig['range']} "
            f"prediction intervals ({n_fc} yearly shares of IT job ads for {fig['coverage_years']}, each made with "
            "data up to the year before; 105 skills, 18 skill groups and 7 IT roles). An 80% interval should hold "
            "about 80%, so the intervals are a little narrow. The machine learning models did not beat the simpler "
            f"methods, so the app uses the best simple one ({fig['method']}). The 2027 projections use the same method "
            "and intervals. |\n"
            f"| Skill gaps | On simulated students, the top 10 held **{fig['gap_recall']:.0f}%** of the skills an ad asked "
            "for that the student lacked ({fig['gap_recall_right_career']}% when the career was right), against "
            f"{fig['popular_skills_recall']}% for a list of the most popular "
            "skills. |\n"
            f"| Jobs beyond IT | On simulated students, the real occupation was in the top 3 for "
            f"**{fig['other_jobs_top3']}%** of ads, against {fig['other_jobs_baseline']}% for the most common occupations. |")
        st.caption("Simulated (synthetic) students were built from real job ads; they are not real students, and no "
                   "student feedback was collected.")

    st.subheader("Project information", anchor=heads["Project information"])
    st.markdown("A UiTM final-year project: *An Intelligent Career Forecasting and Skill Gap Prediction System Using "
                "Machine Learning*.")
    with st.expander("Research objectives"):
        st.markdown(
            "- **RO1:** To use suitable data pre-processing and text mining techniques to analyse job market trends.\n"
            "- **RO2:** To build a machine learning model that predicts future skill demand and identifies skill gaps.\n"
            "- **RO3:** To build a prototype that gives students personalised career suggestions and skill "
            "recommendations.")

    st.subheader("References", anchor=heads["References"])
    st.markdown("ADEM job ads (Luxembourg), ESCO, ROME, ISCO-08, MASCO 2020 and DOSM.")
    with st.expander("Full references"):
        st.markdown(
            "- **Job ads:** ADEM, *Skills required in ADEM job vacancies*, data.public.lu (CC0 1.0).\n"
            "- **Skills and occupations:** ESCO, the European Commission's classification of skills, competences and "
            "occupations.\n"
            "- **Job titles and their ESCO links:** ROME and its ESCO mapping, France Travail (open licence).\n"
            "- **Occupation groups:** ISCO-08 (International Labour Organization) and MASCO 2020 (Ministry of Human "
            "Resources, Malaysia; e-MASCO).\n"
            "- **Malaysian job ads:** DOSM, *Big Data Analytics: Job Market Insights*.")
