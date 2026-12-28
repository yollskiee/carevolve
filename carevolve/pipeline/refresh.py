"""Check the publisher for new job ads and say what changed. It never changes the app's data or models.

    python -m carevolve.pipeline.refresh check                 # download, verify, validate, write a change report
    python -m carevolve.pipeline.refresh gate path/to/models   # may retrained models replace the current ones?

Retraining stays a deliberate step (notebooks 04-08): their study window and test years are fixed research choices.
"""
import argparse
import hashlib
import json
import logging
import re
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

from carevolve.config import DATA_END, IT_PREFIX, MODEL_DIR, PROCESSED_DIR, ROOT
from carevolve.data.raw import COLUMNS
from carevolve.pipeline.prep import add_vacancy_key

DATASET_API = "https://data.public.lu/api/1/datasets/skills-required-in-adem-job-vacancies/"
ALLOWED_HOST = "download.data.public.lu"
INCOMPLETE_MONTHS = 3          # the newest months are still being registered (config.py, DATA_END)
MEASURES = ("test_top3_accuracy", "test_macro_F1")
MARGIN = 0.01                  # a retrained model may be at most this much worse on each measure
DOWNLOADS = ROOT / "data" / "refresh"   # never the research files (config.RAW_DIR)
log = logging.getLogger("carevolve.refresh")


class RefreshError(Exception):
    """The new data cannot be trusted or used."""


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    md5: str
    size: int


def catalogue(dataset):
    """The files to download, from the portal's description of the dataset."""
    out = []
    for r in dataset.get("resources", []):
        url = urlsplit(r.get("url", ""))
        if url.scheme != "https" or url.hostname != ALLOWED_HOST:
            raise RefreshError(f"refused address: {r.get('url')!r}")
        years = re.search(r"\b(\d{4}-\d{4})\b", r.get("title", ""))
        checksum = r.get("checksum") or {}
        if not years or checksum.get("type") != "md5" or not r.get("filesize"):
            raise RefreshError(f"unexpected file description: {r.get('title')!r}")
        out.append(Source(f"luxembourg_skills_{years.group(1)}.csv", r["url"], checksum["value"], int(r["filesize"])))
    if not out:
        raise RefreshError("the dataset lists no files")
    return out


def _md5(path):
    h = hashlib.md5(usedforsecurity=False)           # the portal publishes MD5: this detects a damaged or partial download, not an attacker
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(source, folder, opener=None):
    """Download one file unless it is already there unchanged; keep it only if size and checksum match."""
    opener = opener or (lambda url: urllib.request.urlopen(url, timeout=120))
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / source.name
    if path.exists() and _md5(path) == source.md5:
        return path
    part = path.with_suffix(".part")
    try:
        received = 0
        with opener(source.url) as response, open(part, "wb") as f:
            for block in iter(lambda: response.read(1 << 20), b""):
                received += len(block)
                if received > source.size:
                    raise RefreshError(f"{source.name}: larger than announced")
                f.write(block)
        if _md5(part) != source.md5:
            raise RefreshError(f"{source.name}: checksum does not match")
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)
    return path


def missing_columns(columns):
    return [c for c in COLUMNS if c not in columns]


def load_it_ads(paths):
    """IT job ads (one row per ad and skill) from the downloaded files, read in pieces to save memory."""
    parts = []
    for path in paths:
        absent = missing_columns(pd.read_csv(path, nrows=0).columns)
        if absent:
            raise RefreshError(f"{path.name}: missing columns {absent}")
        for chunk in pd.read_csv(path, usecols=["vacancy_id", "skill", "year", "month", "occupation_code"],
                                 dtype=str, keep_default_na=False, chunksize=200_000):
            parts.append(chunk[chunk.occupation_code.str.startswith(IT_PREFIX)])
    df = pd.concat(parts, ignore_index=True)
    return df.astype({"year": int, "month": int})


def _months(df):
    return pd.PeriodIndex.from_fields(year=df.year.to_numpy(), month=df.month.to_numpy(), freq="M")


def _with_key(df, month):
    """ADEM reuses vacancy_id for unrelated vacancies, so an ad is id + month + occupation (as in pipeline/prep.py)."""
    return add_vacancy_key(df.assign(date=month.to_timestamp()))


