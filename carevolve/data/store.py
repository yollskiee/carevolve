"""Where the app's results come from: the data files (notebooks, tests) or PostgreSQL (the containers).

CAREVOLVE_DATA_SOURCE chooses: "files" (default) or "db". With "db" the connection comes from the usual PG* variables.
A database that cannot be reached is an error: the app never falls back to files without saying so.

Both sources return the same tables, so the engine does not know which one it reads (tests/test_datastore.py).
"""
import hashlib
import os
from contextlib import contextmanager

import joblib
import numpy as np
import pandas as pd
import scipy.sparse as sp

from carevolve.config import MODEL_DIR, PROCESSED_DIR
from carevolve.data.tables import TABLES


def source():
    value = os.environ.get("CAREVOLVE_DATA_SOURCE", "files")
    if value not in ("files", "db"):
        raise ValueError(f"CAREVOLVE_DATA_SOURCE must be 'files' or 'db', not {value!r}")
    return value


class Unavailable(RuntimeError):
    """The database cannot be reached (the app says so to the student instead of showing the traceback)."""


class OutOfDate(RuntimeError):
    """The data was published for other model files than the app holds: the app image must be rebuilt."""


MODEL_FILES = ("07_role_model.json", "07_specialisations.joblib")     # the models inside the app image


def model_hash():
    h = hashlib.sha256()
    for name in MODEL_FILES:
        h.update((MODEL_DIR / name).read_bytes())
    return h.hexdigest()


def models_match():
    """Whether the data in use belongs to these model files. The model reads skills by column position, so data
    published for another model would give wrong results without any error. Files are always one consistent set."""
    if source() == "files":
        return True
    try:
        return document("models")["sha256"] == model_hash()
    except KeyError:                       # published by a version that did not record its models
        return False


@contextmanager
def connect():
    import psycopg
    try:
        with psycopg.connect(connect_timeout=10) as conn:
            yield conn
    except psycopg.OperationalError as error:
        raise Unavailable("the database cannot be reached") from error


def _query(sql, params=None):
    with connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return [c.name for c in cur.description], cur.fetchall()


def version():
    """Which load the database holds (a new number after each publish); None when reading files."""
    if source() == "files":
        return None
    _, rows = _query("SELECT max(id) FROM dataset_version")
    return rows[0][0]


def table(name, columns=None):
    """One of the TABLES, rows in the order of the source file, with the source's column names and types."""
    spec = TABLES[name]
    columns = list(columns or spec.columns)
    if source() == "files":
        return spec.from_files(columns)
    select = ", ".join(f'"{spec.columns[c].db}"' for c in columns)
    _, rows = _query(f'SELECT {select} FROM "{name}" ORDER BY row_no')
    if not rows:
        raise RuntimeError(f"table {name} is empty: run the seed job (docker compose up)")
    df = pd.DataFrame(rows, columns=columns)
    missing = np.nan if spec.path.suffix == ".csv" else None      # how each file reader marks empty text
    for c in columns:
        dtype = spec.columns[c].dtype
        if dtype == "object":
            df[c] = pd.Series([missing if v is None else v for v in df[c]], dtype=object)
        else:
            df[c] = df[c].astype(dtype)
    return df


def vacancy_skills(shape):
    """The vacancy x skill matrix (CSR, 0/1)."""
    if source() == "files":
        return sp.load_npz(PROCESSED_DIR / "04_role_X.npz").tocsr().astype(np.float32)
    _, rows = _query("SELECT row_index, col FROM vacancy_skill ORDER BY row_index, col")
    r, c = np.array(rows, dtype=np.int64).T
    return sp.csr_matrix((np.ones(len(r), dtype=np.float32), (r, c)), shape=shape)


def document(name):
    """A small JSON document published by the seed job (database only; the file loaders read their own files)."""
    _, rows = _query("SELECT body FROM document WHERE name = %s", (name,))
    if not rows:
        raise KeyError(f"document {name} is not in the database: run the seed job")
    return rows[0][0]


def other_jobs():
    """The non-IT occupation lookup: {"table", "profiles", "idf", "period", "ads"}, or None if it was never built."""
    if source() == "files":
        path = MODEL_DIR / "08_other_jobs.joblib"
        return joblib.load(path) if path.exists() else None
    _, found = _query("SELECT body FROM document WHERE name = 'other_jobs'")
    if not found:
        return None
    meta = found[0][0]
    _, occupations = _query("SELECT rome_code, attributes FROM other_occupation ORDER BY row_no")
    table_ = pd.DataFrame([a for _, a in occupations], columns=meta["columns"])
    table_ = table_.astype(meta["dtypes"])
    for c in meta["nan_columns"]:                    # empty text is NaN in these columns, None in the others
        table_[c] = pd.Series([np.nan if v is None else v for v in table_[c]], dtype=object)
    _, idf = _query("SELECT idf FROM skill_idf ORDER BY col")
    row_of = {code: i for i, (code, _) in enumerate(occupations)}
    profiles = np.zeros((len(occupations), len(idf)))
    for code, col, share in _query("SELECT rome_code, col, share_pct FROM other_occupation_skill")[1]:
        profiles[row_of[code], col] = share
    return {"table": table_, "profiles": profiles, "idf": np.array([v for v, in idf]), "period": meta["period"],
            "ads": meta["ads"]}

