"""Functional evaluation of Carevolve with simulated student profiles (Phase 9 Step 6, revised 10 Dec 2026; RO3).

The study follows the ERC4 application for exemption from ethics review: no students take part, and no questionnaire,
interview or survey is used. The researcher evaluates the prototype with predefined test cases and simulated
(fictional) student profiles, as the proposal plans (section 3.11). These tests check whether Carevolve's features work
as intended. They do not measure whether students find the app easy to use.

1. Task cases (reports/tables/09_task_cases.csv): the six tasks first written for a usability test that is not part of
   this study (docs/usability/participant_pack.md, part C, kept for possible future work), turned into functional test
   cases. Each case gives the simulated profile or input, the steps, the expected result (written before the run), the
   actual result read off the app's screens, and pass or fail.
2. Proposal profiles (reports/tables/09_proposal_profiles.csv): the five simulated student profiles of the proposal
   (Table 3.14, TC01-TC05), entered as written and then, when they have fewer than the 6 skills the app needs,
   completed with soft skills, so that the profile's own technical skills are still the only technical ones.
3. Summary (reports/tables/09_evaluation_summary.csv): every Phase 9 functional test (Step 5 and this step), by table
   and by the evaluation criteria of the proposal (Table 3.15).

Run with the other tests:   .venv/bin/python -m unittest discover -s tests
Write all Phase 9 tables:   .venv/bin/python tests/test_simulated_profiles.py
    (this also rewrites Step 5's 09_functional_tests.csv and 09_functional_personas.csv, so the summary is current)
"""
import re
import sys
import unittest
from pathlib import Path

import pandas as pd
import streamlit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_functional as ft  # noqa: E402  (Step 5: the shared readers of the screens)
from test_functional import (ASSETS, IN_DEMAND, OFFERED, PERSONAS, ROOT, SOFT_ONLY, TABLES, ah, boxes,  # noqa: E402
                             captions, chosen, demand_charts, example, fits, gap_lists, go, infos, job_asks_shown,
                             known_and_implied, problems, shown, start, studio_catalogue, studio_send, tab_labels, title,
                             yes)
from carevolve.domain import skill_names as sn  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
OUTLOOK = pd.read_parquet(PROCESSED / "07_specialisation_outlook.parquet")   # Phase 7 Step 7: trend and 2027 outlook per career
MARKET = pd.read_parquet(PROCESSED / "06_market_skill_gaps.parquet")        # Phase 6 Step 8: market category per skill
CAREERS = list(pd.read_csv(TABLES / "07_specialisation_names.csv").specialisation)   # the 17 IT careers
FEATS = ASSETS["features"]
LABEL_OF = {sn.name(lab): lab for lab in FEATS.label}       # name on the screen -> skill label (names since 15 Dec 2026)
SKILL_OF = dict(zip(FEATS.label, FEATS.skill))                                 # skill label -> skill id
OPTIONS = ah.picker_options(ah.skill_table(FEATS))                             # the search box's options, in order
FILLERS = SOFT_ONLY        # communication, work in teams, English, manage time, think critically, show initiative
CS = [s for s in PERSONAS["Second-year CS student"]["skills"] if s in OFFERED]
EXAMPLE_STUDENTS = ("The 6 example students (fictional; the Phase 8 personas): computer science, data science, network, "
                    "information systems, web and mobile, cyber security")

CRITERIA = {   # the proposal, Table 3.15 Prototype Evaluation Criteria
    "Functionality": "Ability of the system to perform required tasks correctly",
    "Input validation": "Ability to handle complete, incomplete and invalid inputs",
    "Accuracy": "Correctness of career predictions and recommendations",
    "Reliability": "Consistency of system performance",
    "Recommendation consistency": "Consistency of skill gap results and recommendations for simulated profiles",
}

# The skill names of the proposal's profiles (Table 3.14) and the skill in the app that means the same thing.
EVERYDAY = {"Python": "Python (computer programming)", "SQL": "SQL", "Java": "Java (computer programming)",
            "networking": "ICT networking hardware", "HTML": "use markup languages", "Linux": "operating systems",
            "Excel": "use spreadsheets software"}


def names(labels):
    return ", ".join(shown(labels))


