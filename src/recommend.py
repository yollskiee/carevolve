"""Phase 8 (RO2, RO3): the recommendation engine behind the prototype.

A student gives skills (from the 437 the role model knows). The engine returns:
1. the top 3 IT roles (XGBoost role model, Phase 7) with probabilities and the student's skills behind each;
2. the closest specialisation inside each role (Phase 7 Steps 5-6), its ESCO reference and its demand (Phase 7 Step 7);
3. a ranked skill gap for each suggested career: skills the career's recent ads ask for that the student does not list,
   with the market category (Phase 6 Step 8), the 2027 outlook or long-run trend, and related skills (Phase 5 Step 4).

Every time-dependent part is built by functions that take a cut-off, so the same code makes
- the **app copy** (all data, used by the prototype) and
- the **evaluation copy** (fitted on 2015-2022 only, used to test the engine on 2023-2026 synthetic students).
"""
import joblib
import numpy as np
import pandas as pd
import scipy.sparse as sp

from .config import PROCESSED_DIR, MODEL_DIR, TABLE_DIR, ROLE_MASCO, ROLE_NAMES

from . import roles as rl

ROLE_CODE = {name: code for code, name in ROLE_NAMES.items()}   # role name -> ROME code (for its MASCO group)

RECENT_START = "2024-01-01"        # app copy: recent demand = 2024 - Jul 2026 (as Phase 6 Step 8)
SHRINK_ADS = 50                    # a specialisation's skill shares lean on its role's shares with the weight of 50 ads
CATEGORY_ORDER = ["Priority", "Core", "Emerging", "Niche", "Declining"]
GAP_KINDS = {"technical & business": ("technical", "business & domain"), "soft skills & languages": ("soft", "language")}
IMPLY_MIN_ADS, IMPLY_MIN_SHARE = 50, 0.95   # skill A implies B if >= 95% of A's training ads (at least 50) also list B
# shown to nobody: ESCO's "ML (computer programming)" is the ML language family, but every ad with it also lists
# machine learning (Phase 8 Step 1): the ad tagger reads the abbreviation "ML" as the language
HIDDEN_LABELS = {"ML (computer programming)": "the abbreviation ML for machine learning, tagged by ESCO as a programming language"}
# default gap ranker (the plan's rule); Step 4 compares variants on 2023 and fixes the one the app uses
DEFAULT_RANKER = {"level": "career", "category_weight": {"Priority": 1.25, "Core": 1.0, "Emerging": 1.0, "Niche": 0.8, "Declining": 0.6},
                  "push_weight": 0.5}
RANKER_FILE = MODEL_DIR / "08_gap_ranker.json"   # the ranker chosen in Phase 8 Step 4 (the app uses it when present)
OTHER_FILE = MODEL_DIR / "08_other_jobs.joblib"   # the non-IT lookup built in Phase 8 Step 5 (used when present)


# ---------------------------------------------------------------- building blocks (shared by app and evaluation copies)
def target_shares(X, rows, spec_of, start, end, shrink=SHRINK_ADS):
    """Share (%) of a career's ads that ask for each skill, in ads dated start..end (inclusive strings 'YYYY-MM-DD').

    Two levels: each role, and each specialisation inside it. A specialisation's share is pulled towards its role's
    share: (ads with the skill + shrink * role share) / (ads + shrink), so small specialisations are not noisy.
    Returns a long table: role, specialisation (-1 = whole role), ads, skill column, share_%.
    """
    d = pd.to_datetime(rows.date).values
    win = (d >= np.datetime64(start)) & (d <= np.datetime64(end))
    Xb = (X[win] > 0).astype(np.float32).tocsr()
    role, spec = rows.role.values[win], np.asarray(spec_of)[win]
    out = []
    for r in pd.unique(rows.role):
        m = role == r
        n_r = int(m.sum())
        p_role = np.asarray(Xb[m].sum(axis=0)).ravel() / max(n_r, 1)
        out.append(pd.DataFrame({"role": r, "specialisation": -1, "ads": n_r, "col": np.arange(X.shape[1]), "share_%": p_role * 100}))
        for g in sorted(set(spec[m]) - {-1}):
            mg = m & (spec == g)
            n_g = int(mg.sum())
            cnt = np.asarray(Xb[mg].sum(axis=0)).ravel()
            out.append(pd.DataFrame({"role": r, "specialisation": int(g), "ads": n_g, "col": np.arange(X.shape[1]),
                                     "share_%": (cnt + shrink * p_role) / (n_g + shrink) * 100}))
    return pd.concat(out, ignore_index=True)


