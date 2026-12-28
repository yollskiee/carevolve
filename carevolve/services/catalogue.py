"""The skills a student can choose, the example students and the profile rules."""
from carevolve import engine as rec
from carevolve.domain import skill_names as sn
from carevolve.domain.skill_names import EVERYDAY_NAMES
from carevolve.services.text import display_name, search_name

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

# ---------------------------------------------------------------- Phase 10 redesign: interactive views
# Everything below only rearranges the engine's answers and the saved tables for the redesigned screens; no model,
# rule or number changes.
KIND_COLOURS = {"Technical": "#09875a", "Business & domain": "#86b02c", "Soft skills": "#2d8ac4", "Languages": "#d08a2a"}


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
