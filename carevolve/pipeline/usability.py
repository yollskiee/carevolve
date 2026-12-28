"""Scoring of the Carevolve usability test (Phase 9 Step 6, RO3): not part of this study, kept for possible future work.

The ERC4 exemption application rules out students as participants and questionnaires, so no answers are collected and
nothing in the thesis comes from this script (see docs/usability/README.md). The prototype is evaluated instead with
predefined test cases and simulated student profiles (tests/test_simulated_profiles.py).

Reads the answers typed in from the paper forms, one row per student (the columns of
data/usability/responses_template.csv; codebook in docs/usability/researcher_guide.md), checks them, and writes the
result tables used in the Phase 9 summary (Step 7). Run from the project folder:

    .venv/bin/python -m carevolve.pipeline.usability                       # reads data/usability/responses.csv
    .venv/bin/python -m carevolve.pipeline.usability my_file.csv --missing-as-centre

What it reports:
- SUS score per student (Brooke, 1996): odd items count (answer - 1), even items (5 - answer); the sum x 2.5 gives 0 to
  100. A blank SUS answer stops the scoring with the student's code, unless --missing-as-centre is given: then the
  blank counts as 3, the centre point Brooke asks people to tick when they cannot answer (the number is reported).
- The mean SUS with its 95% confidence interval (t distribution, kept within 0 to 100, the limits of the scale), the
  median and range, the share of students at or
  above 68 (the average SUS score across many studies; Sauro, 2011), a one-sided t-test of "mean above 68", and
  Bangor et al.'s (2008) ranges: 70 or more acceptable, 50 to under 70 marginal, under 50 not acceptable.
- Task completion (done without help, with help, not done) with adjusted-Wald 95% intervals, the method recommended for
  small samples (Sauro & Lewis, 2005), and the median time when times were taken.
- The extra questions: 1-5 statements as mean, median and share agreeing (4 or 5); choices counted.
- The decision rules set before the test (DECISION_RULES below), applied to the answers.
- Every comment, listed for reading by hand.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
RESPONSES = ROOT / "data" / "usability" / "responses.csv"
TEMPLATE = ROOT / "data" / "usability" / "responses_template.csv"
TABLES = ROOT / "reports" / "tables"

SUS_ITEMS = [f"sus{i}" for i in range(1, 11)]
# Brooke's (1996) ten SUS statements, with "app" for "system" and "awkward" for "cumbersome" in item 8, a change
# suggested for people whose first language is not English (Finstad, 2006; Lewis & Sauro, 2009).
SUS_STATEMENTS = [
    "I think that I would like to use this app frequently.",
    "I found the app unnecessarily complex.",
    "I thought the app was easy to use.",
    "I think that I would need the support of a technical person to be able to use this app.",
    "I found the various functions in this app were well integrated.",
    "I thought there was too much inconsistency in this app.",
    "I would imagine that most people would learn to use this app very quickly.",
    "I found the app very awkward to use.",
    "I felt very confident using the app.",
    "I needed to learn a lot of things before I could get going with this app.",
]
SUS_AVERAGE = 68.0          # Sauro (2011)
TASKS = {"t1": "Add at least 6 skills and open the careers",
         "t2": "Top career: its trend and 2027 projection",
         "t3": "Skills to learn for the second career",
         "t4": "Skills for a career outside the top 3",
         "t5": "Jobs beyond IT that use the skills",
         "t6": "Where the data come from"}
OUTCOMES = {"S": "done without help", "H": "done with help", "F": "not done"}
# The extra questions, word for word as in docs/usability/participant_pack.md (a test keeps them the same).
RATINGS = {"e1": "The careers suggested to me fit my skills.",
           "e2": "The lists of skills to learn would help me plan what to learn next.",
           "e3": "The career names were clear to me.",
           "e4": 'The labels such as "In demand and growing" and "Still asked for, but losing ground" were clear to me.',
           "e5": "The Malaysian job group (MASCO) shown for careers and jobs was useful to me.",
           "e9": "It was clear to me that the job ads come from Luxembourg, not Malaysia."}
CHOICES = {"e6": ("Where should the Malaysian job group be shown?",
                  {"main": "On each career's main card", "details": 'Only under "More details"',
                   "not_needed": "It is not needed"}),
           "e7": ("To judge the demand for a career or a skill, which helps you most?",
                  {"monthly": "A chart by month", "yearly": "A figure for each year",
                   "trend": "A trend word: rising, steady or falling", "none": "No preference"}),
           "e8": ("Did the app suggest a skill to learn that you think you already have?", {"no": "No", "yes": "Yes"})}
TEXTS = {"e3_unclear": "Unclear career names", "e8_which": "Skills already known", "liked": "Liked most",
         "confusing": "Confusing or hard", "change": "Would add or change", "notes": "Researcher's notes"}
BACKGROUND = ["participant", "date", "programme", "year", "used_career_tool", "profile", "n_skills"]
COLUMNS = [*BACKGROUND, *TASKS, *[f"{t}_sec" for t in TASKS], *SUS_ITEMS,
           "e1", "e2", "e3", "e3_unclear", "e4", "e5", "e6", "e7", "e8", "e8_which", "e9",
           "liked", "confusing", "change", "notes"]

# Set before the test (docs/usability/researcher_guide.md); change them only before the first real session.
DECISION_RULES = {
    "e6": "Move the Malaysian job group under 'More details' if more than half choose 'Only under \"More details\"' or "
          "'It is not needed' (remove it if more than half choose 'It is not needed'); otherwise keep it on the card.",
    "e7": "Add a chart by month only if more than half choose it; otherwise keep the yearly chart and the trend word.",
    "e4": "Reword the market labels if fewer than half agree (4 or 5) that they were clear.",
    "e9": "Make the Luxembourg note on My careers more visible if fewer than 3 in 4 agree (4 or 5) that it was clear.",
    "e8": "If 3 or more students say yes, list the skills they name and review the 95% implied-skill rule in Phase 10.",
    "e3": "Reword any career name that 2 or more students call unclear (count by hand in the comments table).",
}


# ---------------------------------------------------------------- reading and checking
def _text(col):
    return col.fillna("").astype(str).str.strip()


def _numbers(col):
    """(numbers, blank) for a column typed as text: blank cells are NaN and flagged."""
    t = _text(col)
    return pd.to_numeric(t.where(t != ""), errors="coerce"), t == ""


def _cells(mask, table):
    """'P03 sus4, P07 sus9' for the True cells of a mask."""
    rows, cols = np.nonzero(mask.values)
    return ", ".join(f"{table.iloc[r]['participant']} {mask.columns[c]}" for r, c in zip(rows, cols))


def read(path):
    """The answers as typed: every cell as text, blanks as empty text."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def check(responses):
    """Stop with a clear message when the typed answers do not follow the codebook."""
    missing = [c for c in COLUMNS if c not in responses.columns]
    if missing:
        raise ValueError(f"columns missing (copy the header row of {TEMPLATE.name}): {missing}")
    ids = _text(responses.participant)
    if (ids == "").any():
        raise ValueError("every row needs a participant code (P01, P02, ...)")
    if ids.duplicated().any():
        raise ValueError(f"participant codes used twice: {sorted(set(ids[ids.duplicated()]))}")
    problems = []
    for t in TASKS:
        bad = ~_text(responses[t]).str.upper().isin([*OUTCOMES, ""])
        problems += [f"{p} {t}={x!r} (use S, H or F)" for p, x in zip(ids[bad], responses[t][bad])]
        secs, blank = _numbers(responses[f"{t}_sec"])
        bad = ~blank & ~(secs >= 0)
        problems += [f"{p} {t}_sec={x!r} (seconds)" for p, x in zip(ids[bad], responses[f"{t}_sec"][bad])]
    for q in [*SUS_ITEMS, *RATINGS]:
        num, blank = _numbers(responses[q])
        bad = ~blank & ~num.isin([1, 2, 3, 4, 5])
        problems += [f"{p} {q}={x!r} (1 to 5)" for p, x in zip(ids[bad], responses[q][bad])]
    for q, (_, options) in CHOICES.items():
        v = _text(responses[q]).str.lower()
        bad = ~v.isin([*options, ""])
        problems += [f"{p} {q}={x!r} (one of {', '.join(options)})" for p, x in zip(ids[bad], responses[q][bad])]
    if problems:
        raise ValueError("answers outside the codebook: " + "; ".join(problems))


