"""Functional tests of the Carevolve prototype (Phase 9 Step 5, RO3): the test-case tables for the thesis.

Every case runs the real app without a browser (Streamlit's AppTest), does what a student would do (choose skills,
press buttons, pick a career), reads the screens, and compares them with an expected result written down beforehand.

1. Personas: the 7 student personas of Phase 8 Step 6 (notebook 08), with the checks set there before they were run
   ((a)-(e) in reports/tables/08_personas_checks.csv), now read off the app's screens. The screens are also compared
   with the engine's answers saved in Phase 8 (08_personas_careers.csv, 08_personas_gaps.csv, 08_personas_other_jobs.csv).
2. Screens and edge cases: what each screen must do (the 6-skill rule, implied skills, Malay, links, notes, any-career
   gaps, the empty case, About, privacy settings), one row per case.

Run with the other app tests:   .venv/bin/python -m unittest discover -s tests
Write the two tables:           .venv/bin/python tests/test_functional.py
    -> reports/tables/09_functional_personas.csv and reports/tables/09_functional_tests.csv
"""
import json
import re
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_app import (ASSETS, ROOT, SOFT_ONLY, ah, career_cards_shown, demand_charts, home,  # noqa: E402
                      job_asks_shown, job_cards_shown, rec, start, studio_catalogue, studio_send,
                      tab_labels)  # (the shared set-up of the app tests; it puts the project folder on the path)
from src import skill_names as sn  # noqa: E402

TABLES = ROOT / "reports" / "tables"
OFFERED = set(ah.skill_table(ASSETS["features"]).label)          # the 436 skills the search box offers
PAGES = {"My skills": "screens/my_skills.py", "My careers": "screens/my_careers.py",
         "My skill gaps": "screens/my_skill_gaps.py", "Jobs beyond IT": "screens/other_jobs.py",
         "About": "screens/about.py"}
IN_DEMAND = ("In demand and growing", "In demand and steady")     # Priority and Core in the app's words
NA = "not applicable"                                             # no expectation was set for this check


# ---------------------------------------------------------------- reading the screens
def problems(at):
    """Error or warning boxes on the screen (any one fails a case)."""
    return [str(e.value) for e in at.exception] + [str(w.value) for w in at.warning]


def title(at):
    return at.title[0].value if at.title else ""


def go(at, page):
    """Open a screen from the navigation, keeping the student's skills."""
    return at.switch_page(PAGES[page]).run()


def chosen(skills):
    """Start the app and choose the skills in the search box, as a student would."""
    return start().multiselect(key="picker").set_value(list(skills)).run()


def example(key):
    """Start the app from an example-student link (?example=data)."""
    return start(example=key)


def progress_text(at):
    return at.get("progress")[0].proto.text


def infos(at):
    return [i.value for i in at.info]


def captions(at):
    return [c.value for c in at.caption]


def boxes(at):
    """The names on a screen's numbered cards, in order: the careers on My careers, the jobs on Jobs beyond IT."""
    return [c for _, c, _, _ in career_cards_shown(at)] + [n for _, n in job_cards_shown(at)]


def fits(at):
    """My careers: each career card's role and fit, as (role, fit); role is None for a role without a specific career."""
    return [(role, fit) for _, _, role, fit in career_cards_shown(at)]


def gap_lists(at):
    """My skill gaps: the two lists as [(shown name, label in words)], technical & business first."""
    names = [g.group(1) for g in (re.match(r"^\*\*\d+\. (.+)\*\*$", m.value) for m in at.markdown) if g]
    words = [g.group(1) for g in (re.search(r"-badge\[:material/[a-z_]+: (.+)\]$", m.value) for m in at.markdown) if g]
    sizes = [int(g.group(1)) for g in (re.search(r"\((\d+)\)$", t) for t in tab_labels(at)) if g]   # "... (10)"
    items = list(zip(names, words))
    return items[:sizes[0]], items[sizes[0]:sizes[0] + sizes[1]]


def shown(labels):
    """Skill labels as the screens show them (since 15 Dec 2026 the recognisable names of src/skill_names.py, e.g.
    'Python' for 'Python (computer programming)'; before, the ESCO label with a capital first letter)."""
    return [sn.name(s) for s in labels]


def known_and_implied(skills):
    cols, _ = rec.skill_columns(skills, ASSETS["features"])
    labels = ASSETS["features"].label.values
    return [labels[c] for c in rec.expand_skills(cols, ASSETS["implies"])]


def yes(ok):
    return "Pass" if ok else "FAIL"


