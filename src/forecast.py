"""Forecasting helpers for Phase 6 (RO2): evaluation design and error measures.

Design (fixed before any model is fitted):
- Every forecast is made at the end of a calendar year (the "origin") for each month (or quarter) of the next year.
- Rolling validation (tuning, model choice): origins end of 2020, 2021, 2022 -> forecasts for 2021, 2022, 2023.
- Final test (used once): origins end of 2023, 2024, 2025 -> forecasts for 2024, 2025, Jan-Jul 2026.
- Models only see data up to the origin.
"""
import numpy as np
import pandas as pd

from .config import TRAIN_END_YEAR, VALID_YEAR, TEST_START_YEAR, DATA_END

PERIODS_PER_YEAR = {"M": 12, "Q": 4}
VALID_ORIGINS = [2020, 2021, VALID_YEAR - 1]                 # forecast years 2021, 2022, 2023
TEST_ORIGINS = [TEST_START_YEAR - 1, TEST_START_YEAR, TEST_START_YEAR + 1]   # forecast years 2024, 2025, 2026
# 2027 check: the data ends in July 2026, so a 2027 forecast is made in July, 6-17 months ahead. Forecasts made in July
# for the whole next year are therefore tested too (quarterly series: from the end of Q2).
JULY_VALID_ORIGINS = [2020, 2021, VALID_YEAR - 1]           # July 2020 -> 2021, ..., July 2022 -> 2023 (reported, not tuned on)
JULY_TEST_ORIGINS = [TEST_START_YEAR - 1, TEST_START_YEAR]  # July 2023 -> 2024, July 2024 -> 2025


def last_period(freq):
    """Last complete period in the study window (Jul 2026 for months, Q2 2026 for quarters)."""
    end = pd.Timestamp(DATA_END)
    if freq == "M":
        return end
    q = end.to_period("Q")
    return (q if end.month % 3 == 0 else q - 1).start_time


def origin_period(year, freq, month=12):
    """The last period the models see at an origin: December (or July) of `year`; for quarters the last complete one
    (Q4 for December, Q2 for July). Periods are labelled by their first day."""
    t = pd.Timestamp(f"{year}-{month:02d}-01")
    if freq == "M":
        return t
    q = t.to_period("Q")
    return (q if month % 3 == 0 else q - 1).start_time


def forecast_periods(origin_year, freq):
    """The periods forecast from the end of `origin_year`: the next calendar year, cut at the end of the data."""
    start = pd.Timestamp(f"{origin_year + 1}-01-01")
    periods = pd.date_range(start, periods=PERIODS_PER_YEAR[freq], freq="MS" if freq == "M" else "QS")
    return periods[periods <= last_period(freq)]


def mase_scale(y_train):
    """Mean absolute one-step change on the training years: the error of a naive 'same as last period' forecast.
    MASE = model MAE / this scale, so MASE < 1 means better than naive (non-seasonal, as Phase 5 found no yearly pattern)."""
    y = np.asarray(y_train, float)
    return np.mean(np.abs(np.diff(y)))


def errors(y_true, y_pred, scale):
    """MAE (points of share), RMSE and MASE for one series and one set of forecasts."""
    e = np.asarray(y_true, float) - np.asarray(y_pred, float)
    mae = np.mean(np.abs(e))
    return {"mae": mae, "rmse": np.sqrt(np.mean(e ** 2)), "mase": mae / scale if scale > 0 else np.nan}


def sampling_sd(share_pct, total):
    """Standard deviation of a share (in %) caused only by chance, if `total` ads are drawn each period (binomial)."""
    p = np.clip(np.asarray(share_pct, float) / 100, 0, 1)
    n = np.asarray(total, float)
    return np.sqrt(p * (1 - p) / np.where(n > 0, n, np.nan)) * 100


# ---------------------------------------------------------------- simple methods (Step 2)
def simple_forecasts(hist, h, freq):
    """The simple methods every model must beat, from the history up to the origin (oldest first), for h periods.
    naive: last value | mean_1y: mean of the last year | seasonal_naive: same month (quarter) last year |
    trend_3y: straight line fitted to the last three years, extended."""
    y = np.asarray(hist, float)
    k = PERIODS_PER_YEAR[freq]
    steps = np.arange(1, h + 1)
    last3 = y[-3 * k:]
    slope, intercept = np.polyfit(np.arange(len(last3)), last3, 1)
    out = {"naive": np.repeat(y[-1], h),
           "mean_1y": np.repeat(y[-k:].mean(), h),
           "seasonal_naive": np.resize(y[-k:], h),           # step i = the same month one (or more) years earlier
           "trend_3y": intercept + slope * (len(last3) - 1 + steps)}
    return {m: np.clip(v, 0, 100) for m, v in out.items()}