# ---------------------------------------------------------------- scores and intervals
def sus_scores(responses, missing_as_centre=False):
    """SUS score (0 to 100) of each student; blank answers stop the scoring unless missing_as_centre (then 3)."""
    nums = pd.DataFrame({q: _numbers(responses[q])[0] for q in SUS_ITEMS})
    blank = nums.isna()
    if blank.any().any():
        if not missing_as_centre:
            raise ValueError(f"blank SUS answers: {_cells(blank, responses)} (check the paper form, or use --missing-as-centre)")
        nums = nums.fillna(3)
    if not nums.isin([1, 2, 3, 4, 5]).all().all():
        raise ValueError(f"SUS answers must be whole numbers from 1 to 5: {_cells(~nums.isin([1, 2, 3, 4, 5]), responses)}")
    odd = (nums[SUS_ITEMS[0::2]] - 1).sum(axis=1)
    even = (5 - nums[SUS_ITEMS[1::2]]).sum(axis=1)
    return (odd + even) * 2.5


def adjusted_wald(x, n, conf=0.95):
    """The observed rate x/n and its adjusted-Wald interval: add z²/2 successes and z²/2 failures, then use the usual
    (Wald) formula (Sauro & Lewis, 2005). For 7 of 10 this gives about 39% to 90%."""
    if n == 0:
        return np.nan, np.nan, np.nan
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    p = (x + z * z / 2) / (n + z * z)
    half = z * np.sqrt(p * (1 - p) / (n + z * z))
    return x / n, max(0.0, p - half), min(1.0, p + half)


