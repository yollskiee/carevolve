"""The database tables the app reads: for each, the source file and how its columns map (db/migrations/001_schema.sql).

The key of `columns` is the name used in the code (as in the files); Column.db is the name in PostgreSQL.
"""
from dataclasses import dataclass

import pandas as pd

from carevolve.config import PROCESSED_DIR, TABLE_DIR


@dataclass(frozen=True)
class Column:
    db: str
    dtype: str


@dataclass(frozen=True)
class Table:
    path: object
    columns: dict
    sort: str = ""     # the file is read in this order (the row number stored in the database)
    index: str = ""    # the parquet file keeps this column as its index

    def from_files(self, columns):
        if self.path.suffix == ".csv":
            df = pd.read_csv(self.path, dtype={c: str for c, col in self.columns.items() if col.dtype == "object"})
        else:
            df = pd.read_parquet(self.path)
            if self.index:
                df = df.rename_axis(self.index).reset_index()
        if self.sort:
            df = df.sort_values(self.sort)
        df = df.reset_index(drop=True)[columns]
        return df.astype({c: self.columns[c].dtype for c in columns})


def _cols(**spec):
    """name="type" or name=("db_name", "type")."""
    return {k: Column(*v) if isinstance(v, tuple) else Column(k, v) for k, v in spec.items()}


O, I, N, F, B, D = "object", "int64", "Int64", "float64", "bool", "datetime64[ns]"

TABLES = {
    "role_vacancy": Table(PROCESSED_DIR / "04_role_rows.parquet", _cols(
        vac_key=O, date=D, year=N, split=O, occupation_code=O, role=O, row=("row_index", I), y=I), sort="row"),
    "skill_feature": Table(PROCESSED_DIR / "04_role_features.parquet", _cols(
        col=I, skill=O, label=O, skill_type=O, group=("skill_group", O), forecast_freq=O), sort="col"),
    "ad_specialisation": Table(PROCESSED_DIR / "07_ad_specialisations.parquet", _cols(
        vac_key=O, specialisation=I, specialisation_name=O)),
    "skill_role_push": Table(PROCESSED_DIR / "07_skill_role_shap.parquet", _cols(role=O, col=I, push_when_present=F)),
    "market_skill": Table(PROCESSED_DIR / "06_market_skill_gaps.parquet", _cols(**{
        "skill": O, "label": O, "skill_type": O, "group": ("skill_group", O), "show_to_students": B,
        "recent_share_%": ("recent_share_pct", F), "share_2015_17_%": ("share_2015_17_pct", F), "trend_in_mentions": O,
        "trend_in_ads": O, "trend_slope_mentions": F, "long_run_trend": O, "outlook_2027_%": ("outlook_2027_pct", F),
        "range_low_%": ("range_low_pct", F), "range_high_%": ("range_high_pct", F), "outlook_2027": O, "momentum": O,
        "momentum_source": O, "category": O}), index="skill"),
    "related_skill": Table(PROCESSED_DIR / "05_related_skills.parquet", _cols(
        skill=O, rank=I, related=O, npmi=F, co_ads=I, related_label=O, skill_label=O)),
    "specialisation": Table(TABLE_DIR / "07_specialisation_names.csv", _cols(**{
        "role": O, "group": ("group_no", I), "specialisation": O, "what sets it apart": ("what_sets_it_apart", O),
        "training ads": ("training_ads", I), "closest ESCO occupation": ("closest_esco_occupation", O),
        "ISCO": ("isco", O), "ESCO score": ("esco_score", F), "match": O,
        "bootstrap Jaccard (mean)": ("bootstrap_jaccard", F), "ESCO uri": ("esco_uri", O)})),
    "specialisation_outlook": Table(PROCESSED_DIR / "07_specialisation_outlook.parquet", _cols(**{
        "specialisation": O, "role": O, "freq": O, "share_2025_%": ("share_2025_pct", F),
        "share_2026_jan_jul_%": ("share_2026_jan_jul_pct", F), "outlook_2027_%": ("outlook_2027_pct", F),
        "range_low_%": ("range_low_pct", F), "range_high_%": ("range_high_pct", F), "direction_vs_2025": O,
        "trend_2015_2025": O, "method": O}), index="specialisation"),
    "specialisation_demand": Table(PROCESSED_DIR / "07_specialisation_demand.parquet", _cols(
        specialisation=O, period=D, ads=I, total=I)),
    "skill_month": Table(PROCESSED_DIR / "04_skill_month.parquet", _cols(skill=O, date=D, share=F)),
    "forecast_series": Table(PROCESSED_DIR / "06_series.parquet", _cols(name=O, kind=O, year="int32", y=F)),
}
