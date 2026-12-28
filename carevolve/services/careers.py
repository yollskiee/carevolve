"""What My careers shows: career cards, demand, fit wording and skill support."""
from carevolve import engine as rec
from carevolve.services.text import pct_text

# ---------------------------------------------------------------- My careers (Phase 9 Step 2)
SMALL_ROLES = ("IT Manager", "Telecom Network Engineer", "IT Operations")   # Phase 8 Step 3: true role in the top 3 only 4-44% of the time

LATE_CAREERS = {"Data Scientist / Machine Learning Engineer": "about 2019"}   # Phase 7 Step 6: the AI sub-group took shape then

LOW_TOP = 50.0         # no role reaches 50%: the skills point in several directions

WEAK_FIT = 5.0         # a 2nd or 3rd career under 5% is shown for comparison only (display rule, not tuned)

LAST_FULL_YEAR = 2025  # demand years shown: 2015-2025 (2026 is part of a year)

TREND_WORDS = {"rising": "Rising", "falling": "Falling", "no clear trend": "No clear trend"}

DIRECTION_WORDS = {"no clear change": "no clear change from 2025", "likely higher": "likely higher than in 2025",
                   "likely lower": "likely lower than in 2025"}


def esco_match_words(match):
    """Phase 7 Step 6 match strength in plain words; weak matches are 'related', not the same job."""
    key = str(match).split(" ")[0]
    return {"clear": "clear match", "loose": "loose match", "weak": "weak match, only a related occupation"}.get(key, str(match))


def masco_for_career(role, group, assets):
    """The Malaysian job group (MASCO 2020 unit group) to show for a career (rule decided with the user, 10 Dec 2026).

    In a role split into specialisations, a specialisation whose closest ESCO occupation is a clear match takes that
    occupation's group; otherwise the role's own group (Phase 4, checked against the official mapping in Phase 8 Step 5)
    is used. Roles kept whole always use the role's group.
    """
    specs, titles = assets["specs"], assets["masco_titles"]
    role_code, role_title = rec.ROLE_MASCO[rec.ROLE_CODE[role]]
    esco = specs.get("esco", {}).get((role, group)) if group is not None and group >= 0 else None
    split = specs["models"].get(role) is not None
    use_esco = bool(split and esco and str(esco.get("match", "")).startswith("clear") and esco.get("isco"))
    code = esco["isco"] if use_esco else role_code
    return {"code": code, "title": titles.get(code, role_title if code == role_code else code),
            "source": "closest official occupation" if use_esco else "role",
            "esco_occupation": esco.get("occupation") if esco else None, "esco_match": esco.get("match") if esco else None,
            "role_code": role_code, "role_title": titles.get(role_code, role_title)}


def career_asks(role, group, cols, assets, n=3):
    """The student's technical and business skills that this career's recent ads ask for most: [(label, % of its ads)]."""
    sh = assets["shares"]
    t = sh[(sh.role == role) & (sh.specialisation == (group if group is not None and group >= 0 else -1))].set_index("col")["share_%"]
    feats = assets["features"].set_index("col")
    mine = [c for c in cols if feats.skill_type[c] in ("technical", "business & domain")] or list(cols)
    v = t.reindex(mine).dropna()
    v = v[v >= 1].sort_values(ascending=False).head(n)
    return [(feats.label[c], float(s)) for c, s in v.items()]


def career_demand(career, assets):
    """Yearly share of IT ads (2015-2025), trend and 2027 outlook of a specialisation; None for a whole role without one."""
    so = assets["spec_outlook"]
    if career not in so.index:
        return None
    y = assets["spec_yearly"]
    s = y[(y.specialisation == career) & (y.year <= LAST_FULL_YEAR)][["year", "share_%"]].sort_values("year")
    o = so.loc[career]
    first, last = s.iloc[0], s.iloc[-1]
    return {"yearly": s.reset_index(drop=True), "trend": o.trend_2015_2025, "start_year": int(first.year), "start": float(first["share_%"]),
            "end_year": int(last.year), "end": float(last["share_%"]), "outlook": float(o["outlook_2027_%"]),
            "low": float(o["range_low_%"]), "high": float(o["range_high_%"]), "direction": o.direction_vs_2025}


def demand_text(d):
    """The demand of a career in words (the chart's values, also for screen readers)."""
    trend = (f"{TREND_WORDS.get(d['trend'], d['trend'])}: {d['start']:.1f}% of IT ads in {d['start_year']}, "
             f"{d['end']:.1f}% in {d['end_year']}.")
    outlook = (f"2027 projection: about {d['outlook']:.1f}% (likely between {d['low']:.1f}% and {d['high']:.1f}%), "
               f"{DIRECTION_WORDS.get(d['direction'], d['direction'])}.")
    return trend, outlook


def career_notes(card):
    notes = []
    if card["role"] in SMALL_ROLES:
        notes.append("Few job ads are for this role, so this suggestion is less reliable.")
    if card["career"] in LATE_CAREERS:
        notes.append(f"This career took shape in the job ads from {LATE_CAREERS[card['career']]}, so its early years are thin.")
    if card["group"] is not None and card["group"] < 0:
        notes.append("Add more technical skills to see a specific career in this role.")
    return notes


