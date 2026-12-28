"""The data source: files and PostgreSQL must give the engine the same data, and a broken database must not be hidden.

The equivalence tests need a seeded database: set CAREVOLVE_TEST_DB=1 and the PG* variables (tests/db_tests.sh).
"""
import json
import os
import unittest
import warnings
from unittest import mock

import numpy as np
import pandas as pd

from carevolve.config import MODEL_DIR, ROOT
from carevolve.data import store
from carevolve.data.assets import load_app_assets
from carevolve.data.role_data import load_role_data
from carevolve.data.tables import TABLES
from carevolve.services.research import research_figures

HAS_DB = os.environ.get("CAREVOLVE_TEST_DB") == "1"


def source(name):
    return mock.patch.dict(os.environ, {"CAREVOLVE_DATA_SOURCE": name})


class SourceChoice(unittest.TestCase):
    def test_files_is_the_default(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(store.source(), "files")

    def test_unknown_source_is_refused(self):
        with source("database"), self.assertRaises(ValueError):
            store.source()

    def test_unreachable_database_is_an_error_not_a_fallback(self):
        with mock.patch.dict(os.environ, {"CAREVOLVE_DATA_SOURCE": "db", "PGHOST": "127.0.0.1", "PGPORT": "1",
                                          "PGPASSWORD": "x"}):
            with self.assertRaises(Exception):
                store.table("skill_feature")


class PublishedFigures(unittest.TestCase):
    def test_every_quoted_result_has_a_value(self):
        fig = research_figures(MODEL_DIR)
        self.assertEqual(
            (fig["popular_skills_recall"], fig["gap_recall_right_career"], fig["other_jobs_top3"],
             fig["other_jobs_baseline"], fig["ai_ads_outside_it"], fig["data_ads_outside_it"]),
            (28, 40, "33-48", 19, 52, 75))


    def test_the_notebooks_report_the_same_numbers(self):
        published = json.loads((ROOT / "data" / "reference" / "published_figures.json").read_text())
        fig = {k: v for k, v in published.items() if not k.startswith("_")}
        for notebook, sentences in published["_reported_in"].items():
            text = notebook_text(ROOT / "notebooks" / f"{notebook}.ipynb")
            for sentence in sentences:
                with self.subTest(notebook=notebook, sentence=sentence):
                    self.assertIn(sentence.format(**fig), text)
        low, high = fig["other_jobs_top3"].split("-")
        self.assertIn(f"top 3 {low}/39/{high}%", notebook_text(ROOT / "notebooks" / "08_recommender.ipynb"))


def notebook_text(path):
    """What a saved notebook says: its written cells and printed results."""
    parts = []
    for cell in json.loads(path.read_text(encoding="utf-8"))["cells"]:
        if cell["cell_type"] == "markdown":
            parts.append("".join(cell["source"]))
        for out in cell.get("outputs", []):
            data = out.get("data", {})
            parts += ["".join(out.get("text", "")), "".join(data.get("text/markdown", "")),
                      "".join(data.get("text/plain", ""))]
    return "\n".join(parts)


@unittest.skipUnless(HAS_DB, "no database: see tests/db_tests.sh")
class DatabaseMatchesFiles(unittest.TestCase):
    def test_the_data_has_a_version_and_the_files_have_none(self):
        with source("db"):
            self.assertGreaterEqual(store.version(), 1)
            self.assertTrue(store.models_match())
        with source("files"):
            self.assertIsNone(store.version())

    def setUp(self):
        catch = warnings.catch_warnings()
        catch.__enter__()
        self.addCleanup(catch.__exit__, None, None, None)
        warnings.filterwarnings("error", "Mismatched null-like", FutureWarning)    # None is not NaN here

    def test_every_table(self):
        for name, spec in TABLES.items():
            with self.subTest(table=name):
                with source("files"):
                    files = store.table(name)
                with source("db"):
                    db = store.table(name)
                pd.testing.assert_frame_equal(db, files, check_exact=True)

    def test_role_data(self):
        with source("files"):
            X, rows, features, roles = load_role_data()
        with source("db"):
            X2, rows2, features2, roles2 = load_role_data()
        self.assertEqual(roles2, roles)
        self.assertEqual((X != X2).nnz, 0)
        pd.testing.assert_frame_equal(rows2, rows)
        pd.testing.assert_frame_equal(features2, features)

    def test_app_assets(self):
        with source("files"):
            a, figures = load_app_assets(), research_figures(MODEL_DIR)
        with source("db"):
            b, figures2 = load_app_assets(), research_figures(MODEL_DIR)
        self.assertEqual(a.keys(), b.keys())
        self.assertEqual(figures2, {k: list(v) if isinstance(v, tuple) else v for k, v in figures.items()})
        for key, value in a.items():
            with self.subTest(asset=key):
                same(self, value, b[key])


def same(test, x, y):
    if isinstance(x, pd.DataFrame):
        pd.testing.assert_frame_equal(y, x)
    elif isinstance(x, pd.Series):
        pd.testing.assert_series_equal(y, x)
    elif isinstance(x, np.ndarray):
        np.testing.assert_array_equal(y, x)
    elif isinstance(x, dict):
        test.assertEqual(x.keys(), y.keys())
        for k in x:
            same(test, x[k], y[k])
    elif isinstance(x, (str, int, float, bool, type(None), list, tuple, set)):
        test.assertEqual(y, x)
    else:
        test.assertIs(type(y), type(x))       # model objects: loaded from the same files


if __name__ == "__main__":
    unittest.main()