ETS_SPECS = {"ETS simple (A,N,N)": dict(trend=None),
             "ETS trend (A,A,N)": dict(trend="add"),
             "ETS damped trend (A,Ad,N)": dict(trend="add", damped_trend=True),
             "ETS seasonal (A,N,A)": dict(trend=None, seasonal="add")}


def ets_forecast(hist, h, freq, spec):
    """Exponential smoothing (statsmodels ETSModel, additive errors) fitted to the history, forecast h periods.
    Returns (forecast, AICc)."""
    import warnings
    from statsmodels.tsa.exponential_smoothing.ets import ETSModel
    kw = dict(ETS_SPECS[spec])
    if kw.get("seasonal"):
        kw["seasonal_periods"] = PERIODS_PER_YEAR[freq]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = ETSModel(np.asarray(hist, float), error="add", **kw).fit(disp=False)
    return np.clip(fit.forecast(h), 0, 100), fit.aicc


def score(fcst, scales):
    """Errors per series, origin and method from a long forecast table with columns
    series_id, origin, method, y_true, y_pred. `scales` maps series_id -> MASE scale (training years).
    bias = mean(actual - forecast): positive means the method forecast too low."""
    g = fcst.assign(e=fcst.y_true - fcst.y_pred)
    g = g.assign(abs_e=g.e.abs(), sq_e=g.e ** 2)
    out = g.groupby(["series_id", "origin", "method"], as_index=False).agg(
        mae=("abs_e", "mean"), mse=("sq_e", "mean"), bias=("e", "mean"), n=("e", "size"))
    out["rmse"] = np.sqrt(out.pop("mse"))
    out["mase"] = out.mae / out.series_id.map(scales)
    return out


def theta_forecast(hist, h, freq):
    """Theta method (statsmodels ThetaModel, no seasonal adjustment): a classic forecasting benchmark."""
    import warnings
    from statsmodels.tsa.forecasting.theta import ThetaModel
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = ThetaModel(np.asarray(hist, float), period=PERIODS_PER_YEAR[freq], deseasonalize=False).fit()
    return np.clip(np.asarray(fit.forecast(h)), 0, 100)


def all_simple_forecasts(hist, steps, freq, ets_spec):
    """Every simple method (including the chosen ETS and Theta) for the given steps ahead (1 = next period).
    Used for origins in December (steps 1-12) and in July (steps 6-17)."""
    H, idx = max(steps), np.asarray(steps) - 1
    p = simple_forecasts(hist, H, freq)
    p[ets_spec], _ = ets_forecast(hist, H, freq, ets_spec)
    p["theta"] = theta_forecast(hist, H, freq)
    return {m: v[idx] for m, v in p.items()}


# ---------------------------------------------------------------- machine learning (Step 3)
MAX_H = {"M": 17, "Q": 6}      # longest horizon: July origin -> December of the next year (Q2 -> Q4)
KINDS = ["skill", "skill group", "role"]


def _rolling_slope(y, w):
    """Slope of a straight line through the last w values (per period)."""
    x = np.arange(w) - (w - 1) / 2
    return y.rolling(w).apply(lambda v: np.dot(x, v) / np.dot(x, x), raw=True)


def origin_features(y, total, freq):
    """Features known at the end of each period (the origin), for one series.

    Everything is measured relative to the mean of the last year (the best simple method) and divided by the series'
    typical one-step change up to that origin, so one model can learn from series of very different sizes.
    y, total: share (%) and number of IT ads, indexed by period, oldest first."""
    k = PERIODS_PER_YEAR[freq]
    level = y.rolling(k).mean()
    scale = y.diff().abs().expanding(min_periods=k).mean()          # only data up to the origin
    f = pd.DataFrame({"level": level, "scale": scale}, index=y.index)
    for lag in range(k):                                             # lag_1 = the value at the origin
        f[f"lag_{lag + 1}"] = (y.shift(lag) - level) / scale
    for w in ((3, 6) if freq == "M" else (2,)):
        f[f"mean_last_{w}"] = (y.rolling(w).mean() - level) / scale
    f["change_vs_year_before"] = (level - level.shift(k)) / scale
    f["slope_2y"] = _rolling_slope(y, 2 * k) / scale
    f["volatility_1y"] = y.rolling(k).std() / scale
    f["noise_1y"] = sampling_sd(level, total.rolling(k).mean()) / scale
    f["log_level"] = np.log(level + 0.1)
    return f


