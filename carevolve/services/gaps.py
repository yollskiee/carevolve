"""What My skill gaps shows: ranked learning priorities and their evidence."""
import pandas as pd

from carevolve import engine as rec
from carevolve.services.careers import LAST_FULL_YEAR, career_ads, fit_text

# ---------------------------------------------------------------- My skill gaps (Phase 9 Step 3)
# Phase 6 Step 8 market categories in plain words; "Declining" worded as the Phase 8 hand-off asks.
# Colour only repeats what the icon and the words say (green growing, blue steady, orange losing ground, grey rare).
CATEGORY_WORDS = {
    "Priority": (":material/trending_up:", "In demand and growing", "green"),
    "Core": (":material/check_circle:", "In demand and steady", "blue"),
    "Emerging": (":material/north_east:", "Growing, but still in few ads", "green"),
    "Declining": (":material/trending_down:", "Still asked for, but losing ground", "orange"),
    "Niche": (":material/radio_button_unchecked:", "In few IT ads overall", "gray"),
}

GAP_LISTS = {"technical & business": "Technical & business skills", "soft skills & languages": "Soft skills & languages"}

SMALL_ROLE_ADS = "under 200"   # Phase 6 Step 8: IT Manager, Telecom and IT Operations had under 200 ads in 2024 - Jun 2026


def category_badge(category):
    """(words, icon, colour) of a market category for st.badge."""
    icon, words, color = CATEGORY_WORDS.get(category, (None, str(category), "gray"))
    return words, icon, color


def skill_demand(skill_id, assets):
    """Yearly share of all IT ads (2015-2025) of one skill, its long-run trend and, when Phase 6 forecast it, its 2027 outlook."""
    y = assets["skill_yearly"]
    s = y[(y.skill == skill_id) & (y.year <= LAST_FULL_YEAR)][["year", "share_%"]].sort_values("year").reset_index(drop=True)
    mk = assets["market"].loc[skill_id]
    has = pd.notna(mk["outlook_2027_%"])
    first, last = s.iloc[0], s.iloc[-1]
    return {"yearly": s, "trend": mk.long_run_trend, "start_year": int(first.year), "start": float(first["share_%"]),
            "end_year": int(last.year), "end": float(last["share_%"]),
            "outlook": float(mk["outlook_2027_%"]) if has else None, "low": float(mk["range_low_%"]) if has else None,
            "high": float(mk["range_high_%"]) if has else None, "direction": mk.outlook_2027 if has else None}


def skill_demand_text(d):
    """The small chart of a gap skill in words (short, to sit under the chart): share of all IT ads, then 2027."""
    text = f"All IT ads: {d['start']:.1f}% ({d['start_year']}) → {d['end']:.1f}% ({d['end_year']})"
    if d["outlook"] is None:
        return text + "; no 2027 projection (too rare in 2015-2022 to forecast)."
    change = "" if d["direction"] == "no clear change" else f", {d['direction']}"
    return text + f" → about {d['outlook']:.1f}% in 2027 (likely {d['low']:.1f}-{d['high']:.1f}%){change}."


def gap_items(table, skills, assets):
    """The rows of one gap list (the engine's table) with what the screen shows for each skill."""
    feats = assets["features"].set_index("col")
    cols, _ = rec.skill_columns(skills, assets["features"])
    have = set(feats.skill[rec.expand_skills(cols, assets["implies"])])
    rel = assets["related"]
    items = []
    for rank, r in enumerate(table.to_dict("records"), start=1):
        sid = feats.skill[r["col"]]
        near = rel[(rel.skill == sid) & rel.related.isin(have)].sort_values("rank").head(2)
        goes = near.related_label.tolist()
        items.append({"rank": rank, "label": r["skill"], "type": r["type"], "career_share": float(r["share of the career's ads %"]),
                      "category": r["category"], "goes_with": goes, "demand": skill_demand(sid, assets),
                      # evidence shown when a learning priority is opened (Phase 10 redesign): the engine's own score and counts
                      "score": float(r["score"]) if "score" in r else None,
                      "goes_with_ads": [int(n) for n in near.co_ads.tolist()]})
    return items

FIRST_PRIORITIES = 3   # skills to learn shown first on My skill gaps (15 Dec 2026); the rest behind "Show N more"


def tie_ranks(items):
    """Positions as the student reads them: skills with exactly the same priority score share a number (1, 2, 2, 4).
    The order of the list is the engine's, unchanged; a skill with no score keeps its own position."""
    out, prev, rank = [], None, 0
    for i, it in enumerate(items, start=1):
        s = it.get("score")
        if s is None or s != prev:
            rank = i
        out.append(rank)
        prev = s
    return out


def first_shown(items, n=FIRST_PRIORITIES):
    """How many of a gap list to show first: n, plus any skill tied with the n-th, so a tie is never split."""
    ranks = tie_ranks(items)
    k = min(n, len(items))
    while 0 < k < len(items) and ranks[k] == ranks[k - 1]:
        k += 1
    return k


def career_options(cards, assets):
    """Careers the gap screen can show: the student's top 3 first, then every other IT career (17 in all).

    Returns {career: {"career", "role", "group", "rank" (None outside the top 3), "probability"}} in display order.
    """
    out = {c["career"]: {"career": c["career"], "role": c["role"], "group": c["group"], "rank": c["rank"],
                         "probability": c["probability"]} for c in cards}
    info = assets["spec_info"].sort_values(["role", "group"])
    for career, r in info.iterrows():
        if career not in out:
            out[career] = {"career": career, "role": r.role, "group": int(r.group), "rank": None, "probability": None}
    return out


def option_label(opt):
    """A career in the 'Target career' box: the career, then its role and the role's fit (top 3 only)."""
    if opt["rank"] is not None:
        return f"#{opt['rank']} {opt['career']} · {fit_text(opt['role'], opt['probability'])}"
    return opt["career"] if opt["career"] == opt["role"] else f"{opt['career']} · {opt['role']} role"


def gap_evidence(item, opt, assets):
    """What a learning priority rests on, in numbers: its share of the career's ads (with the ad count), its market
    category and why, the gap ranker's score, and the student's skills it appears with."""
    ads = career_ads(opt["role"], opt["group"], assets)
    sid = assets["features"].set_index("label").skill.get(item["label"])
    mk = assets["market"].loc[sid] if sid in assets["market"].index else None
    weight = assets["ranker"]["category_weight"].get(item["category"], 1.0)
    return {"ads": ads, "asking": int(round(item["career_share"] / 100 * ads)), "share": item["career_share"],
            "recent_all": float(mk["recent_share_%"]) if mk is not None else None,
            "trend": mk["long_run_trend"] if mk is not None else None, "weight": float(weight),
            "score": item.get("score"), "goes_with": list(zip(item["goes_with"], item.get("goes_with_ads", [])))}