def search_box(text):
    """The skills the search box offers when a student types `text`.

    Streamlit (1.50, and 1.69 with its default "fuzzy" filter) keeps an option when every typed character appears in its shown name in the same order, ignoring
    case (hasMatch in its fuzzyFilterSelectOptions). The shown name is ah.search_name: the skill's name plus, for a few
    skills, an everyday name in brackets (since 15 Dec 2026 the recognisable name with examples, e.g. 'Markup
    languages (e.g. HTML)'). The rule is done again here because AppTest cannot type into the box; on
    10 Dec 2026, before and after the everyday names were added, the box in Chrome offered exactly these skills for
    every name in EVERYDAY and for 'network' (Chrome lists the best matches first; here they are in alphabetical order).
    Checked again on 26 December 2026 with 1.69 in headless Chromium: the same skills for all of these.
    """
    def has(query, name):
        query, name, pos = query.lower(), name.lower(), 0
        for ch in query:
            pos = name.find(ch, pos) + 1
            if pos == 0:
                return False
        return True
    return [ah.search_name(o) for o in OPTIONS if has(text, ah.search_name(o))]


def has_lists(at):
    """My skill gaps shows its two lists (as tabs named with their length, e.g. 'Soft skills & languages (5)')."""
    return any(re.search(r"\(\d+\)$", t) for t in tab_labels(at))


def locked_everywhere(at, n):
    """With n < 6 skills, each results screen shows no results, says how many skills are still needed and links back."""
    want = "no skills yet" if n == 0 else f"{ah.MIN_SKILLS - n} more needed"
    ok = []
    for page in ("My careers", "My skill gaps", "Jobs beyond IT"):
        go(at, page)
        picker = [s for s in at.selectbox if s.key == "gap_career"]
        ok.append(any(want in i for i in infos(at)) and not boxes(at) and not picker and not has_lists(at)
                  and any(b.key == "to_skills" for b in at.button) and not problems(at))
    return all(ok)


# ---------------------------------------------------------------- 1. the six tasks as functional test cases
TASKS = {   # docs/usability/participant_pack.md, part C (shortened)
    "T1": "Add at least 6 skills (search or browse), then open My careers",
    "T2": "Name the top career, its trend and its 2027 projection",
    "T3": "Skills to learn for the second career: one marked 'In demand and growing', or none",
    "T4": "First technical or business skill for an IT career outside the top 3",
    "T5": "Jobs outside IT that use the skills, or why there are none",
    "T6": "Where the job ads come from, and whether they describe Malaysia",
}
TASK_CASES = []

# Cases that failed when this step was first run (10 Dec 2026), were fixed in the app, and passed when run again with
# the same steps and the same expected result. The table keeps the first result in its Notes column.
FIXED = {
    "T1-3": "First run (10 Dec 2026): FAIL. Found 4 of 7: HTML and Linux offered nothing, and Excel offered only Create "
            "prototype of user experience solutions and Express yourself creatively, because the app showed only the "
            "ESCO skill names (screenshot reports/app_screenshots/09_step6_search_html_before_fix.png). Fixed the same "
            "day: where students choose skills, 4 skills now show an everyday name in brackets (EVERYDAY_NAMES in "
            "carevolve/services/); the skills and the results are unchanged. Run again after the fix: pass.",
}


def task_case(cid, task, criteria, profile, steps, expected):
    def add(run):
        TASK_CASES.append({"ID": cid, "From task": f"{task}. {TASKS[task]}",
                           "Criteria (proposal Table 3.15)": ", ".join(criteria), "Simulated profile or input": profile,
                           "Steps": steps, "Expected result": expected, "run": run})
        return run
    return add


@task_case("T1-1", "T1", ["Functionality", "Input validation"],
           f"Second-year computer science student (fictional; a Phase 8 persona): {names(CS)}",
           "Type the 7 skills into the search box one at a time, looking at 'See my careers' after each; then press it.",
           "'See my careers' is locked with 1 to 5 skills and opens from the 6th; pressing it opens My careers with 3 "
           "careers.")
def _():
    at, locked = start(), []
    for i in range(1, len(CS) + 1):
        at.multiselect(key="picker").set_value(CS[:i]).run()
        locked.append(at.button(key="to_careers").disabled)
    at.button(key="to_careers").click().run()
    careers = boxes(at)
    ok = locked == [True] * 5 + [False] * (len(CS) - 5) and title(at) == "My careers" and len(careers) == 3
    return (f"locked with 1-5 skills: {all(locked[:5])}; open with 6 and 7: {not any(locked[5:])}; the button opened "
            f"'{title(at)}' with {len(careers)} careers ({'; '.join(careers)})"), ok and not problems(at)


