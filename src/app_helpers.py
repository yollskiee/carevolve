"""Plain-Python helpers for the Streamlit prototype (Phase 9), kept apart from the screens so they can be tested.

Nothing here imports Streamlit. The screens in app/ call these functions and only draw the results.
"""
import numpy as np
import pandas as pd

from . import recommend as rec
from . import skill_names as sn

# The app asks for at least 6 skills (Phase 7 Step 3 and Phase 8 Step 6: with 6 or more skills the true role is in
# the top 3 about 9 times in 10; with 2-3 skills the first suggestion is right about half the time).
MIN_SKILLS = 6
# "Why 6 skills?" on My skills (17 Dec 2026, final improvement 2). It is about the broad IT role (one of 7), as
# measured in reports/tables/08_sensitivity_careers_by_skills.csv: true role in the top 3 for 90.1% of simulated
# students with 6-8 skills and 93.2% with 9 or more (tests/test_final_improvements.py checks the wording against the
# table). The specific career (one of 17) is a separate result (08_specialisation_consistency.csv, see career_tests).
SIX_SKILLS_TEXT = ("In tests with simulated profiles containing at least six skills, the correct broad IT role appeared "
                   "in the top three suggestions about 9 times in 10.")
SIX_SKILLS_CAREER = "Finding the specific career within that role is harder: About shows both results."

KIND_NAMES = {"technical": "Technical", "business & domain": "Business & domain", "soft": "Soft skills", "language": "Languages"}
KIND_ORDER = list(KIND_NAMES.values())

# Browse areas. Technical and business skills keep their Phase 5 family; the many small ESCO groups of soft skills are
# merged into four areas a student can scan; the one "Other technical" skill joins the other knowledge.
SOFT_AREAS = {
    "communication, collaboration and creativity": "Communication & teamwork",
    "social and communication skills and competences": "Communication & teamwork",
    "generic programmes and qualifications": "Communication & teamwork",
    "management skills": "Management & leadership",
    "business, administration and law": "Management & leadership",
    "thinking skills and competences": "Thinking & self-management",
    "information skills": "Thinking & self-management",
    "life skills and competences": "Thinking & self-management",
    "self-management skills and competences": "Thinking & self-management",
    "attitudes": "Attitudes & values",
    "attitudes and values": "Attitudes & values",
    "professional conduct": "Attitudes & values",
    "transversal": "Attitudes & values",
}
OTHER_AREAS = {"Other domain knowledge": "Other skills & knowledge", "Other technical": "Other skills & knowledge"}
AREA_ORDER = [
    # technical
    "Programming & software engineering", "Data & AI", "Web & front-end", "Mobile development", "Databases", "Cloud & DevOps",
    "Infrastructure & systems", "Networking & telecom", "Cybersecurity", "Testing & quality", "Hardware & embedded",
    "Office software", "ERP & business software", "Project & process methods",
    # business & domain
    "Business analysis & management", "Finance & banking", "Sales, marketing & customers", "Law & compliance", "Other skills & knowledge",
    # soft skills and languages
    "Communication & teamwork", "Management & leadership", "Thinking & self-management", "Attitudes & values", "English",
]

# Example students for a quick start: the Phase 8 Step 6 personas that give at least 6 skills
# ("Bahasa Melayu" left out: the Luxembourg ads have no Malay, which the screen explains instead).
EXAMPLES = {
    "Second-year computer science student": ["Java (computer programming)", "SQL", "English", "object-oriented modelling", "web programming",
                                             "MySQL", "work in teams"],
    "Data science student": ["Python (computer programming)", "statistics", "machine learning", "data analytics", "SQL", "data mining", "English"],
    "Network (netcentric) student": ["Cisco", "operating systems", "troubleshoot", "maintain internet protocol configuration",
                                     "ICT networking hardware", "concepts of telecommunications", "English"],
    "Information systems student": ["business analysis", "analyse business requirements", "business processes", "SQL", "project management",
                                    "use microsoft office", "communication"],
    "Web and mobile student": ["JavaScript", "JavaScript Framework", "CSS", "PHP", "web programming", "MySQL",
                               "Android (mobile operating systems)", "design prototypes"],
    "Cyber security student": ["cyber security", "security threats", "penetration testing tool", "ensure information security",
                               "operating systems", "risk management", "English"],
}
EXAMPLE_KEYS = {"cs": "Second-year computer science student", "data": "Data science student", "network": "Network (netcentric) student",
                "is": "Information systems student", "web": "Web and mobile student", "security": "Cyber security student"}


