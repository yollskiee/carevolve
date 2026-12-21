"""Phase 7 helpers: load the vacancy x skill table and score role predictions.

Used by notebooks/07_role_model.ipynb and later by the recommender (Phase 8) and the app (Phase 9).
"""
import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, log_loss

from .config import PROCESSED_DIR

SPLITS = ("train", "valid", "test")


def load_role_data():
    """Return (X, rows, features, roles).

    X        : CSR matrix, one row per vacancy (copies left out), one 0/1 column per student-enterable skill.
    rows     : vacancy key, date, year, split, occupation code, role name and label y (row i of X).
    features : one row per column of X (skill id, English label, type, group).
    roles    : role names in label order (roles[y] is the name of label y).
    """
    X = sp.load_npz(PROCESSED_DIR / "04_role_X.npz").tocsr().astype(np.float32)
    rows = pd.read_parquet(PROCESSED_DIR / "04_role_rows.parquet").sort_values("row").reset_index(drop=True)
    features = pd.read_parquet(PROCESSED_DIR / "04_role_features.parquet").sort_values("col").reset_index(drop=True)
    assert X.shape == (len(rows), len(features)) and (rows.row.values == np.arange(len(rows))).all()
    roles = rows.drop_duplicates("y").set_index("y").role.sort_index().tolist()
    rows["split"] = rows["split"].astype(str)
    return X, rows, features, roles


def split_index(rows, split):
    """Positions (row numbers of X) of one split: 'train', 'valid' or 'test'."""
    return np.flatnonzero(rows["split"].values == split)


def top_k_accuracy(y, proba, k=3):
    """Share of vacancies whose true role is among the k highest-scored roles."""
    top = np.argsort(-proba, axis=1)[:, :k]
    return float((top == np.asarray(y)[:, None]).any(axis=1).mean())


def scores(y, proba, name=None):
    """Main metrics for one set of role scores (n x 7). proba need not sum to 1 unless log loss is wanted."""
    y = np.asarray(y)
    pred = proba.argmax(axis=1)
    out = {
        "macro F1": f1_score(y, pred, average="macro", labels=np.arange(proba.shape[1]), zero_division=0),
        "top-3 accuracy": top_k_accuracy(y, proba, 3),
        "accuracy": accuracy_score(y, pred),
        "balanced accuracy": balanced_accuracy_score(y, pred),
    }
    if np.allclose(proba.sum(axis=1), 1, atol=1e-3) and (proba >= 0).all():
        p = np.clip(np.asarray(proba, dtype=float), 1e-7, 1)
        out["log loss"] = log_loss(y, p / p.sum(axis=1, keepdims=True), labels=np.arange(proba.shape[1]))
    else:
        out["log loss"] = np.nan
    return pd.Series(out, name=name)


def class_weights(y, n_classes):
    """'Balanced' weights: each role counts equally in training, whatever its size."""
    counts = np.bincount(y, minlength=n_classes)
    w = len(y) / (n_classes * np.maximum(counts, 1))
    return w[y]


MODELS = ("Logistic regression", "Random Forest", "XGBoost", "LightGBM")


def make_model(name, params, y_train, seed=42):
    """Build one role model from its settings. Returns (model, fit keyword arguments).

    params['class_weights'] is 'none' or 'balanced' (each role counts equally in training).
    Logistic regression may also be scaled (params['scaled']); the tree models never are.
    """
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    bal = params.get("class_weights") == "balanced"
    k = int(np.max(y_train)) + 1
    if name == "Logistic regression":
        lr = LogisticRegression(C=params["C"], class_weight="balanced" if bal else None, max_iter=5000)
        return (make_pipeline(StandardScaler(with_mean=False), lr) if params.get("scaled") else lr), {}
    if name == "Random Forest":
        return RandomForestClassifier(n_estimators=500, max_features=params["max_features"],
                                      min_samples_leaf=params["min_samples_leaf"],
                                      class_weight="balanced_subsample" if bal else None,
                                      n_jobs=-1, random_state=seed), {}
    if name == "XGBoost":
        import xgboost as xgb
        m = xgb.XGBClassifier(n_estimators=params["n_estimators"], max_depth=params["max_depth"], learning_rate=0.05,
                              subsample=0.8, colsample_bytree=0.5, tree_method="hist", n_jobs=-1, random_state=seed)
        return m, ({"sample_weight": class_weights(y_train, k)} if bal else {})
    if name == "LightGBM":
        import lightgbm as lgb
        return lgb.LGBMClassifier(n_estimators=params["n_estimators"], num_leaves=params["num_leaves"],
                                  min_child_samples=10, learning_rate=0.05, subsample=0.8, subsample_freq=1,
                                  colsample_bytree=0.5, class_weight="balanced" if bal else None,
                                  random_state=seed, verbose=-1, n_jobs=-1), {}
    raise ValueError(name)