def acceptability(score):
    """Bangor et al. (2008): 70 or more acceptable, 50 to under 70 marginal, under 50 not acceptable."""
    return "acceptable" if score >= 70 else "marginal" if score >= 50 else "not acceptable"


# ---------------------------------------------------------------- the result tables
def summarise(responses, missing_as_centre=False):
    """All result tables, as DataFrames: students, sus, tasks, ratings, choices, decisions, comments."""
    check(responses)
    r = responses.copy()
    r["participant"] = _text(r.participant)
    filled = int(sum(_numbers(r[q])[1].sum() for q in SUS_ITEMS)) if missing_as_centre else 0
    r["sus"] = sus_scores(r, missing_as_centre)
    students = r[["participant", "programme", "year", "profile", "n_skills", "sus"]].assign(
        acceptability=r.sus.map(acceptability))

    s, n = r.sus, len(r)
    mean = s.mean()
    sd = s.std(ddof=1) if n > 1 else np.nan
    half = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n) if n > 1 else np.nan
    p_above = stats.ttest_1samp(s, SUS_AVERAGE, alternative="greater").pvalue if n > 1 and sd > 0 else np.nan
    groups = students.acceptability.value_counts()
    sus = pd.DataFrame([
        ("students", n), ("SUS mean", round(mean, 1)), ("SUS standard deviation", round(sd, 1)),
        ("SUS mean, 95% interval low", round(max(0.0, mean - half), 1)),
        ("SUS mean, 95% interval high", round(min(100.0, mean + half), 1)),
        ("SUS median", round(s.median(), 1)), ("SUS lowest", s.min()), ("SUS highest", s.max()),
        (f"students at or above {SUS_AVERAGE:.0f} (%)", round(100 * (s >= SUS_AVERAGE).mean(), 1)),
        (f"one-sided t-test, mean above {SUS_AVERAGE:.0f}: p", round(p_above, 3)),
        ("range of the mean (Bangor et al., 2008)", acceptability(mean)),
        ("students acceptable / marginal / not acceptable",
         " / ".join(str(groups.get(k, 0)) for k in ("acceptable", "marginal", "not acceptable"))),
        ("SUS blanks counted as the centre point (3)", filled),
    ], columns=["measure", "value"])

    tasks = []
    for t, what in TASKS.items():
        v = _text(r[t]).str.upper()
        v = v[v != ""]
        k = {o: int((v == o).sum()) for o in OUTCOMES}
        alone = adjusted_wald(k["S"], len(v))
        helped = adjusted_wald(k["S"] + k["H"], len(v))
        secs = _numbers(r[f"{t}_sec"])[0].dropna()
        tasks.append({"task": t, "what": what, "students": len(v), "done without help": k["S"], "done with help": k["H"],
                      "not done": k["F"], "done without help %": 100 * alone[0], "95% interval low %": 100 * alone[1],
                      "95% interval high %": 100 * alone[2], "done with or without help %": 100 * helped[0],
                      "with or without help, 95% low %": 100 * helped[1], "with or without help, 95% high %": 100 * helped[2],
                      "median time (s)": secs.median() if len(secs) else np.nan, "timed": len(secs)})
    tasks = pd.DataFrame(tasks).round(1)

    ratings = []
    for q, statement in RATINGS.items():
        x = _numbers(r[q])[0].dropna()
        row = {"question": q, "statement": statement, "students": len(x),
               "mean": x.mean() if len(x) else np.nan, "median": x.median() if len(x) else np.nan,
               "agree % (4 or 5)": 100 * (x >= 4).mean() if len(x) else np.nan,
               "disagree % (1 or 2)": 100 * (x <= 2).mean() if len(x) else np.nan}
        row.update({f"answered {i}": int((x == i).sum()) for i in range(1, 6)})
        ratings.append(row)
    ratings = pd.DataFrame(ratings).round(1)

    choices = []
    for q, (question, options) in CHOICES.items():
        v = _text(r[q]).str.lower()
        v = v[v != ""]
        for key, words in options.items():
            choices.append({"question": q, "asked": question, "answer": words, "code": key,
                            "students": int((v == key).sum()), "%": round(100 * (v == key).mean(), 1) if len(v) else np.nan})
    choices = pd.DataFrame(choices)

    comments = [{"participant": p, "question": TEXTS[c], "comment": x}
                for c in TEXTS for p, x in zip(r.participant, _text(r[c])) if x]
    comments = pd.DataFrame(comments, columns=["participant", "question", "comment"])
    return {"students": students, "sus": sus, "tasks": tasks, "ratings": ratings, "choices": choices,
            "decisions": decisions(choices, ratings), "comments": comments}