def month_text(year_month):
    """'2026-07' -> 'July 2026'."""
    y, m = year_month.split("-")[:2]
    return f"{['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][int(m) - 1]} {y}"


def display_name(label):
    """ESCO labels are lower case ('use microsoft office'); show them with a capital first letter, but keep names like iOS."""
    if len(label) > 1 and label[0].islower() and not label[1].isupper():
        return label[0].upper() + label[1:]
    return label


# Everyday names for skills that students would not find under their ESCO name (Phase 9 Step 6, case T1-3: on the
# first run the search box found nothing for HTML, Linux or Excel). They are shown in brackets only where students
# choose skills (the search box and the browse buttons on My skills); the skill itself, and every result, stay the same.
EVERYDAY_NAMES = {
    "use markup languages": "HTML",                  # ESCO description: "... process types of documents such as HTML"
    "operating systems": "Linux, Windows, macOS",    # ESCO description names Linux, Windows and MacOS
    "use spreadsheets software": "Excel",            # by meaning: Excel is a spreadsheet program (ESCO does not name it here)
    "build networks": "professional contacts",       # ESCO description: "... maintain alliances, contacts or partnerships";
}                                                    # not computer networks, which a student typing 'network' may expect


def search_name(label):
    """The name shown where students choose skills (the search box, the resume review's "Add a skill we missed"): the
    recognisable name plus examples that help find it, e.g. 'Spreadsheets (e.g. Excel)' (src/skill_names.py, since
    15 Dec 2026; before, the ESCO name plus the everyday name, 'Use spreadsheets software (Excel)')."""
    return sn.picker_name(label)


def skill_name(label, tools=()):
    """The recognisable name of a skill (src/skill_names.py), with the tools the student's resume named, if any."""
    return sn.name(label, tools)


def skill_table(features):
    """The skills a student can choose: label, shown name, kind, browse area (hidden mislabelled skills left out)."""
    f = features[~features.label.isin(rec.HIDDEN_LABELS)].copy()
    f["name"] = f.label.map(display_name)
    f["kind"] = f.skill_type.map(KIND_NAMES)
    f["area"] = f.group.map(lambda g: SOFT_AREAS.get(g, OTHER_AREAS.get(g, g)))
    unknown = sorted(set(f.area) - set(AREA_ORDER))
    assert not unknown, f"browse areas without a place in AREA_ORDER: {unknown}"
    f["area_rank"] = f.area.map(AREA_ORDER.index)
    f = f.sort_values(["area_rank", "name"], key=lambda s: s.str.lower() if s.dtype == object else s)
    return f[["col", "label", "name", "kind", "area", "area_rank"]].reset_index(drop=True)


def picker_options(table):
    """All choosable skill labels in alphabetical order of their shown name (for the search box)."""
    return sorted(table.label, key=lambda s: search_name(s).lower())


def areas_by_kind(table):
    """{kind: [areas in order]} for the browse panel."""
    t = table.drop_duplicates("area").sort_values("area_rank")
    return {k: t[t.kind == k].area.tolist() for k in KIND_ORDER if (t.kind == k).any()}


def implied_notes(labels, assets):
    """Skills the engine adds because the student's skills imply them: [(added label, [because labels])]."""
    feats = assets["features"]
    cols, _ = rec.skill_columns(labels, feats)
    have = set(cols)
    added = {}
    for c in cols:
        for p in assets["implies"].get(c, []):
            if p not in have:
                added.setdefault(p, []).append(c)
    lab = dict(zip(feats.col, feats.label))
    return [(lab[p], [lab[c] for c in because]) for p, because in added.items()]


def readiness(n_skills):
    """(ready, message) for the number of skills chosen."""
    if n_skills >= MIN_SKILLS:
        return True, f"{n_skills} skills selected. Ready to see your careers."
    left = MIN_SKILLS - n_skills
    return False, f"{n_skills} of {MIN_SKILLS} skills selected. Choose {left} more to continue."