# ---------------------------------------------------------------- 1. personas (Phase 8 Step 6)
# Copied from notebook 08 (cell "PERSONAS"): the skills and the expectations written down before the personas were run.
PERSONAS = {
    "Second-year CS student": dict(
        skills=["Java (computer programming)", "SQL", "English", "object-oriented modelling", "web programming", "MySQL",
                "work in teams", "Bahasa Melayu"],
        expect_role=["Software Developer"], expect_career=None, app_example="Second-year computer science student"),
    "Data science student": dict(
        skills=["Python (computer programming)", "statistics", "machine learning", "data analytics", "SQL", "data mining",
                "English"],
        expect_role=["Software Developer"], expect_career=["Data Scientist / Machine Learning Engineer"],
        app_example="Data science student"),
    "Network (netcentric) student": dict(
        skills=["Cisco", "operating systems", "troubleshoot", "maintain internet protocol configuration",
                "ICT networking hardware", "concepts of telecommunications", "English"],
        expect_role=["Systems Administrator", "IT Support and Expertise", "Telecom Network Engineer"],
        expect_career=["Infrastructure & Network Support Specialist", "Telecom Network Engineer"],
        app_example="Network (netcentric) student"),
    "Information systems student": dict(
        skills=["business analysis", "analyse business requirements", "business processes", "SQL", "project management",
                "use microsoft office", "communication"],
        expect_role=["IT Consultant / Business Analyst", "Software Developer"],
        expect_career=["IT Consultant / Business Analyst"], app_example="Information systems student"),
    "Web and mobile student": dict(
        skills=["JavaScript", "JavaScript Framework", "CSS", "PHP", "web programming", "MySQL",
                "Android (mobile operating systems)", "design prototypes"],
        expect_role=["Software Developer"], expect_career=["Web Developer"], app_example="Web and mobile student"),
    "Cyber security student": dict(
        skills=["cyber security", "security threats", "penetration testing tool", "ensure information security",
                "operating systems", "risk management", "English"],
        expect_role=["IT Support and Expertise"], expect_career=["IT Security, Risk & Audit Specialist"],
        app_example="Cyber security student"),
    "First-year student, few skills": dict(
        skills=["use microsoft office", "English", "work in teams"], expect_role=None, expect_career=None,
        app_example=None),
}


def phase8(name):
    """What the engine answered for the persona in Phase 8 (saved tables)."""
    car = pd.read_csv(TABLES / "08_personas_careers.csv")
    gap = pd.read_csv(TABLES / "08_personas_gaps.csv")
    job = pd.read_csv(TABLES / "08_personas_other_jobs.csv")
    chk = pd.read_csv(TABLES / "08_personas_checks.csv").set_index("persona")
    car, gap, job = car[car.persona == name].sort_values("rank"), gap[gap.persona == name], job[job.persona == name]
    lists = {k: list(g.sort_values("rank").skill) for k, g in gap.groupby("list")}
    return {"careers": list(car.career), "fits": [ah.pct_text(p) for p in car["probability %"]],
            "tech5": shown(lists.get("technical & business", [])), "soft3": shown(lists.get("soft skills & languages", [])),
            "jobs": list(job.occupation), "jobs_n": int(chk.loc[name, "non-IT jobs shown"]),
            "checks": chk.loc[name, "checks passed"]}


def expected_text(p, n_chosen):
    if n_chosen < ah.MIN_SKILLS:
        return (f"Fewer than {ah.MIN_SKILLS} skills: the app asks for {ah.MIN_SKILLS - n_chosen} more and shows no careers, "
                "skill gaps or jobs beyond IT (Phase 8 hand-off: enforce 6 skills).")
    out = f"First role: {' or '.join(p['expect_role'])}."
    if p["expect_career"]:
        out += f" Career in the top 3: {' or '.join(p['expect_career'])}."
    return out


def run_persona(name):
    """Type the persona's skills into the app, go through the four screens and apply the pre-set checks."""
    p = PERSONAS[name]
    skills = [s for s in p["skills"] if s in OFFERED]
    not_offered = [s for s in p["skills"] if s not in OFFERED]
    p8 = phase8(name)
    errors = []
    row = {"Persona": name,
           "Skills chosen": f"{len(skills)}" + (f" ({', '.join(not_offered)} is not offered)" if not_offered else ""),
           "Expected (set before the test)": expected_text(p, len(skills))}

    at = chosen(skills)
    errors += problems(at)
    unlocked = not at.button(key="to_careers").disabled
    malay_offered = [o for o in at.multiselect(key="picker").options if re.search("malay|melayu|bahasa", o, re.I)]
    malay_note = any("such as Malay do not appear in the data" in c for c in captions(at))
    checks = {}
    if not_offered:     # (e) in Phase 8 the engine reported unknown names; in the app they cannot be chosen, and are explained
        checks["e"] = not malay_offered and malay_note

    if len(skills) < ah.MIN_SKILLS:
        need = ah.MIN_SKILLS - len(skills)
        gates = []
        for page in ("My careers", "My skill gaps", "Jobs beyond IT"):
            go(at, page)
            errors += problems(at)
            gates.append(any(f"({need} more needed)" in i for i in infos(at)) and not boxes(at)
                         and not demand_charts(at))
        checks["6"] = (not unlocked) and f"Choose {need} more" in progress_text(at.switch_page(PAGES["My skills"]).run()) and all(gates)
        row.update({"First career shown (role, fit)": "none (locked)",
                    "6-skill rule": f"{yes(checks['6'])}: careers locked, asks for {need} more on every screen"})
    else:
        checks["6"] = unlocked
        row["6-skill rule"] = f"{yes(unlocked)}: unlocked with {len(skills)} skills"
        go(at, "My careers")
        errors += problems(at)
        careers, lines = boxes(at), fits(at)
        roles = [r or c for (r, _), c in zip(lines, careers)]
        row["First career shown (role, fit)"] = f"{careers[0]} ({roles[0]}, {lines[0][1]} fit)"
        if p["expect_role"]:
            checks["a"] = roles[0] in p["expect_role"]
        if p["expect_career"]:
            checks["b"] = bool(set(careers) & set(p["expect_career"]))
        same_careers = careers == p8["careers"] and [f for _, f in lines] == p8["fits"]

        go(at, "My skill gaps")
        errors += problems(at)
        have = set(shown(known_and_implied(skills)))
        first_tech, first_soft = gap_lists(at)
        seen = set()
        for career in careers:                    # (c) is checked on the lists of all three careers, as in Phase 8
            at.selectbox(key="gap_career").set_value(career).run()
            errors += problems(at)
            tech, soft = gap_lists(at)
            seen |= {n for n, _ in tech + soft}
        checks["c"] = not (seen & have)
        checks["d"] = any(w in IN_DEMAND for _, w in first_tech[:5])
        same_gaps = [n for n, _ in first_tech[:5]] == p8["tech5"] and [n for n, _ in first_soft[:3]] == p8["soft3"]

        go(at, "Jobs beyond IT")
        errors += problems(at)
        jobs = boxes(at)
        same_jobs = jobs == p8["jobs"] and len(jobs) == p8["jobs_n"]
        checks["8"] = same_careers and same_gaps and same_jobs
        row["Jobs beyond IT shown"] = f"{len(jobs)} (Phase 8: {p8['jobs_n']})"
        row["Same careers, gaps and jobs as Phase 8"] = yes(checks["8"]) + (
            "" if checks["8"] else f" (careers {same_careers}, gaps {same_gaps}, jobs {same_jobs})")

    checks["x"] = not errors
    names = {"a": "(a) expected role first", "b": "(b) expected career in top 3",
             "c": "(c) no skill the student has or implies in the gap lists",
             "d": "(d) an in-demand skill in the top 5 gaps", "e": "(e) a name the app does not know is explained"}
    for k, col in names.items():
        row[col] = yes(checks[k]) if k in checks else NA
    row["Errors on screen"] = "none" if not errors else "; ".join(errors)[:300]
    row["Phase 8 engine checks"] = p8["checks"]
    row["Checks passed"] = f"{sum(checks.values())} of {len(checks)}"
    row["_ok"] = all(checks.values())
    return row