def supervised(series, freq, max_h=None):
    """Rows of (origin, horizon) -> target for every series of one frequency.

    target_z = (share at origin + h - level at origin) / scale at origin. A forecast is level + scale * z, so a model that
    predicts z = 0 is exactly the mean of last year. Rows keep `period` (target period) and `origin` (last period seen)."""
    max_h = max_h or MAX_H[freq]
    out = []
    for sid, d in series[series.freq == freq].groupby("series_id"):
        d = d.set_index("period")
        f = origin_features(d.y, d.total, freq).dropna()
        f["origin_month"] = f.index.month
        for kind in KINDS:
            f[f"kind_{kind.replace(' ', '_')}"] = int(d.kind.iloc[0] == kind)
        yv = d.y.values
        pos = {p: i for i, p in enumerate(d.index)}
        for h in range(1, max_h + 1):
            g = f.copy()
            g["h"] = h
            idx = np.array([pos[p] + h for p in g.index])
            ok = idx < len(yv)
            g = g[ok]
            g["period"] = d.index[idx[ok]]
            g["y_true"] = yv[idx[ok]]
            out.append(g.assign(series_id=sid).rename_axis("origin").reset_index())
    df = pd.concat(out, ignore_index=True)
    df["target_month"] = df.period.dt.month
    df["target_z"] = (df.y_true - df.level) / df.scale
    return df


FEATURES_EXCLUDE = {"origin", "period", "series_id", "y_true", "target_z", "level", "scale", "group"}


def feature_columns(df):
    return [c for c in df.columns if c not in FEATURES_EXCLUDE]


MARKET_FEATURES = ["skills_per_ad_change", "ads_change", "group_change"]


def add_market_features(sup, series, vacancies, skill_group, freq):
    """Add features from outside the series, known at the origin:
    skills_per_ad_change: change in the mean number of skills per IT ad, last year vs the year before (log ratio);
    ads_change: the same for the number of IT ads; group_change: the same for the share of the skill's own group
    (skills only). `skill_group` maps skill name -> group series name."""
    k = PERIODS_PER_YEAR[freq]
    u = vacancies[~vacancies.is_copy]
    m = pd.DataFrame({"spa": u.groupby("date").n_kept_skills.mean(), "ads": u.groupby("date").size()})
    if freq == "Q":
        m = m.groupby(m.index.to_period("Q").start_time).agg({"spa": "mean", "ads": "sum"})

    def yoy(v):
        lv = v.rolling(k).mean()
        with np.errstate(divide="ignore", invalid="ignore"):                    # a share of 0 has no ratio
            return np.log(lv / lv.shift(k)).replace([np.inf, -np.inf], np.nan)
    mk = pd.DataFrame({"skills_per_ad_change": yoy(m.spa), "ads_change": yoy(m.ads)})
    g = series[series.kind == "skill group"]
    if freq == "Q":
        g = (g.assign(period=g.period.dt.to_period("Q").dt.start_time)
             .groupby(["name", "period"], as_index=False)[["count", "total"]].sum())
    g = g.assign(y=g["count"] / g.total).pivot(index="period", columns="name", values="y")
    gc = yoy(g).rename_axis(index="origin", columns="group").stack().rename("group_change").reset_index()
    out = sup.merge(mk, left_on="origin", right_index=True, how="left")
    out["group"] = out.series_id.str.split("|").str[1].map(skill_group)
    return out.merge(gc, on=["origin", "group"], how="left").drop(columns="group")


def ml_forecasts(make_model, sup, freq, origins, features, month=12):
    """Fit a global model at each origin (on rows whose target period is not after the origin) and forecast the next
    calendar year. Returns a long table: series_id, origin, period, h, y_true, y_pred."""
    rows = []
    for o in origins:
        op = origin_period(o, freq, month)
        train = sup[sup.period <= op]
        test = sup[(sup.origin == op) & (sup.period.dt.year == o + 1)]
        model = make_model()
        model.fit(train[features], train.target_z)
        pred = np.clip(test.level + test.scale * model.predict(test[features]), 0, 100)
        rows.append(test[["series_id", "period", "h", "y_true"]].assign(origin=o, y_pred=pred.values))
    return pd.concat(rows, ignore_index=True)