def careers_and_fits(at):
    go(at, "My careers")
    return [(c, f) for c, (_, f) in zip(boxes(at), fits(at))]


@task_case("T1-2", "T1", ["Recommendation consistency", "Reliability"],
           "Second-year computer science student, as in T1-1",
           "Enter the 7 skills only through the skill studio's filters (type of skill, area, click the skill) and open "
           "My careers; in a new session, type the same skills and open My careers.",
           "Both ways list the same 7 skills, and My careers shows the same 3 careers with the same fit percentages.")
def _():
    at = start()
    catalogue = pd.DataFrame(studio_catalogue(at))                    # what the studio filters by type and area
    picked = []
    for (kind, area), grp in catalogue[catalogue.l.isin(CS)].groupby(["k", "a"], sort=False):
        picked += list(grp.l)                                         # the skills offered under that filter, clicked
        studio_send(at, picked)                                       # the studio's message after the clicks
    listed = list(at.session_state["skills"])
    errs = problems(at)
    browsed = careers_and_fits(at)
    errs += problems(at)
    typed = careers_and_fits(chosen(CS))
    ok = sorted(listed) == sorted(CS) and browsed == typed and len(browsed) == 3
    return (f"browsing listed {len(listed)} skills (the same 7: {sorted(listed) == sorted(CS)}); careers: "
            f"{'; '.join(f'{c} {f}' for c, f in browsed)}; typing in a new session gave the same careers and fits: "
            f"{browsed == typed}"), ok and not errs


@task_case("T1-3", "T1", ["Input validation"],
           "The skill names used in the proposal's profiles (Table 3.14): " + ", ".join(EVERYDAY),
           "Type each name into the search box and read the skills it offers.",
           "Each name offers the skill in the app that means the same thing (proposal Table 3.13: the system accepts the "
           "student's input).")
def _():
    found, missing = [], []
    for word, label in EVERYDAY.items():
        offered = search_box(word)
        if ah.search_name(label) in offered:
            more = f" (and {len(offered) - 1} more)" if len(offered) > 1 else ""
            found.append(f"{word} → {ah.search_name(label)}{more}")
        else:
            missing.append(f"{word} (offers {', '.join(offered) if offered else 'nothing'}; the app's name is "
                           f"'{ah.search_name(label)}')")
    ok = not missing and streamlit.__version__.startswith("1.69")
    return (f"found {len(found)} of {len(EVERYDAY)}: {'; '.join(found)}. Not found: {'; '.join(missing) or 'none'}. "
            f"Also, 'network' offers: {', '.join(search_box('network'))}. Streamlit {streamlit.__version__}."), ok


def demand_lines(at):
    return [c for c in captions(at) if "2027 projection: about" in c]


def outlook_line_ok(career, line):
    """The line under a career's chart says what the saved Phase 7 outlook says."""
    o = OUTLOOK.loc[career]
    return (line.startswith(f"{ah.TREND_WORDS[o.trend_2015_2025]}:")
            and f"2027 projection: about {o['outlook_2027_%']:.1f}% (likely between {o['range_low_%']:.1f}% and "
                f"{o['range_high_%']:.1f}%), {ah.DIRECTION_WORDS[o.direction_vs_2025]}." in line)


@task_case("T2-1", "T2", ["Accuracy"], EXAMPLE_STUDENTS,
           "Open My careers for each student; read the line under each career's demand chart.",
           "Each of the 3 careers has a demand chart and a line with its trend (Rising, Falling or No clear trend) and "
           "its 2027 projection with the likely range, equal to the saved Phase 7 outlook "
           "(07_specialisation_outlook.parquet).")