# ---------------------------------------------------------------- 2. screens and edge cases
CASES = []


def case(cid, screen, test, steps, expected):
    def add(run):
        CASES.append({"ID": cid, "Screen": screen, "Test case": test, "Steps (input)": steps,
                      "Expected result": expected, "run": run})
        return run
    return add


@case("FT-01", "Home and My skills", "The app opens on its homepage; 'Get started' opens My skills, with no skills",
      "Open the app; press 'Get started'.",
      "The homepage offers 'Get started' and 'Try an example'; then the My skills screen; no skills; 'See my careers' "
      "locked; the progress bar asks for 6 skills.")
def _():
    at = home()
    keys = [b.key for b in at.button]
    on_home = keys[:2] == ["home_start", "home_example"] and not problems(at)
    at.button(key="home_start").click().run()
    locked = at.button(key="to_careers").disabled
    msg = progress_text(at)
    ok = on_home and title(at) == "My skills" and at.session_state["skills"] == [] and locked and "Choose 6 more" in msg
    return f"homepage buttons: {', '.join(keys[:2])}; then '{title(at)}' screen; {len(at.session_state['skills'])} skills; " \
           f"button {'locked' if locked else 'open'}; progress: \"{msg}\"", ok and not problems(at)


@case("FT-02", "My skills", "Search and choose skills",
      "Type and choose 'Python (computer programming)' and 'statistics' in the search box.",
      "Both are in the student's list and in the 'Your skills' box, the profile counts 2 of 6; careers still locked.")
def _():
    two = ["Python (computer programming)", "statistics"]
    at = chosen(two)
    box = at.multiselect(key="picker").value
    msg = progress_text(at)
    ok = (at.session_state["skills"] == two and box == two and msg.startswith("2 of 6 skills selected")
          and at.button(key="to_careers").disabled)
    return f"list: {at.session_state['skills']}; 'Your skills' box: {box}; profile: \"{msg}\"; careers locked", \
        ok and not problems(at)


@case("FT-03", "My skills", "A skill implied by another is explained", "Choose 'SQL Server'.",
      "A note says SQL is counted too, because the student knows SQL Server.")
def _():
    at = chosen(["SQL Server"])
    note = [i for i in infos(at) if i.startswith("We also count")]
    ok = bool(note) and "**SQL**, because you know SQL Server" in note[0]
    return (note[0] if note else "no note"), ok and not problems(at)


@case("FT-04", "My skills", "Browse skills by type and area",
      "After choosing English, filter the skill studio to Technical and the area 'Data & AI', and click 'machine learning' "
      "and 'statistics'.",
      "Both are offered under that filter, are added to the same list, and appear in the 'Your skills' box.")
def _():
    at = chosen(["English"])
    offered = {(c["k"], c["a"], c["l"]) for c in studio_catalogue(at)}
    under = {("Technical", "Data & AI", "machine learning"), ("Technical", "Data & AI", "statistics")} <= offered
    studio_send(at, ["English", "machine learning", "statistics"])       # the studio's message after the two clicks
    want = ["English", "machine learning", "statistics"]
    ok = under and at.session_state["skills"] == want and at.multiselect(key="picker").value == want
    return f"offered under Technical / Data & AI: {under}; list: {at.session_state['skills']}; 'Your skills' box: " \
           f"{at.multiselect(key='picker').value}", ok and not problems(at)


