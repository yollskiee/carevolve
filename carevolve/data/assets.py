"""Load the trained models and tables the app needs, once."""
import json

import joblib
import pandas as pd

from carevolve.config import MODEL_DIR, ROLE_MASCO
from carevolve.data import store
from carevolve.data.esco import cached_isco_titles
from carevolve.data.role_data import load_role_data
from carevolve.domain import roles as rl
from carevolve.domain.scoring import DEFAULT_RANKER, RECENT_START, implied_skills, target_shares

RANKER_FILE = MODEL_DIR / "08_gap_ranker.json"   # the ranker chosen in Phase 8 Step 4 (the app uses it when present)
OTHER_FILE = MODEL_DIR / "08_other_jobs.joblib"   # the non-IT lookup built in Phase 8 Step 5 (used when present)


# ---------------------------------------------------------------- the app copy
def load_app_assets():
    """Everything the prototype needs, built from all data (Phases 5-7 outputs)."""
    import xgboost as xgb
    X, rows, feats, roles = load_role_data()
    model = xgb.XGBClassifier()
    model.load_model(MODEL_DIR / "07_role_model.json")
    specs = joblib.load(MODEL_DIR / "07_specialisations.joblib")
    ads = store.table("ad_specialisation")
    assert (ads.vac_key.values == rows.vac_key.values).all()
    end = str(pd.to_datetime(rows.date).max().date())
    shares = target_shares(X, rows, ads.specialisation.values, RECENT_START, end)
    shap = store.table("skill_role_push")
    market = store.table("market_skill").set_index("skill").rename_axis(None)
    related = store.table("related_skill")
    implies = implied_skills(X, rl.split_index(rows, "train"))
    spec_out = store.table("specialisation_outlook").set_index("specialisation")
    if store.source() == "db":
        ranker, isco = store.document("gap_ranker")["ranker"], store.document("isco_titles")
    else:
        ranker = json.loads(RANKER_FILE.read_text())["ranker"] if RANKER_FILE.exists() else DEFAULT_RANKER
        isco = cached_isco_titles()
    other = store.other_jobs()
    # for the app (Phase 9): what sets each career apart (Phase 7 Step 6), its yearly demand (Phase 7 Step 7), MASCO titles
    spec_info = store.table("specialisation").set_index("specialisation")
    dem = store.table("specialisation_demand").assign(year=lambda d: pd.to_datetime(d.period).dt.year)
    spec_yearly = dem.groupby(["specialisation", "year"])[["ads", "total"]].sum().reset_index()
    spec_yearly["share_%"] = 100 * spec_yearly.ads / spec_yearly.total
    # yearly share of IT ads for every skill (Phase 9 small charts): the mean over the periods of its Phase 6 forecast
    # series, so 2025 matches the outlook table, or over its monthly shares when it was too rare to forecast
    sm = store.table("skill_month")
    by_month = sm.assign(year=sm.date.dt.year).groupby(["skill", "year"])["share"].mean()
    ser = store.table("forecast_series")
    by_series = ser[ser.kind == "skill"].groupby(["name", "year"])["y"].mean().rename_axis(["skill", "year"])
    skill_yearly = by_series.combine_first(by_month).rename("share_%").reset_index()
    masco_titles = {code: title for code, title in ROLE_MASCO.values()}
    masco_titles.update({k: v for k, v in isco.items() if v})
    return {"spec_info": spec_info, "spec_yearly": spec_yearly, "skill_yearly": skill_yearly, "masco_titles": masco_titles, "other_jobs": other, "model": model, "features": feats, "roles": roles, "specs": specs, "shares": shares, "push": shap,
            "market": market, "related": related, "implies": implies, "spec_outlook": spec_out, "ranker": ranker,
            "recent": f"{RECENT_START[:4]} - {end[:7]}", "ads": len(rows),
            "period": (str(pd.to_datetime(rows.date).min().date())[:7], end[:7])}
