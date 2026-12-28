"""Offline step: build the non-IT occupation lookup from the raw ADEM files (Phase 8 Step 5)."""
import numpy as np
import pandas as pd

from carevolve.config import PROCESSED_DIR
from carevolve.domain.other_jobs import OTHER_TYPES

# ---------------------------------------------------------------- "where else your skills are wanted" (non-IT jobs)
OTHER_MIN_ADS, OTHER_MIN_SKILLS = 100, 2   # an occupation needs >= 100 ads that list >= 2 technical or business student skills

NAMES_FILE = PROCESSED_DIR.parent / "external" / "rome_occupations_en.csv"


def load_other_job_ads(start, end, features):
    """Unique non-IT ADEM ads (ROME code not M18) dated start..end, as (vac_key, occupation_code, label, date, col) rows
    for the technical and business student skills. Same cleaning as Phase 5 Step 5: exact duplicate rows removed, the
    vacancy key, and copied ads (same month, occupation, canton, sector and the same >= 5 skills) counted once."""
    from carevolve.config import COPY_MIN_SKILLS, IT_PREFIX
    from carevolve.data.raw import load_raw
    from carevolve.pipeline.prep import add_vacancy_key
    raw = load_raw()
    raw = raw[(raw.date >= start) & (raw.date <= end)].copy()
    raw = add_vacancy_key(raw.drop_duplicates(subset=["vacancy_id", "skill", "skill_uri", "positions", "month", "year", "canton",
                                                      "occupation_code", "occupation_label", "nace_code", "nace_label"]).copy())
    for c in ["skill", "occupation_code", "occupation_label", "canton", "nace_code"]:
        raw[c] = raw[c].astype(str)
    raw = raw[(raw.skill != "") & ~raw.occupation_code.str.startswith(IT_PREFIX)].drop_duplicates(["vac_key", "skill"])
    per = raw.groupby("vac_key").agg(date=("date", "first"), occupation_code=("occupation_code", "first"),
                                     canton=("canton", "first"), nace_code=("nace_code", "first"), n=("skill", "size"))
    per["skills"] = raw.sort_values("skill").groupby("vac_key").skill.agg("|".join)
    copy = (per.n >= COPY_MIN_SKILLS) & per[["date", "occupation_code", "canton", "nace_code", "skills"]].duplicated()
    raw = raw[raw.vac_key.isin(per.index[~copy])]
    col_of = dict(zip(features.skill, features.col))
    keep_types = set(features.skill[features.skill_type.isin(OTHER_TYPES)])
    r = raw[raw.skill.isin(keep_types)].copy()
    r["col"] = r.skill.map(col_of).astype(int)
    return r[["vac_key", "occupation_code", "occupation_label", "date", "col"]].reset_index(drop=True)


def build_other_jobs(ads, n_features, min_ads=OTHER_MIN_ADS, min_skills=OTHER_MIN_SKILLS):
    """Skill profile of every non-IT occupation with enough ads: % of its ads asking for each skill, plus the IDF
    weights used for matching (rare skills count more). ads: rows from load_other_job_ads."""
    n = ads.groupby("vac_key").col.size()
    a = ads[ads.vac_key.isin(n.index[n >= min_skills])]
    occ_ads = a.groupby("occupation_code").vac_key.nunique()
    occs = occ_ads.index[occ_ads >= min_ads]
    a = a[a.occupation_code.isin(occs)]
    n_ads = a.vac_key.nunique()
    df = np.bincount(a.drop_duplicates(["vac_key", "col"]).col, minlength=n_features)
    idf = np.log((1 + n_ads) / (1 + df)) + 1
    prof = np.zeros((len(occs), n_features))
    for i, o in enumerate(occs):
        ao = a[a.occupation_code == o]
        prof[i] = np.bincount(ao.col, minlength=n_features) / ao.vac_key.nunique() * 100
    names = pd.read_csv(NAMES_FILE).set_index("rome_code").name_en if NAMES_FILE.exists() else pd.Series(dtype=str)
    labels = a.drop_duplicates("occupation_code").set_index("occupation_code").occupation_label
    table = pd.DataFrame({"rome_code": occs, "occupation": [names.get(o, labels[o]) for o in occs],
                          "label_fr": [labels[o] for o in occs], "ads": occ_ads[occs].values})
    return {"table": table, "profiles": prof, "idf": idf, "period": f"{a.date.min():%Y-%m} - {a.date.max():%Y-%m}", "ads": n_ads}
