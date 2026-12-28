"""Matching a student's skills to occupations outside IT (Phase 8 Step 5)."""
import numpy as np
import pandas as pd

OTHER_TYPES = ("technical", "business & domain")   # soft skills and languages would match every job


def other_jobs_scores(student_cols_list, lookup, types_mask):
    """Cosine similarity (TF-IDF) between each student (list of columns) and every occupation profile."""
    occ = lookup["profiles"] * lookup["idf"]
    occ = occ / np.maximum(np.linalg.norm(occ, axis=1, keepdims=True), 1e-12)
    S = np.zeros((len(student_cols_list), occ.shape[1]))
    for i, cols in enumerate(student_cols_list):
        S[i, cols] = 1
    S = S * types_mask * lookup["idf"]
    S = S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)
    return S @ occ.T


def masco_label(t):
    """'2413 Financial analysts (clear)'; a mixed sheet also names its second group."""
    lab = f"{t.masco_unit} {t.masco_title} ({t.strength})"
    if t.strength == "mixed" and isinstance(t.get("second_unit"), str):
        lab += f"; also {t.second_unit} {t.second_title}"
    return lab

OTHER_MIN_COMMON, OTHER_MIN_SHARE = 2, 5.0   # shown only if >= 2 of the student's skills are each in >= 5% of its ads


def other_jobs(cols, lookup, features, k=3, min_share=OTHER_MIN_SHARE, min_common=OTHER_MIN_COMMON):
    """Top-k non-IT occupations for one student, with the student's skills each one asks for (>= min_share % of its ads).
    An occupation is shown only if at least min_common of the student's skills pass that bar."""
    mask = features.skill_type.isin(OTHER_TYPES).values.astype(float)
    sim = other_jobs_scores([list(cols)], lookup, mask)[0]
    out = []
    for i in np.argsort(-sim):
        if sim[i] <= 0 or len(out) == k:
            break
        p = lookup["profiles"][i]
        mine = sorted([c for c in cols if p[c] >= min_share and mask[c]], key=lambda c: -p[c])
        if len(mine) < min_common:
            continue
        t = lookup["table"].iloc[i]
        masco = {"MASCO group": masco_label(t)} if "masco_unit" in t.index else {}
        out.append({"occupation": t.occupation, **masco, "ROME code": t.rome_code, "match": round(float(sim[i]), 3),
                    "your skills it asks for (% of its ads)": ", ".join(f"{features.label[c]} {p[c]:.0f}%" for c in mine) or "-",
                    "its ads": int(t.ads)})
    return pd.DataFrame(out)
