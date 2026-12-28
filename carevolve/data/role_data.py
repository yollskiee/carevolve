"""Load the vacancy x skill matrix the role model uses (Phase 7)."""
import numpy as np

from carevolve.data import store


def load_role_data():
    """Return (X, rows, features, roles).

    X        : CSR matrix, one row per vacancy (copies left out), one 0/1 column per student-enterable skill.
    rows     : vacancy key, date, year, split, occupation code, role name and label y (row i of X).
    features : one row per column of X (skill id, English label, type, group).
    roles    : role names in label order (roles[y] is the name of label y).
    """
    rows = store.table("role_vacancy").rename(columns={"row_index": "row"})
    features = store.table("skill_feature")
    X = store.vacancy_skills((len(rows), len(features)))
    assert X.shape == (len(rows), len(features)) and (rows.row.values == np.arange(len(rows))).all()
    roles = rows.drop_duplicates("y").set_index("y").role.sort_index().tolist()
    rows["split"] = rows["split"].astype(str)
    return X, rows, features, roles