def _():
    n_boxes = n_lines = n_good = n_charts = 0
    trends, errs, example_line = {}, [], ""
    for key in ah.EXAMPLE_KEYS:
        at = go(example(key), "My careers")
        errs += problems(at)
        careers, lines = boxes(at), demand_lines(at)
        n_boxes, n_lines = n_boxes + len(careers), n_lines + len(lines)
        n_charts += demand_charts(at)
        for career, line in zip(careers, lines):
            n_good += outlook_line_ok(career, line)
            t = OUTLOOK.loc[career].trend_2015_2025
            trends[t] = trends.get(t, 0) + 1
        if key == "data":
            example_line = f"{careers[0]}: \"{lines[0]}\""
    ok = n_boxes == 18 and n_lines == n_charts == n_good == n_boxes
    words = ", ".join(f"{ah.TREND_WORDS[t]} {k}" for t, k in sorted(trends.items()))
    return (f"{n_good} of {n_boxes} career boxes have a chart and a line equal to the saved outlook ({n_charts} charts; "
            f"{words}); for example {example_line}"), ok and not errs


@task_case("T2-2", "T2", ["Input validation"], f"Only soft skills: {names(SOFT_ONLY)}",
           "Open My careers.",
           "The careers are whole roles without a demand chart or projection; each box says that demand is shown for "
           "specific careers and suggests adding technical skills.")
def _():
    at = go(chosen(SOFT_ONLY), "My careers")
    notes = [c for c in captions(at) if c.startswith("Demand is shown for specific careers")]
    charts = demand_charts(at)
    ok = len(boxes(at)) == 3 and len(notes) == 3 and charts == 0 and not demand_lines(at)
    return f"careers: {'; '.join(boxes(at))}; charts: {charts}; boxes with the note: {len(notes)}", ok and not problems(at)


def label_words(name):
    """The label the screen should give a skill: its Phase 6 market category, in the app's words."""
    return ah.category_badge(MARKET.loc[SKILL_OF[LABEL_OF[name]], "category"])[0]


@task_case("T3-1", "T3", ["Functionality", "Accuracy"], EXAMPLE_STUDENTS,
           "On My careers, press 'Skills to learn' on the second career's card; read the two lists and their labels.",
           "My skill gaps opens on the second career with both lists (up to 10 and 5 skills); every skill has a label in "
           "words equal to its Phase 6 market category (06_market_skill_gaps.parquet), so the student can name a skill "
           "marked 'In demand and growing' or see that there is none.")
def _():
    rows, ok_all, errs = [], True, []
    for key in ah.EXAMPLE_KEYS:
        at = go(example(key), "My careers")
        second = boxes(at)[1]
        at.button(key="gaps_2").click().run()
        errs += problems(at)
        opened = title(at) == "My skill gaps" and at.selectbox(key="gap_career").value == second
        tech, soft = gap_lists(at) if opened else ([], [])
        labels_ok = all(w == label_words(n) for n, w in tech + soft)
        ok_all &= opened and labels_ok and 0 < len(tech) <= 10 and 0 < len(soft) <= 5
        growing = [n for n, w in tech + soft if w == "In demand and growing"]
        named = ", ".join(growing[:3]) + (f" and {len(growing) - 3} more" if len(growing) > 3 else "") if growing else "none"
        rows.append(f"{key}: {second}, {len(tech)} + {len(soft)} skills, labels right: {labels_ok}, 'In demand and "
                    f"growing': {named}")
    return "; ".join(rows), ok_all and not errs


@task_case("T4-1", "T4", ["Functionality", "Accuracy"], "Second-year computer science student (example student)",
           "On My skill gaps, pick each of the 14 IT careers outside the student's top 3 in 'Target career' and "
           "read the first technical or business skill.",
           "Each career opens with the note 'Not in your top 3 careers' and both lists, and no list holds a skill the "
           "student has or implies.")
def _():
    at = go(example("cs"), "My careers")
    top3 = boxes(at)
    go(at, "My skill gaps")
    have = set(shown(known_and_implied(ah.EXAMPLES[ah.EXAMPLE_KEYS["cs"]])))
    firsts, bad, errs = [], [], []
    for career in [c for c in CAREERS if c not in top3]:
        at.selectbox(key="gap_career").set_value(career).run()
        errs += problems(at)
        tech, soft = gap_lists(at)
        note = any(m.value.startswith("Not in your top 3 careers") for m in at.markdown)
        if not (note and tech and soft and not ({n for n, _ in tech + soft} & have)):
            bad.append(career)
        firsts.append(f"{career} → {tech[0][0] if tech else 'none'}")
    ok = len(firsts) == 14 and not bad
    return (f"{len(firsts) - len(bad)} of {len(firsts)} careers as expected; first skill to learn: {'; '.join(firsts)}"), \
        ok and not errs


