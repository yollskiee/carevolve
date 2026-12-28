"""Data preparation helpers shared by Phase 4 and later phases."""
import pandas as pd

from carevolve.config import TRAIN_END_YEAR, VALID_YEAR


def add_vacancy_key(df: pd.DataFrame) -> pd.DataFrame:
    """ADEM reuses vacancy_id for unrelated vacancies, so a vacancy = id + month + occupation."""
    df["vac_key"] = (df["vacancy_id"].astype(str) + "|" + df["date"].dt.strftime("%Y-%m")
                     + "|" + df["occupation_code"].astype(str))
    return df


def apply_vocab(rows: pd.DataFrame, vocab: pd.DataFrame) -> pd.DataFrame:
    """Keep only kept skills, renamed to their merged name; one row per vacancy and skill.
    rows needs columns vac_key and skill; vocab is 04_skill_vocab (skill -> kept_as, status)."""
    keep = vocab.loc[vocab.status.isin(["kept", "merged"]), ["skill", "kept_as"]]
    out = rows.assign(skill=rows.skill.astype(str)).merge(keep, on="skill", how="inner")
    out = out.drop(columns="skill").rename(columns={"kept_as": "skill"})
    return out.drop_duplicates(["vac_key", "skill"]).reset_index(drop=True)


def split_of(year) -> pd.Series:
    """Label each year as train / valid / test (see config.py)."""
    year = pd.Series(year)
    return pd.Series(pd.Categorical(
        ["train" if y <= TRAIN_END_YEAR else "valid" if y == VALID_YEAR else "test" for y in year],
        categories=["train", "valid", "test"]), index=year.index)
