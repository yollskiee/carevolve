"""What Jobs beyond IT shows: occupation cards and comparisons."""
import numpy as np

from carevolve import engine as rec

# ---------------------------------------------------------------- Jobs beyond IT (Phase 9 Step 4)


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