@task_case("T5-1", "T5", ["Functionality"], EXAMPLE_STUDENTS,
           "Open Jobs beyond IT for each student.",
           "Either 1 to 3 occupations, each with its Malaysian job group and at least 2 of the student's technical or "
           "business skills, each in 5% or more of its ads; or, when no occupation qualifies, a message saying why. "
           "Never both, and never an empty page.")
def _():
    rows, ok_all, errs = [], True, []
    for key in ah.EXAMPLE_KEYS:
        at = go(example(key), "Jobs beyond IT")
        errs += problems(at)
        jobs = boxes(at)
        asks = job_asks_shown(at)                       # each card's 'Its ads ask for your' chips
        pcts = [[v for _, v in a] for a in asks]
        groups = [m.value for m in at.markdown if m.value.startswith("Malaysian job group:")]
        why = [i for i in infos(at) if i.startswith("None of the 89 other occupations")]
        if jobs:
            ok = (1 <= len(jobs) <= 3 and len(asks) == len(groups) == len(jobs) and not why
                  and all(len(p) >= 2 and min(p) >= 5 for p in pcts))
            rows.append(f"{key}: {len(jobs)} ({'; '.join(jobs)})")
        else:
            ok = bool(why) and not asks
            rows.append(f"{key}: none, and the message says why")
        ok_all &= ok
    return "; ".join(rows), ok_all and not errs


@task_case("T6-1", "T6", ["Functionality"], "No skills (any student)",
           "Open About; then open My careers and My skill gaps for the data science student and read 'How to read this "
           "page'.",
           "About names the source (ADEM, Luxembourg) and, under Data sources, says 'Luxembourg is not Malaysia' with the "
           "DOSM comparison; both results screens remind that the ads are from Luxembourg; the app does not claim a test "
           "with real students.")
def _():
    at = go(start(), "About")
    text = " ".join([m.value for m in at.markdown] + infos(at) + captions(at))
    heads = [h.value for h in at.subheader]
    source = "ADEM" in text and "Luxembourg's public employment service" in text
    malaysia = "Data sources" in heads and any(i.startswith("**Luxembourg is not Malaysia.**") and "DOSM" in i
                                               for i in infos(at))
    no_claim = "not been tested with real students" in text and "real students is planned" not in text
    reminders = []
    for page in ("My careers", "My skill gaps"):
        p = go(example("data"), page)
        how = [e for e in list(p.expander) + list(p.get("status"))       # an expander with an icon is listed as a status
               if e.proto.label == "How to read this page"]
        reminders.append(bool(how) and any("from **Luxembourg**" in m.value for m in how[0].markdown))
    ok = source and malaysia and no_claim and all(reminders)
    return (f"source named (ADEM, Luxembourg): {source}; 'Luxembourg is not Malaysia' with DOSM figures: {malaysia}; "
            f"reminder on My careers and My skill gaps: {all(reminders)}; says it was not tested with real students: "
            f"{no_claim}"), ok and not problems(at)


def run_task_case(c):
    actual, ok = c["run"]()
    return {**{k: v for k, v in c.items() if k != "run"}, "Actual result": re.sub(r"\*+", "", actual), "Result": yes(ok),
            "Notes": FIXED.get(c["ID"], "")}