def role_push(model, X, rows, roles, idx):
    """SHAP push when present: for each role and skill, the mean contribution (log-odds) of the skill to that role
    over the ads in idx that have the skill (Phase 7 Step 4 definition)."""
    sv = rl.shap_values(model, X[idx])                      # (ads, roles, skills + 1)
    Xb = (X[idx] > 0).toarray()
    n = Xb.sum(axis=0)
    out = []
    for k, r in enumerate(roles):
        push = (sv[:, k, :-1] * Xb).sum(axis=0) / np.maximum(n, 1)
        out.append(pd.DataFrame({"role": r, "col": np.arange(X.shape[1]), "push_when_present": np.where(n > 0, push, 0.0)}))
    return pd.concat(out, ignore_index=True)


def implied_skills(X, idx, min_ads=IMPLY_MIN_ADS, min_share=IMPLY_MIN_SHARE):
    """{column: [columns it implies]}: B is implied by A when at least min_share of the ads in idx that list A (at least
    min_ads of them) also list B. These are mostly a specific skill and its broader parent (SQL Server -> SQL), which
    ADEM's tagger adds together; a student who enters the specific skill gets the parent added as well."""
    Xb = (X[idx] > 0).astype(np.float32).tocsr()
    co = (Xb.T @ Xb).toarray()
    n = np.diag(co).copy()
    np.fill_diagonal(co, 0)
    share = co / np.maximum(n[:, None], 1)
    return {int(a): [int(b) for b in np.flatnonzero(share[a] >= min_share)] for a in np.flatnonzero(n >= min_ads)
            if (share[a] >= min_share).any()}


def expand_skills(cols, implies):
    """The student's skills plus every skill they imply (followed until nothing new is added)."""
    out, todo = set(cols), list(cols)
    while todo:
        for b in implies.get(todo.pop(), []):
            if b not in out:
                out.add(b); todo.append(b)
    return sorted(out)


def gap_scores(share, category, push, ranker=DEFAULT_RANKER):
    """Score of each missing skill: share of the career's ads x category weight x (1 + push weight x positive push)."""
    w = pd.Series(category).map(ranker["category_weight"]).fillna(1.0).values
    return np.asarray(share, float) / 100 * w * (1 + ranker["push_weight"] * np.clip(np.asarray(push, float), 0, None))


def market_categories(end_year, recent_years=3, in_demand=3.0, outlook=None):
    """Market category of every kept skill as it looked at the end of `end_year` (Phase 6 Step 8 rules).

    - long-run trend 2015..end_year on % of skill mentions AND % of ads (Phase 5 method: Mann-Kendall, Sen,
      Benjamini-Hochberg); it counts only when both agree;
    - recent share = % of unique IT ads in the last `recent_years` full years;
    - momentum = the trend, or the outlook first when one is given (Series: 'likely higher' / 'likely lower' / other);
    - Priority (in demand, growing), Core (in demand, stable), Emerging (not in demand, growing), Declining, Niche.
    The evaluation copy uses end_year 2022 and no outlook, so nothing from 2023 onwards is used.
    """
    from .trends import trend_table
    vac = pd.read_parquet(PROCESSED_DIR / "04_vacancies.parquet", columns=["vac_key", "year", "is_copy"])
    u = vac[~vac.is_copy & (vac.year <= end_year)]
    vsk = pd.read_parquet(PROCESSED_DIR / "04_vacancy_skills.parquet", columns=["vac_key", "skill", "year"])
    vsk = vsk[vsk.vac_key.isin(u.vac_key)]
    ads_y = u.groupby("year").size()
    ads_pct = vsk.groupby(["year", "skill"]).vac_key.nunique().unstack(fill_value=0).div(ads_y, axis=0) * 100
    men = vsk.groupby(["year", "skill"]).size().unstack(fill_value=0)
    men_pct = men.div(men.sum(axis=1), axis=0) * 100
    years = list(range(2015, end_year + 1))
    t_men, t_ads = trend_table(men_pct.loc[years]), trend_table(ads_pct.loc[years])
    recent = vsk[vsk.year > end_year - recent_years].groupby("skill").vac_key.nunique() / ads_y.loc[end_year - recent_years + 1:].sum() * 100
    mk = pd.DataFrame({"recent_share_%": recent.reindex(ads_pct.columns).fillna(0),
                       "trend_in_mentions": t_men.trend, "trend_in_ads": t_ads.trend})
    mk["long_run_trend"] = np.where((mk.trend_in_mentions == "rising") & (mk.trend_in_ads == "rising"), "rising",
                                    np.where((mk.trend_in_mentions == "falling") & (mk.trend_in_ads == "falling"), "falling", "no clear trend"))
    o = (outlook.reindex(mk.index) if outlook is not None else pd.Series(index=mk.index, dtype=object)).fillna("not available")
    up, down = o == "likely higher", o == "likely lower"
    mk["outlook_2027"] = o if outlook is not None else f"not available (as of {end_year})"
    mk["momentum"] = np.select([up | ((mk.long_run_trend == "rising") & ~down), down | ((mk.long_run_trend == "falling") & ~up)],
                               ["growing", "declining"], "stable")
    indem = mk["recent_share_%"] >= in_demand
    mk["category"] = np.select([indem & (mk.momentum == "growing"), indem & (mk.momentum == "stable"),
                                ~indem & (mk.momentum == "growing"), mk.momentum == "declining"],
                               ["Priority", "Core", "Emerging", "Declining"], "Niche")
    return mk


