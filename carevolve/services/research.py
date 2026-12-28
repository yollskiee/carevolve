"""Tested results read from the saved model files and tables."""
import pandas as pd

from carevolve.data import store
from carevolve.services.text import join_words


def research_figures(models_dir):
    """Every test result the screens quote: from the database in the containers, else from the saved files."""
    if store.source() == "db":
        return store.document("research_figures")
    return figures_from_files(models_dir)


def figures_from_files(models_dir):
    """Tested results saved with the models (Phases 6-8), read for the About story so no figure is typed twice."""
    import json
    from pathlib import Path
    d = Path(models_dir)
    role = json.loads((d / "07_role_settings.json").read_text())
    fc = json.loads((d / "06_forecast_method.json").read_text())
    gap = json.loads((d / "08_gap_ranker.json").read_text())
    out = {"top3": float(role["test_top3_accuracy"]) * 100, "role_model": role["prototype_model"],
           "method": fc["method"], "range": fc["range"], "coverage": float(fc["test_coverage_pct"]),
           "gap_recall": float(gap["test_recall_at_10"]) * 100}
    out.update(forecast_test(d.parent / "reports" / "tables"))
    out.update(career_tests(d.parent / "reports" / "tables"))
    published = json.loads((d.parent / "data" / "reference" / "published_figures.json").read_text())
    out.update({k: v for k, v in published.items() if not k.startswith("_")})
    return out


def career_tests(tables_dir):
    """The two Phase 8 Step 3 results that are easy to confuse, read from the saved tables (17 Dec 2026):
    - the broad IT role (one of 7) in the top 3 for simulated students with 6-8 and with 9 or more skills
      (08_sensitivity_careers_by_skills.csv, the evidence for asking for 6 skills);
    - the specific career (one of 17) on test students given 30-70% of a real ad's skills: the same career as the
      whole ad inside the right role, and the exact career in the top 3 (08_specialisation_consistency.csv).
    Missing tables leave the values out (About then shows the role result only)."""
    from pathlib import Path
    t = Path(tables_dir)
    out = {}
    try:
        s = pd.read_csv(t / "08_sensitivity_careers_by_skills.csv").set_index("skills given")
        out["role_top3_by_skills"] = {g: float(s.loc[g, "true role in top 3 %"]) for g in ("6-8", "9 or more")}
    except (OSError, ValueError, KeyError):
        pass
    try:
        c = pd.read_csv(t / "08_specialisation_consistency.csv")
        c = c[c.split == "test"]
        same = c["same specialisation as the full ad % (split roles)"]
        top3 = c["exact career top-3 %"]
        out["career_same"] = (float(same.min()), float(same.max()))
        out["career_top3"] = (float(top3.min()), float(top3.max()))
        out["career_baseline"] = float(c["baseline: largest specialisation %"].iloc[0])
    except (OSError, ValueError, KeyError, IndexError):
        pass
    return out


def forecast_test(tables_dir):
    """How the forecast intervals were tested (Phase 6 Step 6), read from the saved tables: the number of test
    forecasts (06_range_coverage.csv, row 'all') and the years they were for (06_design.csv, the 'test' rows, e.g.
    'Jan 2026 - Jul 2026 (7)'). These are historical tests on held-out years, not observed 2027 values."""
    import re
    from pathlib import Path
    t = Path(tables_dir)
    out = {"coverage_forecasts": None, "coverage_years": "2024 to July 2026"}
    try:
        cov = pd.read_csv(t / "06_range_coverage.csv")
        out["coverage_forecasts"] = int(cov.loc[cov.origin_month == "all", "forecasts"].iloc[0])
        des = pd.read_csv(t / "06_design.csv")
        months = des.loc[des.stage.str.startswith("test"), "forecast months"].tolist()
        spans = [re.match(r"(\w+) (\d{4}) - (\w+) (\d{4})", m).groups() for m in months]
        full = [s[1] for s in spans if s[0] == "Jan" and s[2] == "Dec"]
        part = [s for s in spans if not (s[0] == "Jan" and s[2] == "Dec")]
        names = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April", "May": "May", "Jun": "June",
                 "Jul": "July", "Aug": "August", "Sep": "September", "Oct": "October", "Nov": "November", "Dec": "December"}
        words = full + [f"{names[s[0]]} to {names[s[2]]} {s[3]}" for s in part]
        out["coverage_years"] = join_words(words)
    except (OSError, ValueError, KeyError, IndexError, AttributeError):
        pass                      # the tables are not there: the app still opens, with the general wording
    return out