# ---------------------------------------------------------------- 2. the proposal's simulated student profiles
NOT_INPUT = "The programme ({}) is not an input in the app, which works from skills only."
PROPOSAL = [
    dict(id="TC01", profile="Computer Science student with Python and SQL skills", interest="Data Scientist",
         expected="System identifies missing skills and recommends relevant skills.",
         skills=["Python (computer programming)", "SQL"], career="Data Scientist / Machine Learning Engineer",
         matched="Python and SQL are the app's Python (computer programming) and SQL. Data Scientist is the app's Data "
                 "Scientist / Machine Learning Engineer. " + NOT_INPUT.format("Computer Science"),
         extra=("Machine learning among the top 10 (the proposal's own example, section 3.10.2)",
                lambda tech, roles: "Machine learning" in [n for n, _ in tech])),
    dict(id="TC02", profile="Information Technology student with networking and Linux skills",
         interest="Cybersecurity Analyst", expected="System identifies skill gaps based on job requirements.",
         skills=["ICT networking hardware", "operating systems"], career="IT Security, Risk & Audit Specialist",
         matched="Networking is entered as ICT networking hardware. Linux is not one of the app's skills (the ADEM data "
                 "tag it only as Kali Linux, in 12 IT ads), so Operating systems is used: its ESCO description names "
                 "Linux, and the search box shows it as Operating systems (Linux, Windows, macOS). The app has no Cybersecurity Analyst; its security career is IT Security, Risk & Audit "
                 "Specialist. " + NOT_INPUT.format("Information Technology")),
    dict(id="TC03", profile="Computer Science student with Java and HTML skills", interest="Software Developer",
         expected="System provides suitable career and skill recommendations.",
         skills=["Java (computer programming)", "use markup languages"], career=None,
         matched="Java is the app's Java (computer programming). HTML is not a skill name in the ADEM data, so Use "
                 "markup languages is used: its ESCO description names HTML, and the search box shows it as Use markup "
                 "languages (HTML). Software Developer is one of the app's 7 "
                 "roles, split into 7 careers, so the first career shown is used. " + NOT_INPUT.format("Computer Science"),
         extra=("the first career is in the Software Developer role", lambda tech, roles: roles[0] == "Software Developer")),
    dict(id="TC04", profile="Student with incomplete skill information", interest="Data Analyst",
         expected="System handles missing information appropriately.",
         inputs=[[], ["SQL"], ["Python (computer programming)", "SQL", "use spreadsheets software", "statistics",
                               "data analytics"]],
         career="Business Data Analyst",
         matched="Data Analyst is the app's Business Data Analyst (closest ESCO occupation: data analyst, clear match). "
                 "Incomplete is taken as fewer than the 6 skills the app needs: none, one, and five."),
    dict(id="TC05", profile="Computer Science student with Python, SQL and Excel skills", interest="Data Analyst",
         expected="System compares existing skills with job requirements and identifies any skill gaps.",
         skills=["Python (computer programming)", "SQL", "use spreadsheets software"], career="Business Data Analyst",
         matched="Excel is not a skill name in the ADEM data, so Use spreadsheets software is used (the search box shows it "
                 "as Use spreadsheets software (Excel)). Data Analyst is the "
                 "app's Business Data Analyst (closest ESCO occupation: data analyst, clear match). "
                 + NOT_INPUT.format("Computer Science")),
]
PROPOSAL_CRITERIA = {"TC04": ["Input validation"]}
DEFAULT_PROPOSAL_CRITERIA = ["Functionality", "Accuracy", "Input validation"]


def proposal_expected(tc):
    if "inputs" in tc:
        return (f"Proposal: {tc['expected']} Checked: with 0, 1 and 5 skills, My careers, My skill gaps and Jobs beyond "
                "IT show no results, say how many skills are still needed (no skills yet, 5 more, 1 more) and link back "
                f"to My skills, so {tc['career']} cannot be chosen yet; About still opens; no error.")
    n = len(tc["skills"])
    fill = FILLERS[:ah.MIN_SKILLS - n]
    career = tc["career"] or "the first career shown"
    out = (f"Proposal: {tc['expected']} Checked: (A) with only the profile's {n} skills, My careers, My skill gaps and "
           f"Jobs beyond IT show no results and ask for {ah.MIN_SKILLS - n} more (the 6-skill rule of Phase 8 Step 6); "
           f"(B) completed to 6 skills with {len(fill)} soft skills ({names(fill)}): the lists for {career} hold 10 "
           "technical & business and 5 soft skills to learn, none that the student has or implies, with at least one "
           "in-demand skill in the top 5")
    if tc.get("extra"):
        out += f"; {tc['extra'][0]}"
    return out + "; no error."