@case("FT-05", "My skills", "Boundary of the 6-skill rule", "Choose 5 skills, then a 6th.",
      "With 5: careers locked, 'Choose 1 more'; with 6: unlocked.")
def _():
    five = ["Python (computer programming)", "statistics", "machine learning", "data analytics", "SQL"]
    at = chosen(five)
    lock5, msg5 = at.button(key="to_careers").disabled, progress_text(at)
    at.multiselect(key="picker").set_value(five + ["data mining"]).run()
    lock6, msg6 = at.button(key="to_careers").disabled, progress_text(at)
    ok = lock5 and "Choose 1 more" in msg5 and not lock6
    return f"5 skills: {'locked' if lock5 else 'open'}, \"{msg5}\"; 6 skills: {'locked' if lock6 else 'open'}, \"{msg6}\"", \
        ok and not problems(at)


@case("FT-06", "My skills", "Start from an example student",
      "Open 'Try an example' on My skills, choose 'Data science student', press 'Use these skills', then "
      "'See my careers'.",
      "Its 7 skills are filled in; careers unlocked; My careers opens.")
def _():
    at = start()
    at.selectbox(key="example_choice").select("Data science student").run()
    at.button(key="use_example").click().run()
    filled = at.session_state["skills"] == ah.EXAMPLES["Data science student"]
    unlocked = not at.button(key="to_careers").disabled
    at.button(key="to_careers").click().run()
    ok = filled and unlocked and title(at) == "My careers"
    return f"{len(at.session_state['skills'])} skills filled in; unlocked: {unlocked}; then '{title(at)}' opened", \
        ok and not problems(at)


@case("FT-07", "All screens", "The skills stay when moving between screens",
      "Choose 6 skills, open My careers, then go back to My skills.",
      "The same 6 skills are in the search box and ticked in the skill studio.")
def _():
    six = ah.EXAMPLES["Cyber security student"][:6]
    at = chosen(six)
    go(at, "My careers")
    go(at, "My skills")
    ticked = json.loads(at.get("component_instance")[0].proto.json_args)["selected"]
    ok = at.multiselect(key="picker").value == six and ticked == six
    return f"search box after coming back: {len(at.multiselect(key='picker').value)} skills, same as chosen: " \
           f"{at.multiselect(key='picker').value == six}", ok and not problems(at)


@case("FT-08", "All screens", "Clear all skills",
      "Start with the network example, press 'Clear all skills' under 'Your skills' and confirm, open My careers.",
      "No skills; the search box is empty; My careers asks for skills again.")
def _():
    at = example("network")
    at.button(key="clear_all").click().run()
    at.button(key="confirm_ok").click().run()           # since 17 Dec 2026 the dialog asks first
    empty = at.session_state["skills"] == [] and at.multiselect(key="picker").value == []
    go(at, "My careers")
    gate = [i for i in infos(at) if i.startswith("Add at least 6 skills")]
    ok = empty and bool(gate) and not boxes(at)
    return f"skills after clearing: {len(at.session_state['skills'])}; My careers: \"{gate[0] if gate else 'no message'}\"", \
        ok and not problems(at)


@case("FT-09", "My skills", "Links to example students",
      "Open the app with ?example=network, then with ?example=nonsense.",
      "The network student's 7 skills are filled in; an unknown link is ignored without an error.")
def _():
    at = example("network")
    good = at.session_state["skills"] == ah.EXAMPLES["Network (netcentric) student"] and not problems(at)
    bad = example("nonsense")
    ok = good and bad.session_state["skills"] == [] and not problems(bad)
    return f"?example=network: {len(at.session_state['skills'])} skills; ?example=nonsense: " \
           f"{len(bad.session_state['skills'])} skills, errors: {len(problems(bad))}", ok


@case("FT-10", "My skills", "Malay is not in the data (Phase 8 hand-off)",
      "Look for 'Malay', 'Melayu' or 'Bahasa' among the skills the search box offers.",
      "None is offered; the languages note says Malay does not appear in the data.")
def _():
    at = start()
    opts = at.multiselect(key="picker").options
    found = [o for o in opts if re.search("malay|melayu|bahasa", o, re.I)]
    note = [c for c in captions(at) if c.startswith("**Languages:**")]
    ok = not found and bool(note) and "such as Malay do not appear in the data" in note[0]
    return f"{len(opts)} skills offered, {len(found)} with Malay; note: \"{note[0] if note else ''}\"", ok and not problems(at)


@case("FT-11", "My careers", "Fewer than 6 skills",
      "Choose 4 skills, open My careers, press 'Go to My skills'.",
      "No careers; a message asks for 2 more skills; the button goes back to My skills.")
def _():
    at = chosen(ah.EXAMPLES["Data science student"][:4])
    go(at, "My careers")
    msg = infos(at)[0] if infos(at) else ""
    hidden = not boxes(at)
    at.button(key="to_skills").click().run()
    ok = "(2 more needed)" in msg and hidden and title(at) == "My skills"
    return f"\"{msg}\"; careers shown: {not hidden}; button opened '{title(at)}'", ok and not problems(at)