def merge_area_choice(current, area_labels, chosen_in_area):
    """New skill list after the student changes the selection inside one browse area (order kept, new ones at the end)."""
    area, chosen = set(area_labels), set(chosen_in_area)
    out = [s for s in current if s not in area or s in chosen]
    return out + [s for s in chosen_in_area if s not in out]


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


def short_name(label):
    """A skill name for sentences: ESCO's '(computer programming)' tag dropped, e.g. 'Java (computer programming)' -> 'Java'."""
    return display_name(str(label).replace(" (computer programming)", ""))


def pct_text(p):
    """A role percentage as students read it: '62%', or 'under 1%' (never '0%' for a suggested role)."""
    return "under 1%" if p < 1 else f"{p:.0f}%"


def join_words(items):
    """['a', 'b', 'c'] -> 'a, b and c'."""
    items = [str(i) for i in items]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def sentence(text):
    """First letter upper case and a full stop: 'java and C++' -> 'Java and C++.'"""
    text = str(text).strip()
    return (text[:1].upper() + text[1:]).rstrip(".") + "." if text else ""


def yearly_text(d):
    """The chart's yearly values as one line of text (its table view)."""
    return ", ".join(f"{int(r.year)} {r['share_%']:.1f}%" for _, r in d["yearly"].iterrows())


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


# ---------------------------------------------------------------- Jobs beyond IT (Phase 9 Step 4)
AI_OUTSIDE_IT = (52, 75)     # Phase 5 Step 5: % of AI-skill ads and of data-skill ads outside IT jobs, 2023-2025


def other_job_cards(table, skills, assets):
    """The non-IT occupations of the engine's answer (Phase 8 Step 5 lookup) with what the screen shows for each.

    table: result["other_jobs"] from rec.recommend (empty when no occupation asks for at least 2 of the student's
    technical or business skills, each in at least 5% of its ads).
    """
    lk = assets.get("other_jobs")
    if lk is None or table is None or len(table) == 0:
        return []
    feats = assets["features"]
    cols, _ = rec.skill_columns(skills, feats)
    full = rec.expand_skills(cols, assets["implies"])
    mask = feats.skill_type.isin(rec.OTHER_TYPES).values
    labels = feats.label.values
    lt = lk["table"]
    cards = []
    for rank, r in enumerate(table.to_dict("records"), start=1):
        i = int(np.flatnonzero(lt.rome_code.values == r["ROME code"])[0])     # the occupation's row and skill profile
        row, p = lt.iloc[i], lk["profiles"][i]
        asks = sorted(((labels[c], float(p[c])) for c in full if mask[c] and p[c] >= rec.OTHER_MIN_SHARE), key=lambda x: -x[1])
        second = (row.second_unit, row.second_title) if isinstance(row.second_unit, str) and isinstance(row.second_title, str) else (None, None)
        cards.append({"rank": rank, "occupation": r["occupation"], "rome_code": r["ROME code"], "label_fr": row.label_fr,
                      "ads": int(row.ads), "closeness": float(r["match"]), "asks": asks,
                      "masco": {"code": row.masco_unit, "title": row.masco_title, "share": float(row["masco_share_%"]),
                                "strength": row.strength, "second_code": second[0], "second_title": second[1]}})
    return cards


def masco_strength_text(m):
    """How clearly an occupation's job titles fall in its MASCO group (Phase 8 Step 5: clear >= 75%, mostly >= 50%)."""
    words = {"clear": "a clear match", "mostly": "mostly this group", "mixed": "a mixed match"}.get(m["strength"], m["strength"])
    text = f"{words}: {m['share']:.0f}% of its job titles fall in this group"
    if m["strength"] != "clear" and m["second_code"]:
        text += f"; next is {m['second_code']} ({m['second_title']})"
    return text


def wide_other_skills(skills, assets, n=5):
    """The technical and business skills asked for by the most non-IT occupations (each in at least 5% of their ads,
    Phase 8 Step 5 lookup), leaving out the student's own: [(label, number of occupations)]. Shown when no job beyond IT
    matches, as counts from the ads, not advice."""
    lk = assets.get("other_jobs")
    if lk is None:
        return []
    feats = assets["features"]
    cols, _ = rec.skill_columns(skills, feats)
    have = set(rec.expand_skills(cols, assets["implies"]))
    wide = (np.vstack(lk["profiles"]) >= rec.OTHER_MIN_SHARE).sum(axis=0)
    ok = feats.skill_type.isin(rec.OTHER_TYPES).values & ~feats.label.isin(list(rec.HIDDEN_LABELS)).values
    order = [c for c in np.argsort(-wide, kind="stable") if ok[c] and c not in have and wide[c] > 0]
    return [(feats.label.values[c], int(wide[c])) for c in order[:n]]


