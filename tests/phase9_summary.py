"""Phase 9 Step 7: the summary of the prototype phase (RO3).

Reads the saved Phase 9 tables, the app's assets and the test files, and writes:
    reports/09_RO3_summary.md          one-page summary: what was built, how it was tested, findings, hand-off, limits
    reports/tables/09_RO3_findings.csv  the numbered findings (topic, finding, method, table, step)
    reports/tables/09_handoff.csv       what Phase 10 (final checks and thesis) uses from Phase 9
Every number is read from those files, so the summary changes when the tests are run again. Run from the project
folder, after the evaluation tables are current:

    .venv/bin/python tests/test_simulated_profiles.py     (writes the 09_* test tables)
    .venv/bin/python tests/phase9_summary.py               (about 20 s)
"""
import re
import sys
import unittest
from pathlib import Path

import pandas as pd
import streamlit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from carevolve import services as ah  # noqa: E402
from carevolve import engine as rec  # noqa: E402
from carevolve import role_model as rl  # noqa: E402

TABLES = ROOT / "reports" / "tables"
SHOTS = ROOT / "reports" / "app_screenshots" / "final"
OUT_MD = ROOT / "reports" / "09_RO3_summary.md"

CAPTIONS = {   # screenshot -> what it shows (for the list of figures)
    "01_home": "Homepage at 1440 x 900: the welcome over the film ('Find your next step.', 'Get started', 'Try an "
               "example'), the film paused at 5 s with its seek bar, play button and time",
    "02_my_skills_empty": "My skills with nothing chosen yet: the 'Select skills' / 'Upload resume' switch, 'Try an example', "
                          "the skill studio (search, types, areas) and the profile panel",
    "03_my_skills_example_student": "My skills with an example student (data science): the skills ticked in the studio, the "
                                    "skill mix and the 'Your skills' box",
    "04_my_skills_filter_by_type_and_area": "Choosing skills by type and area in the skill studio (Technical, Data & AI)",
    "05_my_careers_locked": "My careers with too few skills: no results, how many skills are still needed",
    "06_my_careers_data_student": "My careers for the data science student: the top 3 careers as cards (role fit as a "
                                  "model estimate, the 2027 projection, the skills behind each), comparing one skill "
                                  "across the three, then one career at a time with its demand explorer",
    "07_my_careers_more_details": "More details of a career: MASCO 2020 code, closest ESCO occupation, yearly shares",
    "08_my_careers_small_role": "A small role in its own tab: 'Few job ads are for this role, so this suggestion is "
                                "less reliable.' (network student, Telecom Network Engineer)",
    "09_my_skill_gaps_data_student": "My skill gaps: the target career, the numbers, the skills to learn with their labels, "
                                     "'Why this skill and how to learn it' open for the first (the activity first, then "
                                     "the evidence), and the learning plan",
    "10_my_skill_gaps_declining_skill": "A skill labelled 'Still asked for, but losing ground' (web and mobile student)",
    "11_jobs_beyond_it_data_student": "Jobs beyond IT: occupations outside IT that ask for the student's skills, 'View "
                                      "details' open, and one skill compared across them",
    "12_jobs_beyond_it_none": "Jobs beyond IT when no occupation matches: the reason and what to do next (CS student)",
    "13_about": "About: what Carevolve is, how it works, data sources (Luxembourg vs Malaysia), model performance, limits, "
                "privacy, project and references",
    "14_my_skills_search_html": "Skill search after the T1-3 fix: typing HTML offers Use markup languages (HTML)",
    "15_my_skills_resume_review": "Optional resume import (fictional resume): the skills found, to review before any is "
                                  "added; clear matches ticked, others left unticked under their reason",
    "16_my_skills_resume_added": "After 'Add 14 new skills': the imported skills join the same list as skills chosen by hand",
    "17_my_careers_profile_menu": "The 'Your profile' menu of a results screen (in place of a sidebar since 14 Dec 2026): "
                                  "the skills, 'Edit my skills', 'Clear all skills' and the learning plan",
    "18_my_careers_what_if": "'What if I learn this skill?' for the data science student and Data models: the fit of each "
                             "broad role in either top 3, now and with the skill (Software Developer 77.7% to 80.1%, "
                             "+2.4), and the caution that it compares two model estimates",
    "19_home_replace_profile_dialog": "The dialog that asks before an example replaces the student's work: what would be "
                                      "lost (here the 7 skills and the learning plan), 'Cancel' and 'Use example' (1440 x 900)",
    "20_home_how_it_works": "Homepage below the welcome: how it works in four steps and the data it is built on "
                            "(1440 x 900)",
}