@case("FT-12", "My careers", "Careers for the data science student", "Example: data science student; open My careers.",
      "3 careers by fit; first Data Scientist / Machine Learning Engineer (Software Developer role); Malaysian job group "
      "Systems analysts; a demand chart for each; a note that this career took shape from about 2019.")
def _():
    at = go(example("data"), "My careers")
    careers, lines = boxes(at), fits(at)
    charts = demand_charts(at)
    group = "Malaysian job group: **Systems analysts**" in [m.value for m in at.markdown]
    note = any("2019" in c for c in captions(at))
    ok = (len(careers) == 3 and careers[0] == "Data Scientist / Machine Learning Engineer" and lines[0][0] == "Software Developer"
          and group and charts == 3 and note)
    return (f"{'; '.join(f'{c} ({r or c}, {f})' for c, (r, f) in zip(careers, lines))}; Systems analysts shown: {group}; "
            f"charts: {charts}; 2019 note: {note}"), ok and not problems(at)


@case("FT-13", "My careers", "Two careers with fits far apart, and a small role",
      "Example: network student; open My careers.",
      "No 'Close call' note (removed on 15 Dec 2026: an untested display rule that called 53% against 31% close); the "
      "cards show each fit with its broad role; the small role's card says few job ads are for its role.")
def _():
    at = go(example("network"), "My careers")
    close = [i for i in infos(at) if "Close call" in i or "Telecom Network Engineer" in i]
    small = [c for c in captions(at) if "Few job ads" in c]
    fits_shown = [f for _, f in fits(at)]
    ok = not close and bool(small) and fits_shown[:2] == ["53%", "31%"]
    return (f"close-call note: {'none' if not close else close[0]}; fits shown: {', '.join(fits_shown)}; small-role "
            f"notes: {len(small)}"), ok and not problems(at)


@case("FT-14", "My careers", "Weak second and third careers", "Example: CS student; open My careers.",
      "First career above 90%; the 2nd and 3rd (under 5%) are marked as a weak fit shown for comparison.")
def _():
    at = go(example("cs"), "My careers")
    lines = fits(at)
    weak = [c for c in captions(at) if "weak fit" in c]
    first = int(lines[0][1].rstrip("%")) if lines[0][1][0].isdigit() else 0
    ok = first > 90 and len(weak) == 2
    return f"fits: {', '.join(f for _, f in lines)}; weak-fit notes: {len(weak)}", ok and not problems(at)


@case("FT-15", "My careers", "Only soft skills", "Choose 6 soft skills (communication, work in teams, English, ...); "
      "open My careers.",
      "Roles without a specific career; a note that no role stands out and technical skills are needed; no demand charts.")
def _():
    at = go(chosen(SOFT_ONLY), "My careers")
    lines = fits(at)
    note = [i for i in infos(at) if "No role stands out" in i]
    charts = demand_charts(at)
    ok = len(lines) == 3 and all(r is None for r, _ in lines) and bool(note) and charts == 0
    return f"careers: {', '.join(boxes(at))} (all roles: {all(r is None for r, _ in lines)}); note: " \
           f"\"{note[0] if note else 'none'}\"; charts: {charts}", ok and not problems(at)


@case("FT-16", "My careers", "More details for students who want the codes",
      "Example: data science student; open 'More details' of the first career.",
      "The MASCO 2020 code (2511), the closest ESCO occupation with its match strength, and the yearly shares as text.")
def _():
    at = go(example("data"), "My careers")
    det = [e for e in at.expander if e.label == "More details"]
    lines = [m.value for m in det[0].markdown] if det else []
    ok = (len(det) == 3 and any("MASCO 2020 code **2511**" in x for x in lines) and any("Closest ESCO occupation" in x for x in lines)
          and any("Share of IT job ads by year" in x for x in lines))
    return " | ".join(x.lstrip("- ") for x in lines[:2]), ok and not problems(at)


@case("FT-17", "My careers", "'Skills to learn' button",
      "Example: network student; press 'Skills to learn' on the 2nd career's card.",
      "My skill gaps opens with that career (Telecom Network Engineer) chosen.")
def _():
    at = go(example("network"), "My careers")
    at.button(key="gaps_2").click().run()
    ok = title(at) == "My skill gaps" and at.selectbox(key="gap_career").value == "Telecom Network Engineer"
    return f"'{title(at)}' opened for '{at.selectbox(key='gap_career').value}'", ok and not problems(at)


@case("FT-18", "My skill gaps", "Fewer than 6 skills", "Choose 5 skills; open My skill gaps.",
      "No lists; a message asks for 1 more skill.")
def _():
    at = go(chosen(ah.EXAMPLES["Web and mobile student"][:5]), "My skill gaps")
    msg = infos(at)[0] if infos(at) else ""
    ok = "(1 more needed)" in msg and not at.get("progress")
    return f"\"{msg}\"", ok and not problems(at)


@case("FT-19", "My skill gaps", "The two lists for the first career", "Example: data science student; open My skill gaps.",
      "Career #1 chosen; 10 technical & business skills and 5 soft skills & languages, each with a bar, a label in words "
      "and a small chart; first Data models.")