# ---------------------------------------------------------------- the app copy
def load_app_assets():
    """Everything the prototype needs, built from all data (Phases 5-7 outputs)."""
    import xgboost as xgb
    X, rows, feats, roles = rl.load_role_data()
    model = xgb.XGBClassifier()
    model.load_model(MODEL_DIR / "07_role_model.json")
    specs = joblib.load(MODEL_DIR / "07_specialisations.joblib")
    ads = pd.read_parquet(PROCESSED_DIR / "07_ad_specialisations.parquet")
    assert (ads.vac_key.values == rows.vac_key.values).all()
    end = str(pd.to_datetime(rows.date).max().date())
    shares = target_shares(X, rows, ads.specialisation.values, RECENT_START, end)
    shap = pd.read_parquet(PROCESSED_DIR / "07_skill_role_shap.parquet")[["role", "col", "push_when_present"]]
    market = pd.read_parquet(PROCESSED_DIR / "06_market_skill_gaps.parquet")
    related = pd.read_parquet(PROCESSED_DIR / "05_related_skills.parquet")
    implies = implied_skills(X, rl.split_index(rows, "train"))
    spec_out = pd.read_parquet(PROCESSED_DIR / "07_specialisation_outlook.parquet")
    import json
    ranker = json.loads(RANKER_FILE.read_text())["ranker"] if RANKER_FILE.exists() else DEFAULT_RANKER
    other = joblib.load(OTHER_FILE) if OTHER_FILE.exists() else None
    # for the app (Phase 9): what sets each career apart (Phase 7 Step 6), its yearly demand (Phase 7 Step 7), MASCO titles
    spec_info = pd.read_csv(TABLE_DIR / "07_specialisation_names.csv", dtype={"ISCO": str}).set_index("specialisation")
    dem = pd.read_parquet(PROCESSED_DIR / "07_specialisation_demand.parquet").assign(year=lambda d: pd.to_datetime(d.period).dt.year)
    spec_yearly = dem.groupby(["specialisation", "year"])[["ads", "total"]].sum().reset_index()
    spec_yearly["share_%"] = 100 * spec_yearly.ads / spec_yearly.total
    # yearly share of IT ads for every skill (Phase 9 small charts): the mean over the periods of its Phase 6 forecast
    # series, so 2025 matches the outlook table, or over its monthly shares when it was too rare to forecast
    sm = pd.read_parquet(PROCESSED_DIR / "04_skill_month.parquet", columns=["skill", "date", "share"])
    by_month = sm.assign(year=sm.date.dt.year).groupby(["skill", "year"])["share"].mean()
    ser = pd.read_parquet(PROCESSED_DIR / "06_series.parquet", columns=["name", "kind", "year", "y"])
    by_series = ser[ser.kind == "skill"].groupby(["name", "year"])["y"].mean().rename_axis(["skill", "year"])
    skill_yearly = by_series.combine_first(by_month).rename("share_%").reset_index()
    from .esco import cached_isco_titles
    masco_titles = {code: title for code, title in ROLE_MASCO.values()}
    masco_titles.update({k: v for k, v in cached_isco_titles().items() if v})
    return {"spec_info": spec_info, "spec_yearly": spec_yearly, "skill_yearly": skill_yearly, "masco_titles": masco_titles, "other_jobs": other, "model": model, "features": feats, "roles": roles, "specs": specs, "shares": shares, "push": shap,
            "market": market, "related": related, "implies": implies, "spec_outlook": spec_out, "ranker": ranker,
            "recent": f"{RECENT_START[:4]} - {end[:7]}", "ads": len(rows),
            "period": (str(pd.to_datetime(rows.date).min().date())[:7], end[:7])}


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
    df = df.sort_values("score", ascending=False).head(n)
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


# ---------------------------------------------------------------- "where else your skills are wanted" (non-IT jobs)
OTHER_MIN_ADS, OTHER_MIN_SKILLS = 100, 2   # an occupation needs >= 100 ads that list >= 2 technical or business student skills
OTHER_TYPES = ("technical", "business & domain")   # soft skills and languages would match every job
NAMES_FILE = PROCESSED_DIR.parent / "external" / "rome_occupations_en.csv"


def load_other_job_ads(start, end, features):
    """Unique non-IT ADEM ads (ROME code not M18) dated start..end, as (vac_key, occupation_code, label, date, col) rows
    for the technical and business student skills. Same cleaning as Phase 5 Step 5: exact duplicate rows removed, the
    vacancy key, and copied ads (same month, occupation, canton, sector and the same >= 5 skills) counted once."""
    from .load import load_raw
    from .prep import add_vacancy_key
    from .config import IT_PREFIX, COPY_MIN_SKILLS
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