def pct(x):
    return f"{x:.1f}%"


def one(pattern, text, what):
    """The first group of `pattern` in `text`; stops with a clear message if a table no longer says what we expect."""
    m = re.search(pattern, text)
    assert m, f"could not read {what} from: {text[:200]}"
    return m.groups() if len(m.groups()) > 1 else m.group(1)


def sql_shares():
    """Share of the 2015-2022 training ads with each database skill that also list SQL (the implied-skill rule's data)."""
    X, rows, feats, _ = rl.load_role_data()
    xb = (X[rl.split_index(rows, "train")] > 0).tocsc()
    lab = list(feats.label)
    sql = xb[:, lab.index("SQL")].toarray().ravel()
    out = {}
    for s in ["SQL Server", "MySQL", "PostgreSQL", "Oracle (general)"]:
        col = xb[:, lab.index(s)].toarray().ravel()
        out[s] = 100 * (col & sql).sum() / col.sum()
    return out


def count_tests(pattern="test*.py"):
    return unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern=pattern).countTestCases()


def main():
    assets = rec.load_app_assets()
    table = ah.skill_table(assets["features"])
    market = assets["market"]
    summ = pd.read_csv(TABLES / "09_evaluation_summary.csv")
    tasks = pd.read_csv(TABLES / "09_task_cases.csv").set_index("ID")
    profiles = pd.read_csv(TABLES / "09_proposal_profiles.csv").set_index("ID")
    personas = pd.read_csv(TABLES / "09_functional_personas.csv")
    ft = pd.read_csv(TABLES / "09_functional_tests.csv").set_index("ID")
    manual = pd.read_csv(TABLES / "09_manual_test_checklist.csv", encoding="utf-8-sig")
    shots = sorted(p.stem for p in SHOTS.glob("*.png"))
    before_fix = ROOT / "reports" / "app_screenshots" / "09_step6_search_html_before_fix.png"
    assert before_fix.exists() and set(shots) == set(CAPTIONS), (shots, before_fix)

    # ------------------------------------------------------------ numbers read back
    by = summ.set_index("Name")
    total = by.loc["All Phase 9 functional tests"]
    criteria = summ[summ.Part.str.startswith("Criterion")]
    parts = summ[summ.Part == "Table"].iloc[:-1]
    first_run_fail = [i for i, n in tasks.Notes.fillna("").items() if n.startswith("First run") and "FAIL" in n]
    boxes, boxes_all = map(int, one(r"(\d+) of (\d+) career boxes", tasks.loc["T2-1", "Actual result"], "T2-1"))
    trend_mix = one(r"\(\d+ charts; ([^)]*)\)", tasks.loc["T2-1", "Actual result"], "T2-1 trend mix")
    labels_ok = tasks.loc["T3-1", "Actual result"].count("labels right: True")
    labels_bad = tasks.loc["T3-1", "Actual result"].count("labels right: False")
    others_ok, others_all = map(int, one(r"(\d+) of (\d+) careers as expected", tasks.loc["T4-1", "Actual result"], "T4-1"))
    jobs = dict(re.findall(r"\b(cs|data|network|is|web|security): (none|\d+)", tasks.loc["T5-1", "Actual result"]))
    with_jobs = sum(v != "none" for v in jobs.values())
    same_as_engine = (personas["Same careers, gaps and jobs as Phase 8"] == "Pass").sum()
    engine_personas = (personas["Same careers, gaps and jobs as Phase 8"] != "not applicable").sum()
    first = {tc: one(r"top 3: (.+?) \((.+?), (\d+)%\)", profiles.loc[tc, "Actual result"], tc) for tc in profiles.index
             if "top 3:" in profiles.loc[tc, "Actual result"]}
    icon_ok = "tab icon stored with the app: True" in ft.loc["FT-32", "Actual result"]
    shares = sql_shares()
    n_tests = count_tests()
    n_resume = count_tests("test_resume.py")
    manual_done = manual["Pass / Fail"].fillna("").str.strip().ne("").sum()
    manual_pass = manual["Pass / Fail"].fillna("").str.strip().str.lower().eq("pass").sum()
    forecast = int(market["outlook_2027_%"].notna().sum())
    other = assets["other_jobs"]

    # ------------------------------------------------------------ findings
    F = []

    def add(topic, finding, method, tables, step):
        F.append({"no": len(F) + 1, "topic": topic, "finding": finding, "method": method, "table": tables, "step": step})

    add("The prototype",
        f"A Streamlit app (Python only, Streamlit {streamlit.__version__}) with a homepage and 5 screens: My skills, My "
        f"careers, My skill gaps, Jobs beyond IT and About (redesigned in Phase 10, same results). Students "
        f"choose from {len(table)} skills in a skill studio (search, or filter by {table.kind.nunique()} types and "
        f"{table.area.nunique()} areas; {len(ah.EXAMPLES)} example students) or, optionally, import them from a resume "
        f"(PDF, Word or pasted text, matched by fixed rules on the computer and reviewed before any is added; Phase 10 "
        f"addition), save skills to a learning plan, and see "
        f"their top 3 of {len(assets['spec_info'])} IT careers, the skills to learn for any of the {len(assets['spec_info'])} (10 technical & "
        f"business + 5 soft), and up to 3 of {len(other['table'])} occupations outside IT. It uses the Phase 7 role "
        f"model, the Phase 8 engine and the Phase 6 market categories, built on {assets['ads']:,} IT job ads "
        f"({assets['period'][0]} to {assets['period'][1]}). The final improvements of Phase 10 add a dialog that asks "
        f"before an example or a clear action throws away the student's skills, plan or progress, and 'What if I learn "
        f"this skill?', which compares the role fits now and with one more skill (the same engine on a copy of the "
        f"skills; nothing saved, no result changed).",
        "Streamlit app on the Phase 8 engine (carevolve/engine.py); helpers in carevolve/services/", "app/", "1-4")
    add("What the screens show",
        f"Careers: the specific career first, its role and fit, its Malaysian job group (MASCO 2020 name), the reasons, "
        f"and its share of IT ads 2015-2025 with the 2027 projection (Theta, likely range). Skill gaps: share of the "
        f"career's recent ads, the market label in words, and a trend chart, with a 2027 projection for the {forecast} "
        f"of {len(market)} skills that Phase 6 could forecast. Notes from the Phase 7-8 hand-offs: small roles, weak "
        f"fits, soft skills only, implied skills, and that the data are from Luxembourg (a 'close call' note was "
        f"removed in Phase 10 as an untested display rule).",
        "hand-off rules of Phases 6-8 turned into screen rules", "07_handoff, 08_handoff", "2-4")
    add("Functional evaluation",
        f"{int(total.Cases)} test cases with simulated (fictional) student profiles, each with an expected result "
        f"written before the run: {int(total.Pass)} pass, {int(total.Fail)} fail. "
        + "; ".join(f"{r.Name.split(' (')[0]}: {r.Pass} of {r.Cases}" for r in parts.itertuples()) + ". By the "
        "proposal's criteria (Table 3.15): " + "; ".join(f"{r.Name.split(':')[0]} {r.Pass} of {r.Cases}"
                                                        for r in criteria.itertuples()) + ".",
        "AppTest runs the real app without a browser and reads the screens; planted errors check that the tests can "
        "fail", "09_evaluation_summary", "5-6")
    add("Same results as the models",
        f"For {same_as_engine} of the {engine_personas} Phase 8 personas with enough skills, the screens give the same careers, fits, top "
        f"gaps and jobs as the Phase 8 engine. {boxes} of {boxes_all} career boxes show the saved Phase 7 trend and "
        f"2027 projection ({trend_mix}). Every gap label equals the skill's Phase 6 market category ({labels_ok} "
        f"career lists checked, {labels_bad} wrong). All {others_all} careers outside a student's top 3 open with "
        f"their own lists ({others_ok} of {others_all} as expected).",
        "screens compared with the saved model outputs", "09_functional_personas, 09_task_cases (T2-1, T3-1, T4-1)", "5-6")
    add("Input handling",
        "Results stay locked until 6 skills (the Phase 8 rule); with fewer, every results screen says how many are "
        "still needed and links back. Only soft skills give whole roles with a note; unknown links are ignored; Malay "
        "is not offered and the app says why. Typing or browsing the same skills gives the same careers and fits; so "
        "does importing them from a resume (tests/test_resume.py, SameResultsEitherWay).",
        "edge cases and boundary values", "09_functional_tests (FT-01 to FT-11, FT-15, FT-18, FT-26), 09_task_cases (T1-1, T1-2)",
        "5-6")
    add("The proposal's profiles",
        "The five profiles of the proposal (Table 3.14) have 2 or 3 skills, so as written the app shows no results and "
        "asks for more. Completed to 6 with soft skills: "
        + "; ".join(f"{tc} first career {c} ({r}, {p}%)" for tc, (c, r, p) in first.items())
        + ". TC04 (incomplete information) gets clear messages with 0, 1 and 5 skills.",
        "profiles run as written, then completed to 6 skills", "09_proposal_profiles", "6")
    add("One defect found and fixed",
        f"Case {', '.join(first_run_fail)} failed on the first run: the search box did not find HTML, Linux or Excel, "
        "because the app shows the ESCO skill names. Fixed by the user's decision: where students choose skills, "
        f"{len(ah.EVERYDAY_NAMES)} skills show an everyday name in brackets (for example Use markup "
        "languages (HTML)); the results are unchanged. The case passes on retest, also in Chrome; the table keeps the "
        "first result.",
        "defect found by a pre-set case; fixed; same case run again", "09_task_cases (T1-3, Notes column)", "6")
    add("Privacy and local running",
        "The app runs on localhost only, sends no usage statistics, has no login or database, saves nothing and "
        "changes no file while it runs. A browser check with the internet blocked found one outside request, the tab "
        "icon from Google's icon server (no student data); the icon is now stored with the app, the check then found "
        f"none, and FT-32 checks it (tab icon stored with the app: {icon_ok}). The optional resume import reads the "
        "file in memory and keeps only the skills the student confirms (and, for the session, a SHA-256 fingerprint of "
        "the file); it saves and sends nothing (tests/test_resume.py, Privacy).",
        "settings and code read; files compared before and after; headless Chrome with the internet blocked",
        "09_functional_tests (FT-32)", "1, 5, 7")
    add("A known behaviour kept",
        f"A student who lists MySQL is still shown SQL as a skill to learn: in the 2015-2022 training ads, "
        f"{pct(shares['MySQL'])} of MySQL ads also list SQL (PostgreSQL {pct(shares['PostgreSQL'])}, Oracle "
        f"{pct(shares['Oracle (general)'])}), under the 95% rule for implied skills; SQL Server ({pct(shares['SQL Server'])}) "
        "implies SQL. Kept by the user's decision, so the app stays as tested; reported as a limit.",
        "co-occurrence in the training ads (the rule of Phase 8 Step 1)", "08_implied_skills", "5")
    add("What was not measured",
        "No students took part (ERC4 exemption): the tests show that the features work as intended, not whether "
        "students find the app easy to use or useful, or understand its career names, labels and job groups. The "
        "usability kit (docs/usability/) is kept only as future work, which would need its own ethics approval.",
        "scope statement", "09_RO3_functional_evaluation.md", "6")
    add("Tests and checklist",
        f"{n_tests} automated tests (.venv/bin/python -m unittest discover -s tests), {n_resume} of them for the resume "
        "import (fictional resumes only). A manual checklist of "
        f"{len(manual)} cases repeats the automated ones by hand in a browser and checks the features added in Phase 10 "
        f"(the redesign, the resume import, the screens and layout of 12-14 Dec 2026, and the improvements of 15-17 Dec 2026): {manual_done} of {len(manual)} filled in so far"
        + (f" ({manual_pass} pass)." if manual_done else " (not yet run)."),
        "unittest; manual checklist for the researcher", "09_manual_test_checklist", "5-7")
    findings = pd.DataFrame(F)
    findings.to_csv(TABLES / "09_RO3_findings.csv", index=False)

    # ------------------------------------------------------------ hand-off to Phase 10
    H = [
        ("Phase 10 thesis, Chapter 3 (method)",
         "Evaluation design: functional testing by the researcher with predefined test cases and simulated student "
         "profiles, without human participants (ERC4 exemption); expected results written before each run; the "
         "proposal's criteria (Table 3.15); planted errors to show the tests can fail. Wording: "
         "reports/09_RO3_functional_evaluation.md.", "Steps 5-6"),
        ("Phase 10 thesis, Chapter 4 (results, RO3)",
         f"Results table 09_evaluation_summary.csv ({int(total.Pass)} of {int(total.Cases)} pass, one first-run defect "
         f"fixed and retested); the proposal's profiles (09_proposal_profiles.csv); the {len(CAPTIONS)} screenshots in "
         "reports/app_screenshots/final/ and the before-fix image; the RO3 answer in this summary.", "Steps 1-7"),
        ("Phase 10 thesis, Chapter 5 (limits, future work)",
         "Usability study with students (needs its own ethics approval; kit in docs/usability/); Malaysian job data; "
         "more everyday skill names; other inputs than skills (programme, experience).",
         "Steps 6-7"),
        ("Before writing Chapters 3 and 4 (you, with Dr. Yuzi)",
         "The points in docs/ERC4_alignment.md: older documents that still describe a UAT with students, which "
         "proposal version went with the ERC4, the report screen, the wording of the objectives, ERC4 Part E; and the "
         "optional resume import added in Phase 10 (tested with fictional resumes only).",
         "Step 6"),
        ("Phase 10 final checks",
         f"Run the manual checklist (docs/manual_test_checklist.docx) and add its results. Re-run notebooks 03 to 08 "
         "(when re-running 06-08, change their hand-off notes that mention a usability test, if the supervisor "
         f"agrees). Pin package versions: the search rule and the tests were checked on Streamlit "
         f"{streamlit.__version__}. After any change, run the tests, tests/test_simulated_profiles.py, "
         "tests/screenshots.py and this summary again.", "Steps 5-7"),
        ("Demonstration (viva)",
         ".venv/bin/python -m streamlit run app/Home.py; example students open with links such as "
         "http://localhost:8501/my_careers?example=data (cs, data, network, is, web, security). Works without "
         "internet.", "Steps 1, 7"),
    ]
    handoff = pd.DataFrame(H, columns=["phase", "what it uses", "from"])
    handoff.to_csv(TABLES / "09_handoff.csv", index=False)

    # ------------------------------------------------------------ the summary page
    limits = [
        "Functional tests only: ease of use, usefulness and understanding were not measured (no students took part, "
        "ERC4 exemption) (Step 6).",
        "Simulated, not real, students; the proposal's profiles had to be completed to 6 skills and their names "
        "matched to the app's (Step 6).",
        "Skills are the only input: the programme, experience and industry in the proposal are not asked for; the "
        "report is a PDF of the results to download (Phase 10), not a separate screen (Steps 1-4; "
        "docs/ERC4_alignment.md).",
        "'What if I learn this skill?' compares two model estimates for the same student; it does not show that "
        "learning a skill would lead to a job, and the 7 role fits share 100%, so one rising makes others fall "
        "(Phase 10).",
        "Skill names are the ESCO names of the ADEM data, with everyday names for 4 skills; tools that are not in the "
        "data (for example Docker, AWS, React, Power BI) cannot be chosen by name in the skill studio. The optional "
        "resume import maps such names to the closest skill (Docker to Manage ICT virtualisation environments, AWS to "
        "Cloud technologies, React to JavaScript Framework, Power BI to Business intelligence), and the student "
        "confirms each one (Step 6; Phase 10).",
        "The resume import uses hand-made rules, checked only with fictional resumes: it reads text PDFs and Word "
        ".docx files (not scanned pages: no OCR), finds only the app's skills, and can miss a skill or suggest a wrong "
        "one, so the student reviews every suggestion before it is added (Phase 10).",
        f"MySQL, PostgreSQL and Oracle do not imply SQL under the 95% rule ({pct(shares['MySQL'])}, "
        f"{pct(shares['PostgreSQL'])}, {pct(shares['Oracle (general)'])}), so SQL can be suggested to a student who "
        "already uses it (Step 5).",
        "Everything the app shows comes from Luxembourg's job ads; Malaysian job groups come through ESCO and ISCO-08 "
        "(Phases 5, 8).",
        "Small roles (IT Manager, Telecom Network Engineer, IT Operations) are suggested less reliably; the app says "
        "so (Phases 7-8).",
        f"The search behaviour depends on Streamlit {streamlit.__version__}; a new version may match typed text "
        "differently (Step 6).",
    ]
    md = [
        "# Phase 9 summary: the Carevolve prototype and its functional evaluation (RO3)", "",
        "*Generated by `tests/phase9_summary.py` (Step 7). Numbers come from `reports/tables/09_*.csv`, the app's "
        "saved assets and the test files.*", "",
        "**RO3:** To build a prototype that gives students personalised career suggestions and skill "
        "recommendations.", "",
        "**These tests verify whether Carevolve's features work as intended. They do not measure whether students find "
        "the app easy to use.** No students took part (ERC4 exemption).", "",
        "## Main findings", "",
    ]
    for r in findings.itertuples():
        steps = "Steps" if any(c in str(r.step) for c in "-,") else "Step"
        md.append(f"{r.no}. **{r.topic}** ({steps} {r.step}). {r.finding} *Method: {r.method}. Table: `{r.table}`.*")
    md += ["", "## Results by the proposal's criteria (Table 3.15)", "",
           "| Criterion | Cases | Pass | Fail |", "| --- | --- | --- | --- |"]
    md += [f"| {r.Name} | {r.Cases} | {r.Pass} | {r.Fail} |" for r in criteria.itertuples()]
    md += [f"| **All Phase 9 functional tests** (a case can count under more than one criterion) | "
           f"**{int(total.Cases)}** | **{int(total.Pass)}** | **{int(total.Fail)}** |", "",
           "## How this serves RO3", "",
           "- **Personalised career suggestions:** for any student with at least 6 skills, the app shows 3 IT careers "
           "with their fit (a model estimate, not a chance of being hired), reasons, Malaysian job group, demand trend and 2027 projection, exactly as the models "
           "give them, and the same however the skills are entered (typed, browsed, or imported from a resume).",
           "- **Skill recommendations:** for the suggested careers and any other of the 17 IT careers, the app lists "
           "the skills to learn, never one the student has or implies, each with its market label and trend.",
           "- **Beyond IT:** up to 3 occupations outside IT that ask for the student's skills, labelled as information, "
           "not a prediction.",
           f"- **Working as intended:** {int(total.Pass)} of {int(total.Cases)} functional test cases pass with "
           "simulated student profiles; the one defect found was fixed and retested.",
           "- **Not shown:** whether students find it easy or useful; that is future work.", "",
           "## What Phase 10 uses", ""]
    md += [f"- **{h[0]}:** {h[1]} ({h[2]})" for h in H]
    md += ["", "## Screenshots for Chapter 4", "",
           "In `reports/app_screenshots/final/`, made by `tests/screenshots.py`:", ""]
    md += [f"- `{s}.png`: {CAPTIONS[s]}" for s in shots]
    md += [f"- `../{before_fix.name}`: the search box before the T1-3 fix ('No results' for HTML)", "",
           "## Limitations to report", ""]
    md += [f"- {x}" for x in limits]
    md += ["", "## Files", "",
           "- App: `app/` (run `.venv/bin/python -m streamlit run app/Home.py`), helpers `carevolve/services/`; resume "
           "import `app/resume_card.py` and `carevolve/domain/resume/`.",
           "- Tests: `tests/test_app.py`, `tests/test_functional.py`, `tests/test_simulated_profiles.py`, `tests/test_redesign.py`, "
           f"`tests/test_resume.py` ({n_tests} tests with `tests/test_usability.py`, the future-work kit); fictional "
           "sample resumes in `tests/fixtures/resumes/` (from `tests/resume_fixtures.py`).",
           "- Evaluation: `reports/09_RO3_functional_evaluation.md`; tables `09_functional_tests`, "
           "`09_functional_personas`, `09_task_cases`, `09_proposal_profiles`, `09_evaluation_summary`, "
           "`09_manual_test_checklist`.",
           "- Manual checklist: `docs/manual_test_checklist.docx` (from `tests/manual_checklist.py`).",
           "- This summary: `09_RO3_findings.csv`, `09_handoff.csv`.", ""]
    OUT_MD.write_text("\n".join(md))
    print(f"{len(findings)} findings, {len(handoff)} hand-off rows. Saved {OUT_MD.relative_to(ROOT)}, "
          "reports/tables/09_RO3_findings.csv and reports/tables/09_handoff.csv")


if __name__ == "__main__":
    main()