def _():
    at = go(example("data"), "My skill gaps")
    tech, soft = gap_lists(at)
    bars, charts = len(at.get("progress")), demand_charts(at)
    ok = (at.selectbox(key="gap_career").value == "Data Scientist / Machine Learning Engineer" and len(tech) == 10
          and len(soft) == 5 and bars == 15 and charts == 15 and tech[0][0] == "Data models")
    return f"career: {at.selectbox(key='gap_career').value}; {len(tech)} + {len(soft)} skills; bars {bars}, charts {charts}; " \
           f"first: {tech[0][0]} ({tech[0][1]})", ok and not problems(at)


@case("FT-20", "My skill gaps", "A skill the student already implies is not suggested",
      "Choose SQL Server, C#, ASP.NET, JavaScript, English, work in teams; look at the lists of all 3 careers.",
      "SQL (implied by SQL Server; it would otherwise be 2nd for the first career) and the chosen skills never appear.")
def _():
    six = ["SQL Server", "C#", "ASP.NET", "JavaScript", "English", "work in teams"]
    at = go(chosen(six), "My careers")
    careers = boxes(at)
    go(at, "My skill gaps")
    seen = set()
    for career in careers:
        at.selectbox(key="gap_career").set_value(career).run()
        tech, soft = gap_lists(at)
        seen |= {n for n, _ in tech + soft}
    bad = sorted(seen & set(shown(six + ["SQL"])))
    ok = not bad and len(seen) > 0
    return f"{len(seen)} different skills suggested over 3 careers; SQL or chosen skills among them: {bad or 'none'}", \
        ok and not problems(at)


@case("FT-21", "My skill gaps", "Any IT career, not only the top 3",
      "Example: CS student; pick 'Data Scientist / Machine Learning Engineer'.",
      "It says the career is not in the student's top 3 and shows its lists (first Python).")
def _():
    at = go(example("cs"), "My skill gaps")
    at.selectbox(key="gap_career").set_value("Data Scientist / Machine Learning Engineer").run()
    note = [m.value for m in at.markdown if m.value.startswith("Not in your top 3 careers")]
    tech, _ = gap_lists(at)
    ok = bool(note) and tech[0][0] == "Python"
    return f"\"{note[0] if note else 'no note'}\"; first: {tech[0][0]}", ok and not problems(at)


@case("FT-22", "My skill gaps", "Small role", "Example: network student; pick Telecom Network Engineer.",
      "A note says few job ads are for this role, so the lists are rough.")
def _():
    at = go(example("network"), "My skill gaps")
    at.selectbox(key="gap_career").set_value("Telecom Network Engineer").run()
    note = [i for i in infos(at) if "so these lists are rough" in i]
    return f"\"{note[0] if note else 'no note'}\"", bool(note) and not problems(at)


@case("FT-23", "My skill gaps", "A role without a specific career", "Choose 6 soft skills; open My skill gaps.",
      "The lists are for the whole Software Developer role, and a note says so.")
def _():
    at = go(chosen(SOFT_ONLY), "My skill gaps")
    note = [i for i in infos(at) if "Shown for the whole Software Developer role" in i]
    ok = at.selectbox(key="gap_career").value == "Software Developer" and bool(note)
    return f"career: {at.selectbox(key='gap_career').value}; note: \"{note[0] if note else 'none'}\"", ok and not problems(at)


@case("FT-24", "My skill gaps", "A declining skill is said in words (Phase 8 hand-off)",
      "Example: web and mobile student; open My skill gaps (Web Developer).",
      "'Markup languages' (ESCO: use markup languages) is labelled 'Still asked for, but losing ground'.")
def _():
    at = go(example("web"), "My skill gaps")
    tech, _ = gap_lists(at)
    hit = [(n, w) for n, w in tech if n == "Markup languages"]
    ok = at.selectbox(key="gap_career").value == "Web Developer" and hit == [("Markup languages", "Still asked for, but losing ground")]
    return f"{hit[0][0]}: '{hit[0][1]}'" if hit else "not in the list", ok and not problems(at)


@case("FT-25", "My skill gaps", "Each skill's demand and 2027 projection in words",
      "Example: data science student; open 'Why this skill and how to learn it' for each skill and read the line under "
      "its small chart.",
      "Skills that were forecast give their 2027 projection with a likely range; skills too rare to forecast say so.")
def _():
    at = go(example("data"), "My skill gaps")
    lines = [c for c in captions(at) if c.startswith("All IT ads:")]
    proj = [c for c in lines if re.search(r"in 2027 \(likely \d+\.\d-\d+\.\d%\)", c)]
    none = [c for c in lines if "no 2027 projection (too rare in 2015-2022 to forecast)" in c]
    ok = len(lines) == 15 and len(proj) + len(none) == 15 and proj and none
    return f"{len(proj)} with a projection (e.g. \"{proj[0] if proj else ''}\"); {len(none)} too rare to forecast", \
        bool(ok) and not problems(at)


@case("FT-26", "Jobs beyond IT", "Fewer than 6 skills", "Choose 3 skills; open Jobs beyond IT.",
      "No jobs; a message asks for 3 more skills.")
def _():
    at = go(chosen(["use microsoft office", "English", "work in teams"]), "Jobs beyond IT")
    msg = infos(at)[0] if infos(at) else ""
    ok = "(3 more needed)" in msg and not boxes(at)
    return f"\"{msg}\"", ok and not problems(at)


