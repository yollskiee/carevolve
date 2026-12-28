"""Load the raw ADEM vacancy-skill files exactly as published (no cleaning here)."""
import pandas as pd

from carevolve.config import IT_PREFIX, RAW_DIR

COLUMNS = ["vacancy_id", "skill", "skill_uri", "positions", "month", "year",
           "canton", "occupation_code", "occupation_label", "nace_code", "nace_label"]


def raw_files():
    files = sorted(RAW_DIR.glob("luxembourg_skills_*.csv"))
    if not files:
        raise FileNotFoundError(f"No luxembourg_skills_*.csv files in {RAW_DIR}")
    return files


def load_raw(it_only: bool = False) -> pd.DataFrame:
    """Read all six files as text, then type the numeric columns. Adds a 'source_file' column."""
    parts = []
    for f in raw_files():
        df = pd.read_csv(f, dtype=str, keep_default_na=False)
        df["source_file"] = f.stem.replace("luxembourg_skills_", "")
        if it_only:
            df = df[df["occupation_code"].str.startswith(IT_PREFIX)]
        parts.append(df)
    df = pd.concat(parts, ignore_index=True)
    for c in ["positions", "month", "year"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    df["date"] = pd.to_datetime(dict(year=df["year"], month=df["month"], day=1))
    for c in ["skill", "skill_uri", "canton", "occupation_code", "occupation_label",
              "nace_code", "nace_label", "source_file"]:
        df[c] = df[c].astype("category")
    return df