# ---------------------------------------------------------------- Phase 10 redesign: interactive views
# Everything below only rearranges the engine's answers and the saved tables for the redesigned screens; no model,
# rule or number changes.
KIND_COLOURS = {"Technical": "#09875a", "Business & domain": "#86b02c", "Soft skills": "#2d8ac4", "Languages": "#d08a2a"}
OBSERVED_COLOUR, PROJECTED_COLOUR = "#09875a", "#6554A4"   # chart pair, checked for colour-blind separation


def skill_mix(labels, table):
    """The student's skills counted by kind, in the browse order: [(kind, count)] (for the skill-mix ring)."""
    kinds = dict(zip(table.label, table.kind))
    counts = {k: 0 for k in KIND_ORDER}
    for s in labels:
        if kinds.get(s) in counts:
            counts[kinds[s]] += 1
    return list(counts.items())


def studio_catalogue(table, assets):
    """The choosable skills for the skill studio: label, shown name, examples shown in brackets, words to search (the
    everyday names and the examples), formal name, kind, area and how common the skill is in recent IT ads (recent
    share %, Phase 6 Step 8), used only to list common skills first. The studio searches the shown name, the words to
    search and the label, so every search that worked with the ESCO names still works."""
    sid = assets["features"].set_index("col").skill
    recent = assets["market"]["recent_share_%"]
    out = []
    for r in table.itertuples():
        words = ", ".join(w for w in dict.fromkeys([EVERYDAY_NAMES.get(r.label, ""), sn.hint_words(r.label)]) if w)
        out.append({"l": r.label, "n": sn.name(r.label), "h": sn.HINTS.get(sn.skill_id(r.label), ""), "e": words,
                    "f": sn.formal(r.label) if sn.renamed(r.label) else "", "k": r.kind, "a": r.area,
                    "p": round(float(recent.get(sid.get(r.col), 0.0) or 0.0), 2)})
    return out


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


def plan_pruned(plan, owned):
    """The learning plan without skills the student now has: {career: [labels]} (careers left empty are dropped)."""
    owned = set(owned)
    out = {}
    for career, labels in (plan or {}).items():
        keep = [s for s in labels if s not in owned]
        if keep:
            out[career] = keep
    return out


def owned_labels(skills, assets):
    """The student's skills plus the ones they imply (the engine's view of what the student has)."""
    feats = assets["features"]
    cols, _ = rec.skill_columns(skills, feats)
    return [feats.label.values[c] for c in rec.expand_skills(cols, assets["implies"])]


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


def compare_options(jobs, skills, assets):
    """The student's technical and business skills (with the ones they imply) that at least one shown occupation's ads
    mention, the most widely mentioned first (for 'Compare one skill across these jobs')."""
    lk = assets.get("other_jobs")
    if not jobs or lk is None:
        return []
    feats = assets["features"]
    lt = lk["table"]
    rows = [lk["profiles"][int(np.flatnonzero(lt.rome_code.values == j["rome_code"])[0])] for j in jobs]
    mask = feats.skill_type.isin(rec.OTHER_TYPES).values
    labels = feats.label.values
    cols, _ = rec.skill_columns(skills, feats)
    out = []
    for c in rec.expand_skills(cols, assets["implies"]):
        if mask[c] and any(p[c] > 0 for p in rows):
            out.append((labels[c], sum(p[c] >= rec.OTHER_MIN_SHARE for p in rows), max(p[c] for p in rows)))
    out.sort(key=lambda t: (-t[1], -t[2], t[0].lower()))
    return [lab for lab, _, _ in out]


def occupation_compare(jobs, label, assets):
    """How often each shown occupation's recent ads mention one skill: [(occupation, % of its ads, ads mentioning it
    (rounded), its ads)], plus how many of all the non-IT occupations mention it in 5% or more of their ads."""
    lk = assets["other_jobs"]
    lt = lk["table"]
    col = int(assets["features"].set_index("label").col[label])
    rows = []
    for j in jobs:
        i = int(np.flatnonzero(lt.rome_code.values == j["rome_code"])[0])
        share = float(lk["profiles"][i][col])
        rows.append((j["occupation"], share, int(round(share / 100 * j["ads"])), j["ads"]))
    wide = int(sum(p[col] >= rec.OTHER_MIN_SHARE for p in lk["profiles"]))
    return rows, wide


