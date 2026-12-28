"""'What if I learn this skill?': role fit now and with one more skill."""
from carevolve import engine as rec
from carevolve.domain import skill_names as sn
from carevolve.services.catalogue import owned_labels, picker_options
from carevolve.services.text import join_words

# ---------------------------------------------------------------- "What if I learn this skill?" (My careers)
# 17 Dec 2026 (final improvement 5, RO3). A model comparison on copies of the student's skills: the engine the app
# uses (rec.recommend, with the role model of Phase 7 and the implied skills of Phase 8) is run for all 7 broad IT
# roles on the skills as they are and on the same skills plus one, and each role is compared with itself. Nothing is
# retrained, stored or cached; the student's profile and results are not touched.
WHAT_IF_TOP = 3


def what_if_options(skills, table, assets):
    """The skills a student can try: every skill they could choose (the same list and order as the search box), less
    the ones they have or that their skills imply."""
    owned = set(owned_labels(skills, assets))
    return [lab for lab in picker_options(table) if lab not in owned]


def role_fits(skills, assets):
    """The fit (probability %, as the live app shows it) and rank of each of the 7 broad roles: the app's own engine
    call, rec.recommend, with k = all roles and the skills in the order the app sends them (sorted)."""
    careers = rec.recommend(sorted(skills), assets, k=len(assets["roles"]))["careers"]
    return {r: {"fit": float(p), "rank": i} for i, (r, p) in enumerate(zip(careers.role, careers["probability %"]), 1)}


def what_if(skills, label, assets, top=WHAT_IF_TOP):
    """Role fit now and with one more skill, for the roles in either top 3 (the union), compared by role.

    Returns {"skill", "rows": [{"role", "now", "after", "change", "rank_now", "rank_after", "status"}], "entered",
    "left"}. Fits keep the app's precision (one decimal); the change is after - now in percentage points (decreases
    and no change kept as they are). A role missing from either run (none should be) gets None, never 0."""
    before = list(dict.fromkeys(skills))
    after = before + ([label] if label not in before else [])
    now, then = role_fits(before, assets), role_fits(after, assets)
    top_now = [r for r, v in now.items() if v["rank"] <= top]
    top_then = [r for r, v in then.items() if v["rank"] <= top]
    rows = []
    for role in dict.fromkeys(top_now + top_then):
        a, b = now.get(role), then.get(role)
        status = ("enters" if role not in top_now else "leaves" if role not in top_then else "stays")
        rows.append({"role": role, "now": a["fit"] if a else None, "after": b["fit"] if b else None,
                     "change": round(b["fit"] - a["fit"], 1) if a and b else None,
                     "rank_now": a["rank"] if a else None, "rank_after": b["rank"] if b else None, "status": status})
    rows.sort(key=lambda r: (r["rank_now"] is None, r["rank_now"] or 0))
    return {"skill": label, "rows": rows, "entered": [r["role"] for r in rows if r["status"] == "enters"],
            "left": [r["role"] for r in rows if r["status"] == "leaves"]}


def fit_cell(p):
    """A fit in the comparison: one decimal, as the engine gives it ('80.1%'); under 0.05 is 'under 0.1%'."""
    if p is None:
        return "–"
    return "under 0.1%" if p < 0.05 else f"{p:.1f}%"


def change_cell(c):
    """A change in percentage points: '+2.4', '−1.2' (a true minus sign), '0.0' when there is none."""
    if c is None:
        return "–"
    return "0.0" if c == 0 else f"{c:+.1f}".replace("-", "−")


def what_if_summary(res):
    """One sentence on what changes in the top 3 (or that it stays the same)."""
    skill = sn.name(res["skill"])
    if not res["entered"] and not res["left"]:
        return f"With {skill}, your top 3 roles would stay the same."
    parts = []
    if res["entered"]:
        parts.append(f"{join_words(res['entered'])} would enter your top 3")
    if res["left"]:
        parts.append(f"{join_words(res['left'])} would leave it")
    return f"With {skill}, " + " and ".join(parts) + "."