@case("FT-27", "Jobs beyond IT", "Jobs beyond IT for the data science student",
      "Example: data science student; open Jobs beyond IT.",
      "3 occupations; each lists at least 2 of the student's skills (at most 3 on the card, the rest under View "
      "details), each in 5% or more of its ads; each has a Malaysian job group (a mixed match names its second group "
      "under View details); the page says the percentages are observed mentions, not a prediction or a suggestion.")
def _():
    at = go(example("data"), "Jobs beyond IT")
    jobs = boxes(at)
    asks = job_asks_shown(at)                                   # each card's skill chips (at most 3 since 15 Dec 2026)
    pcts = [[v for _, v in a] for a in asks]
    groups = [m.value for m in at.markdown if m.value.startswith("Malaysian job group:")]
    second = [m.value for m in at.markdown if m.value.startswith("- MASCO 2020 code") and "a mixed match" in m.value
              and "next is" in m.value]
    label = any("observed mentions" in c and "not a prediction or a suggestion" in c for c in captions(at))
    ok = (len(jobs) == 3 and len(asks) == 3 and all(2 <= len(p) <= 3 and min(p) >= 5 for p in pcts) and len(groups) == 3
          and not any(" or " in g for g in groups) and len(second) == 1 and label)
    return f"{'; '.join(jobs)}; skills per card: {[len(p) for p in pcts]}, lowest share " \
           f"{min((min(p) for p in pcts if p), default=0)}%; mixed groups under View details: {len(second)}; label " \
           f"shown: {label}", ok and not problems(at)


@case("FT-28", "Jobs beyond IT", "No job beyond IT matches", "Example: CS student; open Jobs beyond IT.",
      "No occupations; a message says the skills are mostly wanted in IT; buttons offer, with counts, the skills most "
      "occupations outside IT ask for.")
def _():
    at = go(example("cs"), "Jobs beyond IT")
    msg = [i for i in infos(at) if i.startswith("None of the 89 other occupations")]
    offers = [b.label for b in at.button if (b.key or "").startswith("addwide::")]
    ok = not boxes(at) and bool(msg) and offers[:1] == ["Microsoft Office · 85 jobs"]      # recognisable name, 15 Dec
    return f"\"{msg[0] if msg else 'no message'}\"; offered: {', '.join(offers)}", ok and not problems(at)


@case("FT-29", "About", "About opens without skills", "Open About with no skills.",
      "Sections on what Carevolve is, how it works, the data sources (with Luxembourg vs Malaysia and the DOSM figures), "
      "model performance (test results), limitations, privacy, project information and references.")
def _():
    at = go(start(), "About")
    heads = [h.value for h in at.subheader]
    text = " ".join(m.value for m in at.markdown)
    ok = (heads == ["What is Carevolve?", "How it works", "Data sources", "Model performance", "Limitations", "Privacy",
                    "Project information", "References"] and any("4.5% to 6.0%" in i for i in infos(at))
          and "92%" in text and "74%" in text and "nothing is sent anywhere" in text)
    return f"sections: {', '.join(heads)}", ok and not problems(at)


@case("FT-30", "All screens", "Every screen for every example student",
      "Open each of the 5 screens with no skills and with each of the 6 example students (35 screens).",
      "Every screen opens with its title and without an error or warning box.")
def _():
    runs, bad = 0, []
    for key in [None] + list(ah.EXAMPLE_KEYS):
        for page in PAGES:
            at = go(example(key) if key else start(), page)
            runs += 1
            if title(at) != page or problems(at):
                bad.append(f"{key or 'no skills'}/{page}")
    return f"{runs - len(bad)} of {runs} screens opened without errors" + (f"; failed: {bad}" if bad else ""), not bad


@case("FT-31", "All screens", "The profile and the data note on every screen",
      "Example: data science student; open each screen.",
      "Each screen ends with a note on the data and that the app is a prototype, not professional career advice. The 7 "
      "skills are in the 'Your skills' box on My skills and in 'Your profile' on the result screens. Nothing is drawn in "
      "a sidebar.")
def _():
    ok_pages = []
    for page in PAGES:
        at = go(example("data"), page)
        notes = " ".join(c.value for c in at.caption)
        if page == "My skills":
            profile = len(at.multiselect(key="picker").value) == 7 and "statistics" in at.multiselect(key="picker").value
        elif page == "About":
            profile = True                    # About explains the app; it has no profile menu
        else:
            profile = "**Your skills (7)**" in [m.value for m in at.markdown] and "Statistics" in notes
        ok_pages.append(profile and "not professional career advice" in notes and not at.sidebar.children
                        and not problems(at))
    return f"{sum(ok_pages)} of {len(PAGES)} screens show the skills where expected and the note", all(ok_pages)


@case("FT-32", "Settings", "Runs on this computer only and keeps nothing",
      "Read .streamlit/config.toml; look for file-writing or network calls in the app's code; check where the tab "
      "icon comes from; run all 5 screens and compare the project's files before and after.",
      "The app listens on localhost only and sends no usage statistics; its code writes no files and calls no web "
      "service; the tab icon is a file stored with the app (a Material icon name would make the browser fetch it from "
      "Google's icon server); no file changes while it runs.")
