"""Baseline of the research outputs the app shows, saved before the 15 Dec 2026 improvements (master prompt).

Run from the project folder:  .venv/bin/python tests/baseline_outputs.py
It writes tests/fixtures/baseline_outputs.json: for the brief's fictional resume (as pasted text) and the 6 example
students, the skills found in the resume (label, ID, ticked or not and why), the skills used, the top 3 careers
(career, role, group, role fit, SHAP reasons), their 2027 projections, the skills implied, both skill-gap lists for all
17 careers (label, ID, score, share of the career's ads, market category, with ties marked) and the jobs beyond IT.
tests/test_baseline.py compares the engine's answers with this file, so a change to the screens can never change
a result unnoticed. The file is written once, before the changes; do not rewrite it to make a test pass.
One agreed change (28 Dec 2026): skills with equal scores now keep the skill table's order, because their order
depended on the processor. Only the gap lists that this reordered were updated; every score is as before.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from carevolve import services as ah  # noqa: E402
from carevolve import engine as rec  # noqa: E402
from carevolve.domain import resume  # noqa: E402

OUT = ROOT / "tests" / "fixtures" / "baseline_outputs.json"

# The fictional resume of the master prompt (15 Dec 2026), pasted as text.
FICTIONAL_RESUME = """Final-year Information Systems student
Skills: Python, SQL, Microsoft Excel, Power BI, Tableau, MySQL, Git, JavaScript.
Project: Built a sales dashboard in Power BI using SQL and Excel.
I have no experience with AWS or Kubernetes."""


def tie_groups(scores):
    """Positions (1-based) that share exactly the same score with another position: [[3, 4], ...]."""
    groups, seen = [], {}
    for i, s in enumerate(scores, start=1):
        seen.setdefault(s, []).append(i)
    for s, idx in seen.items():
        if len(idx) > 1:
            groups.append(idx)
    return sorted(groups)


def gap_record(table, feats_by_label):
    rows = [{"label": r["skill"], "id": feats_by_label.get(r["skill"]), "score": float(r["score"]),
             "share": float(r["share of the career's ads %"]), "category": r["category"]}
            for r in table.to_dict("records")]
    return {"items": rows, "ties": tie_groups([r["score"] for r in rows])}


def profile_record(skills, assets):
    feats = assets["features"]
    by_label = dict(zip(feats.label, feats.skill))
    res = rec.recommend(list(skills), assets)
    cols, _ = rec.skill_columns(list(skills), feats)
    full = rec.expand_skills(cols, assets["implies"])
    careers = []
    for r in res["careers"].to_dict("records"):
        d = ah.career_demand(r["career"], assets)
        careers.append({"career": r["career"], "role": r["role"], "group": int(r["group"]),
                        "probability": float(r["probability %"]), "reasons": list(r["reasons"]),
                        "projection_2027": None if d is None else {k: d[k] for k in ("outlook", "low", "high", "direction",
                                                                                      "trend")}})
    all_gaps = {}
    for career, info in assets["spec_info"].sort_values(["role", "group"]).iterrows():
        all_gaps[career] = {kind: gap_record(rec.skill_gap(info.role, int(info.group), full, assets,
                                                          n=10 if i == 0 else 5, kinds=types), by_label)
                            for i, (kind, types) in enumerate(rec.GAP_KINDS.items())}
    top_gaps = {c: {kind: gap_record(t, by_label) for kind, t in g.items()} for c, g in res["gaps"].items()}
    other = res["other_jobs"]
    return {"skills": list(skills), "ids": [by_label[s] for s in skills if s in by_label], "added": res["added"],
            "careers": careers, "career_ties": tie_groups([c["probability"] for c in careers]),
            "top_gaps": top_gaps, "all_gaps": all_gaps,
            "other_jobs": [] if other is None or not len(other) else
            [{"occupation": o["occupation"], "rome": o["ROME code"], "match": float(o["match"])}
             for o in other.to_dict("records")]}


def resume_record(text, table):
    found = resume.SkillMatcher(table).find_skills(resume.text_lines(text))
    return {"suggestions": [{"label": s["label"], "status": s["status"], "reason": s["reason"]} for s in found["skills"]],
            "ticked": [s["label"] for s in found["skills"] if s["status"] == "clear"]}


def build():
    assets = rec.load_app_assets()
    table = ah.skill_table(assets["features"])
    fictional = resume_record(FICTIONAL_RESUME, table)
    out = {"made": "15 Dec 2026, before the master-prompt changes", "fictional_resume": FICTIONAL_RESUME,
           "fictional_resume_found": fictional,
           "profiles": {"Fictional resume (ticked skills)": profile_record(fictional["ticked"], assets)}}
    for name, skills in ah.EXAMPLES.items():
        out["profiles"][name] = profile_record(skills, assets)
    return out


if __name__ == "__main__":
    if OUT.exists() and "--force" not in sys.argv:
        sys.exit(f"{OUT.relative_to(ROOT)} exists: it is the baseline from before the changes (use --force only to "
                 "remake it on purpose).")
    data = build()
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    f = data["fictional_resume_found"]
    print(f"Fictional resume: {len(f['ticked'])} ticked: {f['ticked']}")
    print("  not ticked:", [(s["label"], s["reason"]) for s in f["suggestions"] if s["status"] != "clear"])
    for name, p in data["profiles"].items():
        print(f"{name}: " + "; ".join(f"{c['career']} ({c['role']}, {c['probability']}%)" for c in p["careers"])
              + f" | career ties {p['career_ties']} | gap lists with ties: "
              + str(sum(bool(v['ties']) for g in p['all_gaps'].values() for v in g.values())))
    print(f"Saved {OUT.relative_to(ROOT)}")
