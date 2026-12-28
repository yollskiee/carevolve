"""The recommendation engine: top careers, specialisation and ranked skill gaps (Phase 8)."""
import numpy as np
import pandas as pd
import scipy.sparse as sp

from carevolve.config import ROLE_MASCO
from carevolve.domain import roles as rl
from carevolve.domain.other_jobs import other_jobs
from carevolve.domain.scoring import GAP_KINDS, HIDDEN_LABELS, ROLE_CODE, expand_skills, gap_scores


# ---------------------------------------------------------------- recommendation
def skill_columns(skills, features):
    """Column numbers for skills given by label or id; unknown names are returned separately."""
    by_label = dict(zip(features.label, features.col))
    by_id = dict(zip(features.skill, features.col))
    cols, unknown = [], []
    for s in skills:
        c = by_label.get(s, by_id.get(s))
        (cols if c is not None else unknown).append(c if c is not None else s)
    return sorted(set(cols)), unknown


def specialisation_of(role, cols, assets):
    """(group number, name, similarity) of the closest specialisation in a role for one person (-1 if no technical skill)."""
    specs = assets["specs"]
    names = specs["names"][role]
    spec = specs["models"].get(role)
    if spec is None:
        return 0, names[0], np.nan
    x = sp.csr_matrix((np.ones(len(cols)), (np.zeros(len(cols), int), cols)), shape=(1, len(assets["features"])))
    xs = x[:, specs["columns"]]
    g = int(rl.assign_specialisation(spec, xs)[0])
    if g < 0:
        return -1, None, np.nan
    return g, names[g], float(rl.spec_similarity(spec, xs)[0, g])


def skill_gap(role, group, cols, assets, n=10, ranker=None, kinds=None):
    """Ranked missing skills for a career (role + specialisation group; -1 = the whole role).

    cols  : the student's skills after expand_skills (so implied parents are not suggested).
    kinds : skill types to keep (default: all); the app shows technical & business and soft & language separately.
    """
    ranker = ranker or assets["ranker"]
    if ranker.get("level") == "role":                  # rank by the whole role's ads, not the specialisation's
        group = -1
    sh = assets["shares"]
    t = sh[(sh.role == role) & (sh.specialisation == group)].set_index("col")["share_%"]
    feats = assets["features"].set_index("col")
    mk = assets["market"].reindex(feats.skill.values)
    mk.index = feats.index
    push = assets["push"][assets["push"].role == role].set_index("col").push_when_present.reindex(feats.index).fillna(0)
    ok = ~feats.index.isin(cols) & (t.reindex(feats.index).fillna(0) > 0) & ~feats.label.isin(HIDDEN_LABELS)
    if kinds is not None:
        ok &= feats.skill_type.isin(kinds)
    cand = feats.index[ok]
    df = pd.DataFrame({"skill": feats.label[cand].values, "type": feats.skill_type[cand].values,
                       "share of the career's ads %": t.reindex(cand).values, "category": mk.category[cand].fillna("Niche").values,
                       "push": push[cand].values, "2027 outlook": mk.outlook_2027[cand].values,
                       "long-run trend": mk.long_run_trend[cand].values}, index=cand)
    df["score"] = gap_scores(df["share of the career's ads %"], df.category, df.push, ranker)
    df = df.sort_values("score", ascending=False, kind="stable").head(n)   # ties: skill-table order
    rel = assets["related"]
    have = set(feats.skill[cols])
    df["goes with your"] = [", ".join(rel[(rel.skill == feats.skill[c]) & rel.related.isin(have)].sort_values("rank")
                                      .related_label.head(2)) or "-" for c in df.index]
    return df.rename_axis("col").reset_index()


def recommend(skills, assets, k=3, n_gaps=10, n_soft=5, ranker=None):
    """Full recommendation for one student.

    Returns {'careers': table, 'gaps': {career: {'technical & business': table, 'soft skills & languages': table}},
             'other_jobs': non-IT occupations that ask for the student's skills (or None before Step 5 has run),
             'unknown': names not found, 'added': skills added because the student's skills imply them}.
    """
    cols, unknown = skill_columns(skills, assets["features"])
    full = expand_skills(cols, assets["implies"])
    labels = assets["features"].label.tolist()
    top = rl.suggest(assets["model"], full, assets["roles"], labels, k=k)
    careers, gaps = [], {}
    so = assets["spec_outlook"]
    for _, r in top.iterrows():
        g, name, sim = specialisation_of(r.role, full, assets)
        career = name or r.role
        esco = assets["specs"].get("esco", {}).get((r.role, g), {}) if g >= 0 else {}
        o = so.loc[career] if career in so.index else None
        m = ROLE_MASCO.get(ROLE_CODE.get(r.role))
        careers.append({"career": career, "role": r.role, "group": g, "reasons": r["reasons"],
                        "MASCO group (role)": f"{m[0]} {m[1]}" if m else "-",
                        "probability %": r["probability %"],
                        "your skills behind it": r["skills supporting it"], "similarity to the career": sim,
                        "closest ESCO occupation": (f"{esco['occupation']} (MASCO {esco['isco']})" if esco.get("isco")
                                                    else esco.get("occupation", "-")), "ESCO match": esco.get("match", "-"),
                        "trend 2015-2025": o.trend_2015_2025 if o is not None else "-",
                        "2027 outlook": (f"{o['outlook_2027_%']:.1f}% of IT ads ({o['range_low_%']:.1f}-{o['range_high_%']:.1f}), "
                                         f"{o.direction_vs_2025}") if o is not None else "-"})
        gaps[career] = {kind: skill_gap(r.role, g, full, assets, n=n_gaps if i == 0 else n_soft, ranker=ranker, kinds=types)
                        for i, (kind, types) in enumerate(GAP_KINDS.items())}
    other = other_jobs(full, assets["other_jobs"], assets["features"]) if assets.get("other_jobs") else None
    return {"careers": pd.DataFrame(careers), "gaps": gaps, "other_jobs": other, "unknown": unknown,
            "added": [labels[c] for c in full if c not in cols]}