def run_proposal(tc):
    """Enter a proposal profile in the app and check it; returns the table row and whether it passed."""
    row = {"ID": tc["id"], "Profile in the proposal (Table 3.14)": tc["profile"],
           "Career interest in the proposal": tc["interest"]}
    if "inputs" in tc:                                     # TC04: incomplete information
        row.update({"Simulated profile used in the app": "; ".join(names(s) if s else "no skills" for s in tc["inputs"]),
                    "Career used in the app": tc["career"]})
        parts, ok = [], True
        for skills in tc["inputs"]:
            at = chosen(skills) if skills else start()
            locked = locked_everywhere(at, len(skills))
            about = go(at, "About")
            good = locked and title(about) == "About" and not problems(about)
            ok &= good
            parts.append(f"{len(skills)} skill{'s' if len(skills) != 1 else ''}: {'as expected' if good else 'NOT as expected'}")
        actual = ("; ".join(parts) + ". Each results screen showed no results, the number of skills still needed and a "
                  "button back to My skills; the career picker did not appear; About opened.") if ok else "; ".join(parts)
    else:
        skills = tc["skills"]
        n = len(skills)
        full = skills + FILLERS[:ah.MIN_SKILLS - n]
        row.update({"Simulated profile used in the app": f"{names(skills)} (+ {names(full[n:])} to reach 6)",
                    "Career used in the app": tc["career"] or "the first career shown"})
        a_ok = locked_everywhere(chosen(skills), n)                      # (A) as written
        at = go(chosen(full), "My careers")                               # (B) completed to 6 skills
        errs = problems(at)
        careers, lines = boxes(at), fits(at)
        roles = [r or c for (r, _), c in zip(lines, careers)]
        career = tc["career"] or careers[0]
        go(at, "My skill gaps")
        at.selectbox(key="gap_career").set_value(career).run()
        errs += problems(at)
        tech, soft = gap_lists(at)
        have = set(shown(known_and_implied(full)))
        checks = {"A": a_ok, "lists": len(tech) == 10 and len(soft) == 5,
                  "c": not ({n_ for n_, _ in tech + soft} & have), "d": any(w in IN_DEMAND for _, w in tech[:5])}
        extra = ""
        if tc.get("extra"):
            checks["extra"] = tc["extra"][1](tech, roles)
            extra = f"; {tc['extra'][0]}: {checks['extra']}"
        ok = all(checks.values()) and not errs
        actual = (f"(A) all 3 screens locked, asking for {ah.MIN_SKILLS - n} more: {a_ok}. (B) top 3: "
                  f"{'; '.join(f'{c} ({r}, {f})' for c, r, (_, f) in zip(careers, roles, lines))}. {career}: "
                  f"{len(tech)} + {len(soft)} skills to learn, first 5: {', '.join(n_ for n_, _ in tech[:5])}; "
                  f"none that the student has or implies: {checks['c']}; in-demand skill in the top 5: {checks['d']}"
                  f"{extra}; errors: {'none' if not errs else '; '.join(errs)[:200]}")
    row.update({"How the proposal's names were matched": tc["matched"], "Expected result": proposal_expected(tc),
                "Actual result": re.sub(r"\*+", "", actual), "Result": yes(ok),
                "Criteria (proposal Table 3.15)": ", ".join(PROPOSAL_CRITERIA.get(tc["id"], DEFAULT_PROPOSAL_CRITERIA))})
    return row, ok


# ---------------------------------------------------------------- 3. summary of all Phase 9 functional tests
FT_CRITERIA = {   # Step 5's screens and edge cases (09_functional_tests.csv) by the proposal's criteria
    "Functionality": ["FT-02", "FT-03", "FT-04", "FT-06", "FT-08", "FT-13", "FT-14", "FT-16", "FT-17", "FT-19", "FT-21",
                      "FT-22", "FT-27", "FT-28", "FT-29", "FT-31", "FT-32"],
    "Input validation": ["FT-01", "FT-05", "FT-09", "FT-10", "FT-11", "FT-15", "FT-18", "FT-23", "FT-26"],
    "Accuracy": ["FT-12", "FT-20", "FT-24", "FT-25"],
    "Reliability": ["FT-07", "FT-30"],
    "Recommendation consistency": ["FT-33"],
}
PERSONA_CRITERIA = ["Accuracy", "Recommendation consistency"]   # expected careers, and the same answers as Phase 8