def career_cards(result, skills, assets):
    """Everything the My careers screen shows for each of the top 3 careers, as plain data."""
    cols, _ = rec.skill_columns(skills, assets["features"])
    full = rec.expand_skills(cols, assets["implies"])
    info = assets["spec_info"]
    cards = []
    for rank, r in enumerate(result["careers"].to_dict("records"), start=1):
        card = {"rank": rank, "career": r["career"], "role": r["role"], "group": int(r["group"]), "probability": float(r["probability %"]),
                "reasons": list(r["reasons"]), "asks": career_asks(r["role"], int(r["group"]), full, assets),
                "apart": info["what sets it apart"].get(r["career"]) if r["career"] in info.index else None,
                "masco": masco_for_career(r["role"], int(r["group"]), assets), "demand": career_demand(r["career"], assets)}
        card["notes"] = career_notes(card)
        if rank > 1 and card["probability"] < WEAK_FIT:
            card["notes"].insert(0, f"A weak fit for now, shown to compare: your skills point mainly to {cards[0]['career']}.")
        cards.append(card)
    return cards


def careers_notes(cards):
    """Notes about the three careers together: only when no role reaches half of the job ads.

    The "Close call" note (a second career at least half as likely as the first, CLOSE_RATIO = 0.5) was removed on
    15 Dec 2026: it was a display rule that no test supports, and it called 59% against 31% close. The cards show
    each career's fit side by side instead; the ranking is unchanged.
    """
    p = [c["probability"] for c in cards]
    if p and p[0] < LOW_TOP:
        return ["No role stands out yet. Add more technical skills to sharpen the suggestions."]
    return []


# The score and the demand are shown at the level they belong to (15 Dec 2026). The role model (Phase 7) gives the
# probability of each of the 7 broad IT roles for the student's skills; the career is the group of that role's ads
# (specialisation, Phase 7 Step 5) closest to the skills, so the fit is the role's. The 2027 projection is the
# career's share of all IT job ads in Luxembourg (market demand), not the student's chance.
def fit_text(role, p):
    """'Software Developer role · 90% fit'."""
    return f"{role} role · {pct_text(p)} fit"


def fit_meaning(role, p):
    """What the fit means, in the words of its definition (a calibrated probability over the 7 IT roles), said to be a
    model estimate (17 Dec 2026)."""
    n = round(p)
    count = "fewer than 1 was" if p < 1 else f"about {n} {'was' if n == 1 else 'were'}"
    return (f"A model estimate: out of 100 job ads with skills like yours, {count} for the {role} role. It shows how "
            "strongly your skills point to this broad role rather than the other 6 IT roles. It does not predict your "
            "chance of being hired.")


def projection_text(d):
    """'2027 projection · 1.5% of Luxembourg IT ads' (the career's demand, apart from the student's fit)."""
    return f"2027 projection · {d['outlook']:.1f}% of Luxembourg IT ads"


def yearly_text(d):
    """The chart's yearly values as one line of text (its table view)."""
    return ", ".join(f"{int(r.year)} {r['share_%']:.1f}%" for _, r in d["yearly"].iterrows())

OBSERVED_COLOUR, PROJECTED_COLOUR = "#09875a", "#6554A4"   # chart pair, checked for colour-blind separation


def chart_series(d):
    """The points of a demand chart as plain data: observed yearly shares and, when there is one, the 2027 projection."""
    obs = [[int(r.year), round(float(r["share_%"]), 3)] for _, r in d["yearly"].iterrows()]
    proj = None
    if d.get("outlook") is not None:
        proj = {"year": 2027, "value": round(d["outlook"], 3), "low": round(d["low"], 3), "high": round(d["high"], 3)}
    return {"observed": obs, "projection": proj}


def career_ads(role, group, assets):
    """Number of the career's recent ads (2024 to July 2026) behind its skill percentages."""
    sh = assets["shares"]
    t = sh[(sh.role == role) & (sh.specialisation == (group if group is not None and group >= 0 else -1))]
    return int(t.ads.iloc[0]) if len(t) else 0


def support_matrix(cards, skills, assets, n=10):
    """Which of the student's own skills support each suggested career.

    For each of the student's skills (up to n, or all with n=None; the most asked-for first): the share of each career's recent ads that ask
    for it, and whether it is one of the skills that raised that career's score most (SHAP, 'Why this role').
    Returns [{"label", "shares": [% per card], "reason": [bool per card]}].
    """
    sh = assets["shares"]
    feats = assets["features"].set_index("label")
    rows = []
    for s in skills:
        if s not in feats.index:
            continue
        col = feats.col[s]
        shares, reason = [], []
        for c in cards:
            g = c["group"] if c["group"] is not None and c["group"] >= 0 else -1
            t = sh[(sh.role == c["role"]) & (sh.specialisation == g) & (sh.col == col)]
            shares.append(round(float(t["share_%"].iloc[0]), 1) if len(t) else 0.0)
            reason.append(s in c["reasons"])
        rows.append({"label": s, "shares": shares, "reason": reason})
    rows.sort(key=lambda r: (-max(r["shares"] or [0]), r["label"].lower()))
    return rows if n is None else rows[:n]