def apply_temperature(proba, t):
    """Soften (t > 1) or sharpen (t < 1) probabilities: p ** (1/t), renormalised."""
    p = np.clip(np.asarray(proba, dtype=float), 1e-9, 1) ** (1.0 / t)
    return p / p.sum(axis=1, keepdims=True)


def fit_temperature(y, proba):
    """The temperature that minimises log loss on (y, proba)."""
    from scipy.optimize import minimize_scalar
    k = proba.shape[1]
    f = lambda lt: log_loss(y, apply_temperature(proba, np.exp(lt)), labels=np.arange(k))
    return float(np.exp(minimize_scalar(f, bounds=(-3, 3), method="bounded").x))


def shap_values(model, X, chunk=4000):
    """Exact TreeSHAP values of an XGBoost role model: array (ads, roles, skills + 1); the last column is the base value.

    Values are in log-odds: for each ad and role, base + sum of skill values = the model's raw score for that role.
    """
    import xgboost as xgb
    booster = model.get_booster()
    parts = [booster.predict(xgb.DMatrix(X[i:i + chunk]), pred_contribs=True) for i in range(0, X.shape[0], chunk)]
    return np.concatenate(parts, axis=0)


def suggest(model, skill_cols, roles, labels, k=3, n_reasons=3):
    """Top-k roles for one person's skills, with probabilities and the skills that support each role most.

    skill_cols : column numbers (see models/07_role_model_features.csv) of the skills the person has.
    labels     : English label of every column.
    """
    x = sp.csr_matrix((np.ones(len(skill_cols), dtype=np.float32), (np.zeros(len(skill_cols), int), np.asarray(skill_cols, int))),
                      shape=(1, len(labels)))
    proba = model.predict_proba(x)[0]
    contrib = shap_values(model, x)[0]
    out = []
    for r in np.argsort(-proba)[:k]:
        c = contrib[r, :-1][list(skill_cols)]
        order = np.argsort(-c)
        reasons = [labels[skill_cols[i]] for i in order[:n_reasons] if c[i] > 0]
        out.append({"role": roles[r], "probability %": round(float(proba[r]) * 100, 1), "skills supporting it": ", ".join(reasons) or "-",
                    "reasons": reasons})
    return pd.DataFrame(out)


SPEC_TYPES = ("technical", "business & domain")  # skills used to find specialisations (soft skills and languages are not)


def spec_columns(features):
    """Column numbers of X used for specialisations."""
    return np.flatnonzero(features.skill_type.isin(SPEC_TYPES).values)


def _spec_parts(spec, X_spec):
    """Unit-length TF-IDF rows, similarity to the first-level centres, and the final column of each first-level group."""
    from sklearn.preprocessing import normalize
    z = normalize(spec["tfidf"].transform(X_spec))
    s_top = np.asarray(z @ normalize(spec["centres"]).T)
    sub = spec.get("sub", {})
    first, col = [], 0
    for p in range(len(spec["centres"])):
        first.append(col)
        col += len(sub[p]) if p in sub else 1
    return z, s_top, sub, np.array(first)


def spec_similarity(spec, X_spec):
    """Cosine similarity of ads (rows of X restricted to spec_columns) to each specialisation of one role.

    spec : {'tfidf': fitted TfidfTransformer, 'centres': array (groups, skills), 'names': [...],
            optional 'sub': {group: array (sub-groups, skills)}} or None (role not split).
    A group listed in 'sub' is replaced by its sub-groups (two levels, Phase 7 Step 6), so the columns follow the
    final numbering; a sub-group's column holds the similarity to the sub-group centre.
    Returns an array (ads, final groups); rows with no specialisation skill are all zero.
    """
    from sklearn.preprocessing import normalize
    z, s_top, sub, _ = _spec_parts(spec, X_spec)
    cols = [np.asarray(z @ normalize(sub[p]).T) if p in sub else s_top[:, [p]] for p in range(s_top.shape[1])]
    return np.hstack(cols)


def assign_specialisation(spec, X_spec):
    """Final group number of each ad within its role (-1 = no technical or business skill, so no specialisation).

    Two levels: the closest first-level group; if that group has sub-groups, the closest sub-group inside it.
    """
    from sklearn.preprocessing import normalize
    z, s_top, sub, first = _spec_parts(spec, X_spec)
    top = s_top.argmax(axis=1)
    g = first[top]
    for p, centres in sub.items():
        m = top == p
        if m.any():
            g[m] += np.asarray(z[m] @ normalize(centres).T).argmax(axis=1)
    g[s_top.max(axis=1) <= 0] = -1
    return g