def _():
    cfg = (ROOT / ".streamlit" / "config.toml").read_text()
    local = bool(re.search(r'^\s*address\s*=\s*"localhost"', cfg, re.M))
    nostats = bool(re.search(r"^\s*gatherUsageStats\s*=\s*false", cfg, re.M))
    code = [ROOT / "app" / "Home.py", ROOT / "app" / "common.py", ROOT / "app" / "charts.py", ROOT / "app" / "ui.py",
            ROOT / "src" / "app_helpers.py", ROOT / "app" / "resume_card.py", ROOT / "src" / "resume.py",
            # added 15 Dec 2026: the career report, skill names and learning suggestions
            ROOT / "app" / "report.py", ROOT / "src" / "report_pdf.py", ROOT / "src" / "career_report.py",
            ROOT / "src" / "skill_names.py", ROOT / "src" / "learning.py",
            *sorted((ROOT / "app" / "screens").glob("*.py"))]
    writes = re.compile(r"open\([^)]*['\"][wa]b?['\"]|\.to_(csv|parquet|excel|pickle)\(|\.write_(text|bytes)\(|"
                        r"(json|pickle|joblib)\.dump\(|^\s*(import|from)\s+(requests|urllib|http|socket)\b", re.M)
    found = [f"{p.name}" for p in code if writes.search(p.read_text())]
    # Added on 10 Dec 2026: a headless Chrome with the internet blocked showed one outside request, the tab icon
    # (page_icon=":material/explore:"), loaded from fonts.gstatic.com. The icon is now app/assets/favicon.png.
    icon = re.search(r"page_icon=([^\n]*)", (ROOT / "app" / "Home.py").read_text()).group(1)
    local_icon = ":material/" not in icon and "favicon.png" in icon and (ROOT / "app" / "assets" / "favicon.png").exists()

    def snapshot():
        return {p: (p.stat().st_mtime_ns, p.stat().st_size) for p in ROOT.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts}
    before = snapshot()
    for page in PAGES:
        go(example("data"), page)
    changed = [str(p.relative_to(ROOT)) for p, s in snapshot().items() if before.get(p) != s]
    ok = local and nostats and not found and local_icon and not changed
    return f"localhost only: {local}; usage statistics off: {nostats}; file-writing or web calls in the app's code: " \
           f"{found or 'none'}; tab icon stored with the app: {local_icon}; files changed while running: " \
           f"{changed or 'none'}", ok


@case("FT-33", "My skills", "The example students are the Phase 8 personas",
      "Compare the 6 example students with the personas of Phase 8 Step 6.",
      "Same skills, except names the app does not offer (Bahasa Melayu).")
def _():
    same = [ah.EXAMPLES[p["app_example"]] == [s for s in p["skills"] if s in OFFERED]
            for p in PERSONAS.values() if p["app_example"]]
    return f"{sum(same)} of {len(same)} example students match their persona", all(same) and len(same) == len(ah.EXAMPLES)


# ---------------------------------------------------------------- as unit tests
class PersonaTests(unittest.TestCase):
    """One test per persona: all its pre-set checks pass in the app."""


class ScreenTests(unittest.TestCase):
    """One test per row of the screens and edge-case table."""


def _persona_test(name):
    def test(self):
        row = run_persona(name)
        self.assertTrue(row["_ok"], {k: v for k, v in row.items() if not k.startswith("_")})
    return test


def _case_test(c):
    def test(self):
        actual, ok = c["run"]()
        self.assertTrue(ok, f"{c['ID']} {c['Test case']}: {actual}")
    return test


for _name in PERSONAS:
    setattr(PersonaTests, "test_" + re.sub(r"\W+", "_", _name.lower()).strip("_"), _persona_test(_name))
for _c in CASES:
    setattr(ScreenTests, "test_" + _c["ID"].replace("-", "_"), _case_test(_c))


# ---------------------------------------------------------------- the tables for the thesis
def write_tables():
    personas = pd.DataFrame([run_persona(n) for n in PERSONAS])
    rows = []
    for c in CASES:
        actual, ok = c["run"]()
        rows.append({**{k: v for k, v in c.items() if k != "run"}, "Actual result": re.sub(r"\*+", "", actual),
                     "Result": yes(ok)})
    cases = pd.DataFrame(rows)
    order = ["Persona", "Skills chosen", "Expected (set before the test)", "First career shown (role, fit)",
             "(a) expected role first", "(b) expected career in top 3", "(c) no skill the student has or implies in the gap lists",
             "(d) an in-demand skill in the top 5 gaps", "(e) a name the app does not know is explained", "6-skill rule",
             "Same careers, gaps and jobs as Phase 8", "Jobs beyond IT shown", "Errors on screen", "Phase 8 engine checks",
             "Checks passed"]
    personas[order].fillna(NA).to_csv(TABLES / "09_functional_personas.csv", index=False)
    cases.to_csv(TABLES / "09_functional_tests.csv", index=False)
    n_ok = int(personas["_ok"].sum()), int((cases.Result == "Pass").sum())
    print(f"Personas: {n_ok[0]} of {len(personas)} pass all their checks. Screens and edge cases: {n_ok[1]} of {len(cases)} pass.")
    print("Saved reports/tables/09_functional_personas.csv and reports/tables/09_functional_tests.csv")
    return n_ok == (len(personas), len(cases))


if __name__ == "__main__":
    sys.exit(0 if write_tables() else 1)