def decisions(choices, ratings):
    """The decision rules set before the test, applied to the answers."""
    def count(q, code):
        row = choices[(choices.question == q) & (choices.code == code)]
        return int(row.students.iloc[0])

    def answered(q):
        return int(choices[choices.question == q].students.sum())

    def agree(q):
        row = ratings[ratings.question == q].iloc[0]
        return row["agree % (4 or 5)"], int(row.students)

    out = []
    n6, det, none = answered("e6"), count("e6", "details"), count("e6", "not_needed")
    result = f"{det} chose 'Only under \"More details\"' and {none} 'It is not needed', of {n6}"
    if n6 == 0:
        dec = "no answers"
    elif none > n6 / 2:
        dec = "remove the Malaysian job group"
    elif det + none > n6 / 2:
        dec = "move the Malaysian job group under 'More details'"
    else:
        dec = "keep the Malaysian job group on the main card"
    out.append(("e6", DECISION_RULES["e6"], result, dec))

    n7, monthly = answered("e7"), count("e7", "monthly")
    if n7 == 0:
        out.append(("e7", DECISION_RULES["e7"], "no answers", "no answers"))
    else:
        top = choices[choices.question == "e7"].sort_values("students", ascending=False, kind="stable").iloc[0]
        out.append(("e7", DECISION_RULES["e7"], f"{monthly} of {n7} chose a chart by month; most chosen: {top.answer}",
                    "add a chart by month" if monthly > n7 / 2 else "keep the yearly chart and trend word"))

    for q, limit, change, keep in (("e4", 50, "reword the market labels", "keep the market labels"),
                                   ("e9", 75, "make the Luxembourg note more visible", "keep the Luxembourg note as it is")):
        pct, k = agree(q)
        out.append((q, DECISION_RULES[q], f"{pct:.0f}% of {k} agree" if k else "no answers",
                    "no answers" if not k else change if pct < limit else keep))

    yes, n8 = count("e8", "yes"), answered("e8")
    out.append(("e8", DECISION_RULES["e8"], f"{yes} of {n8} said yes" if n8 else "no answers",
                "no answers" if not n8 else "review the implied-skill rule in Phase 10" if yes >= 3
                else "keep the 95% implied-skill rule"))
    out.append(("e3", DECISION_RULES["e3"], "see the comments table (Unclear career names)", "decide by hand"))
    return pd.DataFrame(out, columns=["question", "rule (set before the test)", "result", "decision"])


def write(results, out_dir=TABLES):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, table in results.items():
        table.to_csv(out_dir / f"09_usability_{name}.csv", index=False)
    return out_dir


def report(results):
    sus = dict(zip(results["sus"].measure, results["sus"].value))
    print(f"SUS: mean {sus['SUS mean']} (95% interval {sus['SUS mean, 95% interval low']} to "
          f"{sus['SUS mean, 95% interval high']}) from {sus['students']} students; "
          f"{sus[f'students at or above {SUS_AVERAGE:.0f} (%)']}% of them at or above {SUS_AVERAGE:.0f}; the mean is in "
          f"the '{sus['range of the mean (Bangor et al., 2008)']}' range (Bangor et al., 2008).")
    for _, t in results["tasks"].iterrows():
        print(f"  {t.task} {t.what}: {t['done without help']} of {t.students} without help "
              f"(95% interval {t['95% interval low %']:.0f}-{t['95% interval high %']:.0f}%), {t['done with help']} with help")
    for _, d in results["decisions"].iterrows():
        print(f"  {d.question}: {d.result} -> {d.decision}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score the Carevolve usability test.")
    ap.add_argument("responses", nargs="?", default=str(RESPONSES), help="the typed answers (CSV)")
    ap.add_argument("--missing-as-centre", action="store_true", help="count a blank SUS answer as 3 (Brooke's centre point)")
    ap.add_argument("--out", default=str(TABLES), help="folder for the result tables")
    args = ap.parse_args(argv)
    path = Path(args.responses)
    if not path.exists():
        print(f"No answers yet: copy {TEMPLATE.relative_to(ROOT)} to {RESPONSES.relative_to(ROOT)} and type one row per "
              "student (codebook: docs/usability/researcher_guide.md). Note: the usability test is not part of the "
              "current study (ERC4 exemption); it needs its own ethics approval first.")
        return 1
    results = summarise(read(path), args.missing_as_centre)
    out = write(results, args.out)
    report(results)
    print(f"Saved {len(results)} tables (09_usability_*.csv) in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