def research_figures(models_dir):
    """Tested results saved with the models (Phases 6-8), read for the About story so no figure is typed twice."""
    import json
    from pathlib import Path
    d = Path(models_dir)
    role = json.loads((d / "07_role_settings.json").read_text())
    fc = json.loads((d / "06_forecast_method.json").read_text())
    gap = json.loads((d / "08_gap_ranker.json").read_text())
    out = {"top3": float(role["test_top3_accuracy"]) * 100, "role_model": role["prototype_model"],
           "method": fc["method"], "range": fc["range"], "coverage": float(fc["test_coverage_pct"]),
           "gap_recall": float(gap["test_recall_at_10"]) * 100}
    out.update(forecast_test(d.parent / "reports" / "tables"))
    out.update(career_tests(d.parent / "reports" / "tables"))
    return out


def career_tests(tables_dir):
    """The two Phase 8 Step 3 results that are easy to confuse, read from the saved tables (17 Dec 2026):
    - the broad IT role (one of 7) in the top 3 for simulated students with 6-8 and with 9 or more skills
      (08_sensitivity_careers_by_skills.csv, the evidence for asking for 6 skills);
    - the specific career (one of 17) on test students given 30-70% of a real ad's skills: the same career as the
      whole ad inside the right role, and the exact career in the top 3 (08_specialisation_consistency.csv).
    Missing tables leave the values out (About then shows the role result only)."""
    from pathlib import Path
    t = Path(tables_dir)
    out = {}
    try:
        s = pd.read_csv(t / "08_sensitivity_careers_by_skills.csv").set_index("skills given")
        out["role_top3_by_skills"] = {g: float(s.loc[g, "true role in top 3 %"]) for g in ("6-8", "9 or more")}
    except (OSError, ValueError, KeyError):
        pass
    try:
        c = pd.read_csv(t / "08_specialisation_consistency.csv")
        c = c[c.split == "test"]
        same = c["same specialisation as the full ad % (split roles)"]
        top3 = c["exact career top-3 %"]
        out["career_same"] = (float(same.min()), float(same.max()))
        out["career_top3"] = (float(top3.min()), float(top3.max()))
        out["career_baseline"] = float(c["baseline: largest specialisation %"].iloc[0])
    except (OSError, ValueError, KeyError, IndexError):
        pass
    return out


def forecast_test(tables_dir):
    """How the forecast intervals were tested (Phase 6 Step 6), read from the saved tables: the number of test
    forecasts (06_range_coverage.csv, row 'all') and the years they were for (06_design.csv, the 'test' rows, e.g.
    'Jan 2026 - Jul 2026 (7)'). These are historical tests on held-out years, not observed 2027 values."""
    import re
    from pathlib import Path
    t = Path(tables_dir)
    out = {"coverage_forecasts": None, "coverage_years": "2024 to July 2026"}
    try:
        cov = pd.read_csv(t / "06_range_coverage.csv")
        out["coverage_forecasts"] = int(cov.loc[cov.origin_month == "all", "forecasts"].iloc[0])
        des = pd.read_csv(t / "06_design.csv")
        months = des.loc[des.stage.str.startswith("test"), "forecast months"].tolist()
        spans = [re.match(r"(\w+) (\d{4}) - (\w+) (\d{4})", m).groups() for m in months]
        full = [s[1] for s in spans if s[0] == "Jan" and s[2] == "Dec"]
        part = [s for s in spans if not (s[0] == "Jan" and s[2] == "Dec")]
        names = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April", "May": "May", "Jun": "June",
                 "Jul": "July", "Aug": "August", "Sep": "September", "Oct": "October", "Nov": "November", "Dec": "December"}
        words = full + [f"{names[s[0]]} to {names[s[2]]} {s[3]}" for s in part]
        out["coverage_years"] = join_words(words)
    except (OSError, ValueError, KeyError, IndexError, AttributeError):
        pass                      # the tables are not there: the app still opens, with the general wording
    return out