def summary(ft_cases, personas, tasks, profiles):
    persona_ok = personas["Checks passed"].map(lambda s: s.split(" of ")[0] == s.split(" of ")[1])
    parts = [("Step 5: screens and edge cases (09_functional_tests.csv)", ft_cases.ID, ft_cases.Result == "Pass"),
             ("Step 5: Phase 8 personas (09_functional_personas.csv)", personas.Persona, persona_ok),
             ("Step 6: task cases (09_task_cases.csv)", tasks.ID, tasks.Result == "Pass"),
             ("Step 6: proposal profiles (09_proposal_profiles.csv)", profiles.ID, profiles.Result == "Pass")]
    rows = []
    for name, ids, ok in parts:
        rows.append({"Part": "Table", "Name": name, "Cases": len(ids), "Pass": int(ok.sum()), "Fail": int((~ok).sum()),
                     "Failed cases": "; ".join(ids[~ok]) or "none"})
    all_ok = pd.concat([ok for _, _, ok in parts])
    all_ids = pd.concat([ids for _, ids, _ in parts])
    rows.append({"Part": "Table", "Name": "All Phase 9 functional tests", "Cases": len(all_ok), "Pass": int(all_ok.sum()),
                 "Fail": int((~all_ok).sum()), "Failed cases": "; ".join(all_ids[~all_ok.values]) or "none"})
    status = dict(zip(all_ids, all_ok))
    crit = {k: list(v) for k, v in FT_CRITERIA.items()}
    for p in personas.Persona:
        for k in PERSONA_CRITERIA:
            crit[k].append(p)
    for frame in (tasks, profiles):
        for cid, cs in zip(frame.ID, frame["Criteria (proposal Table 3.15)"]):
            for k in cs.split(", "):
                crit[k].append(cid)
    for k, desc in CRITERIA.items():
        ids = crit[k]
        fails = [i for i in ids if not status[i]]
        rows.append({"Part": "Criterion (proposal Table 3.15)", "Name": f"{k}: {desc}", "Cases": len(ids),
                     "Pass": len(ids) - len(fails), "Fail": len(fails), "Failed cases": "; ".join(fails) or "none",
                     "Cases (IDs)": "; ".join(ids)})
    return pd.DataFrame(rows)


def write_tables():
    ft.write_tables()                                                     # Step 5's two tables, run again
    tasks = pd.DataFrame([run_task_case(c) for c in TASK_CASES])
    profiles = pd.DataFrame([run_proposal(tc)[0] for tc in PROPOSAL])
    tasks.to_csv(TABLES / "09_task_cases.csv", index=False)
    profiles.to_csv(TABLES / "09_proposal_profiles.csv", index=False)
    s = summary(pd.read_csv(TABLES / "09_functional_tests.csv"), pd.read_csv(TABLES / "09_functional_personas.csv"),
                tasks, profiles)
    s.to_csv(TABLES / "09_evaluation_summary.csv", index=False)
    print(f"Task cases: {(tasks.Result == 'Pass').sum()} of {len(tasks)} pass. "
          f"Proposal profiles: {(profiles.Result == 'Pass').sum()} of {len(profiles)} pass.")
    print(s[["Name", "Cases", "Pass", "Fail", "Failed cases"]].to_string(index=False))
    print("Saved reports/tables/09_task_cases.csv, 09_proposal_profiles.csv and 09_evaluation_summary.csv")
    return (tasks.Result == "Pass").all() and (profiles.Result == "Pass").all()


# ---------------------------------------------------------------- as unit tests
class TaskCaseTests(unittest.TestCase):
    """One test per task case."""


class ProposalProfileTests(unittest.TestCase):
    """One test per proposal profile (TC01-TC05)."""


class SearchBoxRule(unittest.TestCase):
    def test_rule_matches_streamlit(self):
        """The re-done search rule: characters in order, case ignored (as Streamlit 1.50's hasMatch)."""
        self.assertIn("SQL", search_box("sql"))
        self.assertIn("MySQL", search_box("SQL"))                       # inside a word
        self.assertIn("Statistical quality control", search_box("SQL"))  # letters in order, not side by side
        self.assertEqual(search_box("HTML"), ["Markup languages (e.g. HTML)"])  # the everyday name (T1-3; 15 Dec 2026)


def _task_test(c):
    def test(self):
        actual, ok = c["run"]()
        self.assertTrue(ok, f"{c['ID']}: {actual}")
    return test


def _proposal_test(tc):
    def test(self):
        row, ok = run_proposal(tc)
        self.assertTrue(ok, row["Actual result"])
    return test


for _c in TASK_CASES:
    setattr(TaskCaseTests, "test_" + _c["ID"].replace("-", "_"), _task_test(_c))
for _tc in PROPOSAL:
    setattr(ProposalProfileTests, "test_" + _tc["id"], _proposal_test(_tc))


if __name__ == "__main__":
    sys.exit(0 if write_tables() else 1)
