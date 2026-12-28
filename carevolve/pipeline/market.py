"""Offline step: the market category of every skill as of a year (Phase 6 Step 8 rules)."""
import numpy as np
import pandas as pd

from carevolve.config import PROCESSED_DIR


def market_categories(end_year, recent_years=3, in_demand=3.0, outlook=None):
    """Market category of every kept skill as it looked at the end of `end_year` (Phase 6 Step 8 rules).

    - long-run trend 2015..end_year on % of skill mentions AND % of ads (Phase 5 method: Mann-Kendall, Sen,
      Benjamini-Hochberg); it counts only when both agree;
    - recent share = % of unique IT ads in the last `recent_years` full years;
    - momentum = the trend, or the outlook first when one is given (Series: 'likely higher' / 'likely lower' / other);
    - Priority (in demand, growing), Core (in demand, stable), Emerging (not in demand, growing), Declining, Niche.
    The evaluation copy uses end_year 2022 and no outlook, so nothing from 2023 onwards is used.
    """
    from carevolve.domain.trends import trend_table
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
