"""Skill shares per career, implied skills and the gap score (Phase 8)."""
import numpy as np
import pandas as pd

from carevolve.config import ROLE_NAMES
from carevolve.domain import roles as rl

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