def validate(df, previous_end, incomplete_months=INCOMPLETE_MONTHS):
    """Reasons not to use this data (an empty list means it looks usable)."""
    if df.empty:
        return ["there are no IT job ads"]
    month = _months(df)
    ads = _with_key(df, month).assign(m=month).drop_duplicates("vac_key").groupby("m").size()
    problems = []
    if month.max() < pd.Period(previous_end, "M"):
        problems.append(f"the data ends {month.max()}, before the data in use ({previous_end})")
    gaps = pd.period_range(month.min(), month.max(), freq="M").difference(ads.index)
    if len(gaps):
        problems.append("months with no ads: " + ", ".join(map(str, gaps)))
    for m, n in ads[ads.index <= month.max() - incomplete_months].items():
        before = ads.get(m - 12)
        if before and n < before * 0.5:
            problems.append(f"{m} has {n} ads, less than half of the {before} a year earlier")
    return problems


def changes(df, vocabulary, incomplete_months=INCOMPLETE_MONTHS, minimum_share=1.0, top=15):
    """The newest 12 full months against the 12 before: unknown skills and the biggest rises (share of IT ads, %)."""
    month = _months(df)
    end = month.max() - incomplete_months
    df = _with_key(df, month).assign(m=month)[month <= end]

    def shares(last):
        part = df[(df.m > last - 12) & (df.m <= last)]
        total = part.vac_key.nunique()
        return 100 * part.drop_duplicates(["vac_key", "skill"]).skill.value_counts() / max(total, 1)

    now, before = shares(end), shares(end - 12)
    rise = (now - before.reindex(now.index, fill_value=0.0)).sort_values(ascending=False, kind="stable")
    rising = [(s, round(float(before.get(s, 0.0)), 1), round(float(now[s]), 1)) for s, d in rise.head(top).items() if d > 0]
    unknown = [(s, round(float(v), 1)) for s, v in now.items() if v >= minimum_share and s not in vocabulary]
    return {"period": (str(df.m.min()), str(end)), "rising": rising, "unknown_skills": unknown[:top]}


def gate(current, candidate, margin=MARGIN):
    """Why the candidate model may not replace the current one (an empty list means it may)."""
    problems = []
    for name in MEASURES:
        if name not in candidate or name not in current:
            problems.append(f"{name} is not recorded")
        elif candidate[name] < current[name] - margin:
            problems.append(f"{name} fell from {current[name]:.3f} to {candidate[name]:.3f}")
    return problems


def known_skills():
    """Every skill seen when the current data was prepared, whether kept or removed on purpose (too broad, too rare)."""
    return set(pd.read_parquet(PROCESSED_DIR / "04_skill_vocab.parquet", columns=["skill"]).skill)


def report_text(result, problems):
    start, end = result["period"]
    lines = ["# Data refresh report", "", f"IT job ads, {start} to {end} (the newest {INCOMPLETE_MONTHS} months are left out).",
             f"The app's data ends {DATA_END[:7]}.", "", "## Checks", ""]
    lines += [f"- PROBLEM: {p}" for p in problems] or ["- No problems found."]
    lines += ["", "## Biggest rises: last 12 months against the 12 before", "", "| Skill | Before % | Now % |", "|---|---|---|"]
    lines += [f"| {s} | {a} | {b} |" for s, a, b in result["rising"]]
    lines += ["", "## New skill names in at least 1% of ads (not there when the data was prepared)", "", "| Skill | Share % |", "|---|---|"]
    lines += [f"| {s} | {v} |" for s, v in result["unknown_skills"]] or ["| none | |"]
    lines += ["", "A person decides what this means: a skill here may be a new role, a new name or general wording."]
    return "\n".join(lines) + "\n"


def check(folder, out):
    with urllib.request.urlopen(DATASET_API, timeout=60) as response:
        sources = catalogue(json.load(response))
    paths = []
    for s in sources:
        log.info("%s (%.0f MB)", s.name, s.size / 1e6)
        paths.append(fetch(s, folder))
    df = load_it_ads(sorted(paths))
    problems = validate(df, previous_end=DATA_END[:7])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report_text(changes(df, known_skills()), problems), encoding="utf-8")
    log.info("report written to %s", out)
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("check")
    c.add_argument("--folder", type=Path, default=DOWNLOADS)
    c.add_argument("--report", type=Path, default=ROOT / "reports" / "refresh.md")
    g = commands.add_parser("gate")
    g.add_argument("candidate_models", type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        if args.command == "check":
            problems = check(args.folder, args.report)
        else:
            read = lambda d: json.loads((d / "07_role_settings.json").read_text())  # noqa: E731
            problems = gate(read(MODEL_DIR), read(args.candidate_models))
    except (RefreshError, OSError) as error:
        log.error("%s", error)
        return 2
    for p in problems:
        log.error("%s", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
