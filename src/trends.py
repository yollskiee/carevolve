"""Trend tests used in Phase 5 (RO1).

Mann-Kendall test: is there a monotonic (steadily up or steadily down) trend? It only looks at whether
each later value is higher or lower than each earlier one, so a single extreme year cannot create a trend.
Computed as Kendall's tau between time and value, which is the Mann-Kendall statistic.

Sen's slope (Theil-Sen): the median of the slopes between every pair of points, so it is also robust to
outliers. Reported in units per year (here: percentage points of share per year).

Benjamini-Hochberg: when hundreds of skills are tested at once, some would look significant by chance.
BH controls the false discovery rate (the expected share of false alarms among the 'significant' ones).
"""
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests


def mann_kendall_sen(x, y):
    """x: time (e.g. years), y: values. Returns tau, p-value, Sen's slope and its 95% interval."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    tau, p = stats.kendalltau(x, y)
    slope, intercept, lo, hi = stats.theilslopes(y, x, alpha=0.95)
    return {"tau": tau, "p": p, "sen_slope": slope, "slope_lo": lo, "slope_hi": hi}


def trend_table(wide: pd.DataFrame, alpha=0.05) -> pd.DataFrame:
    """wide: rows = years, columns = series. Tests every column; adds BH-adjusted p and a plain-words label."""
    rows = {c: mann_kendall_sen(wide.index, wide[c]) for c in wide.columns}
    t = pd.DataFrame(rows).T.astype(float)
    t["p_adj"] = multipletests(t.p.fillna(1), method="fdr_bh")[1] if len(t) > 1 else t.p
    t["trend"] = np.select([(t.p_adj < alpha) & (t.sen_slope > 0), (t.p_adj < alpha) & (t.sen_slope < 0)],
                           ["rising", "falling"], "no clear trend")
    return t
