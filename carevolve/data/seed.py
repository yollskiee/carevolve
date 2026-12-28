"""Create the tables and publish the data files into PostgreSQL (the `seed` service in compose.yaml).

Safe to run again: migrations are applied once, and data that has not changed is not reloaded. A reload replaces
everything in one transaction, so the app never sees half of a new dataset.

    python -m carevolve.data.seed        # connection from the PG* variables; APP_DB_PASSWORD for the read-only user
"""
import hashlib
import json
import logging
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import scipy.sparse as sp
from psycopg import sql
from psycopg.types.json import Jsonb

from carevolve.config import MODEL_DIR, PROCESSED_DIR, ROOT
from carevolve.data.esco import ROME_OCC_FILE, cached_isco_titles
from carevolve.data.store import MODEL_FILES, connect, model_hash
from carevolve.data.tables import TABLES
from carevolve.services.research import figures_from_files

log = logging.getLogger("carevolve.seed")
APP_ROLE = "carevolve_app"
MIGRATIONS = ROOT / "db" / "migrations"
MATRIX = PROCESSED_DIR / "04_role_X.npz"
OTHER = MODEL_DIR / "08_other_jobs.joblib"
JSON_FILES = {"gap_ranker": MODEL_DIR / "08_gap_ranker.json"}


def migrate(conn):
    """Apply the SQL files not yet applied, in name order."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migration (name text PRIMARY KEY, applied_at timestamptz DEFAULT now())")
    done = {name for name, in conn.execute("SELECT name FROM schema_migration")}
    for path in sorted(MIGRATIONS.glob("*.sql")):
        if path.name not in done:
            conn.execute(path.read_text(encoding="utf-8"))
            conn.execute("INSERT INTO schema_migration (name) VALUES (%s)", (path.name,))
            log.info("applied %s", path.name)


def grant_app_role(conn, password):
    """The web app's user: may read the tables and nothing else."""
    role = sql.Identifier(APP_ROLE)
    exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (APP_ROLE,)).fetchone()
    verb = sql.SQL("ALTER" if exists else "CREATE")
    conn.execute(sql.SQL("{} ROLE {} LOGIN PASSWORD {}").format(verb, role, sql.Literal(password)))
    conn.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role))
    conn.execute(sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA public TO {}").format(role))


def inputs():
    """Everything a load depends on: the source files, and the code and migrations that shape the rows."""
    package = ROOT / "carevolve"
    code = {Path(__file__), package / "data" / "tables.py", package / "services" / "research.py",
            package / "data" / "esco.py", package / "data" / "store.py", *MIGRATIONS.glob("*.sql")}
    data = ({t.path for t in TABLES.values()} | {MATRIX, ROME_OCC_FILE, *JSON_FILES.values()}
            | {MODEL_DIR / name for name in MODEL_FILES}
            | set((ROOT / "data" / "reference").glob("*.json")) | set(MODEL_DIR.glob("*.json"))
            | set((ROOT / "reports" / "tables").glob("0[68]_*.csv")))
    if OTHER.exists():                                          # the non-IT lookup is optional
        data.add(OTHER)
    return sorted(code | data)


def checksum():
    h = hashlib.sha256()
    for f in inputs():
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def _plain(value):
    """A pandas or NumPy value as psycopg takes it (missing values become NULL)."""
    if value is None or value is pd.NA or (isinstance(value, float) and np.isnan(value)):
        return None
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    return value.item() if isinstance(value, np.generic) else value


def copy_rows(cur, table, columns, rows):
    stmt = sql.SQL("COPY {} ({}) FROM STDIN").format(sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, columns)))
    with cur.copy(stmt) as copy:
        for row in rows:
            copy.write_row([_plain(v) for v in row])


def publish(cur):
    """Replace all data. The caller holds the transaction."""
    names = ["vacancy_skill", "other_occupation_skill", "skill_idf", "other_occupation", "document", "skill_role_push",
             *[t for t in TABLES if t != "skill_role_push"]]
    cur.execute(sql.SQL("TRUNCATE {}").format(sql.SQL(", ").join(map(sql.Identifier, names))))
    frames = {name: spec.from_files(list(spec.columns)) for name, spec in TABLES.items()}
    order = ["role_vacancy", "skill_feature", *[t for t in TABLES if t not in ("role_vacancy", "skill_feature")]]
    for name in order:                                        # parents of the foreign keys first
        df = frames[name]
        columns = ["row_no", *[c.db for c in TABLES[name].columns.values()]]
        copy_rows(cur, name, columns, ([i, *row] for i, row in enumerate(df.itertuples(index=False, name=None))))
        log.info("%s: %d rows", name, len(df))

    X = sp.load_npz(MATRIX).tocoo()
    keep = X.data != 0
    copy_rows(cur, "vacancy_skill", ["row_index", "col"], zip(X.row[keep], X.col[keep]))
    log.info("vacancy_skill: %d rows", int(keep.sum()))

    documents = {"isco_titles": cached_isco_titles(), "research_figures": figures_from_files(MODEL_DIR),
                 "models": {"sha256": model_hash()},
                 **{name: json.loads(path.read_text(encoding="utf-8")) for name, path in JSON_FILES.items()}}
    if OTHER.exists():
        documents["other_jobs"] = publish_other_jobs(cur, joblib.load(OTHER))
    for name, body in documents.items():
        cur.execute("INSERT INTO document (name, body) VALUES (%s, %s)", (name, Jsonb(body)))


def publish_other_jobs(cur, lookup):
    """The non-IT lookup as rows; returns the document that describes it."""
    table = lookup["table"]
    codes = table.rome_code.tolist()
    records = json.loads(table.to_json(orient="records", double_precision=15))
    copy_rows(cur, "other_occupation", ["row_no", "rome_code", "attributes"],
              ((i, code, Jsonb(rec)) for i, (code, rec) in enumerate(zip(codes, records))))
    copy_rows(cur, "skill_idf", ["col", "idf"], enumerate(lookup["idf"]))
    rows, cols = np.nonzero(lookup["profiles"])
    copy_rows(cur, "other_occupation_skill", ["rome_code", "col", "share_pct"],
              ((codes[r], c, lookup["profiles"][r, c]) for r, c in zip(rows, cols)))
    return {"period": lookup["period"], "ads": int(lookup["ads"]), "columns": list(table.columns),
            "nan_columns": [c for c in table.columns if any(isinstance(v, float) and np.isnan(v) for v in table[c])
                            and table[c].dtype == object],
            "dtypes": {c: str(t) for c, t in table.dtypes.items()}}


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    password = os.environ.get("APP_DB_PASSWORD")
    if not password:
        raise SystemExit("APP_DB_PASSWORD is not set")
    digest = checksum()
    with connect() as conn:                                    # one transaction: all or nothing
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('carevolve.seed'))")
        migrate(conn)
        grant_app_role(conn, password)
        last = conn.execute("SELECT checksum FROM dataset_version ORDER BY id DESC LIMIT 1").fetchone()
        if last and last[0] == digest:
            log.info("data unchanged, nothing to load")
            return
        with conn.cursor() as cur:
            publish(cur)
            cur.execute("INSERT INTO dataset_version (period_start, period_end, vacancies, checksum) "
                        "SELECT min(date), max(date), count(*), %s FROM role_vacancy", (digest,))
        log.info("published %s", digest[:12])


if __name__ == "__main__":
    main()
