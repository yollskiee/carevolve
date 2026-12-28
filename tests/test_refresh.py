"""The data refresh: only the publisher's own files, checked before use; a change report; a quality gate."""
import hashlib
import io
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from carevolve.config import RAW_DIR
from carevolve.data.raw import COLUMNS
from carevolve.pipeline import refresh

HOST = "https://download.data.public.lu/resources/x/"


def resource(title="Luxembourg skill vacancy microdata 2025-2026", url=HOST + "a.csv", body=b"a"):
    return {"title": title, "url": url, "filesize": len(body),
            "checksum": {"type": "md5", "value": hashlib.md5(body).hexdigest()}}


class Catalogue(unittest.TestCase):
    def test_files_are_named_as_the_notebooks_expect(self):
        [s] = refresh.catalogue({"resources": [resource()]})
        self.assertEqual(s.name, "luxembourg_skills_2025-2026.csv")

    def test_other_hosts_and_plain_http_are_refused(self):
        for url in ("https://example.com/a.csv", "http://download.data.public.lu/a.csv",
                    "https://download.data.public.lu.example.com/a.csv", "file:///etc/passwd"):
            with self.subTest(url=url), self.assertRaises(refresh.RefreshError):
                refresh.catalogue({"resources": [resource(url=url)]})

    def test_a_title_without_years_is_refused(self):
        with self.assertRaises(refresh.RefreshError):
            refresh.catalogue({"resources": [resource(title="notes")]})

    def test_an_empty_catalogue_is_refused(self):
        with self.assertRaises(refresh.RefreshError):
            refresh.catalogue({"resources": []})


class Fetch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def source(self, body=b"good"):
        return refresh.catalogue({"resources": [resource(body=body)]})[0]

    def test_a_file_with_the_right_checksum_is_kept(self):
        path = refresh.fetch(self.source(), self.dir, lambda url: io.BytesIO(b"good"))
        self.assertEqual(path.read_bytes(), b"good")

    def test_a_wrong_checksum_keeps_nothing(self):
        with self.assertRaises(refresh.RefreshError):
            refresh.fetch(self.source(), self.dir, lambda url: io.BytesIO(b"evil"))
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_more_bytes_than_announced_are_refused(self):
        with self.assertRaises(refresh.RefreshError):
            refresh.fetch(self.source(), self.dir, lambda url: io.BytesIO(b"good" + b"x" * 10_000_000))
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_an_unchanged_file_is_not_downloaded_again(self):
        (self.dir / "luxembourg_skills_2025-2026.csv").write_bytes(b"good")

        def fail(url):
            raise AssertionError("downloaded")
        refresh.fetch(self.source(), self.dir, fail)


def ads(rows):
    """rows: (vacancy_id, skill, year, month, occupation_code)."""
    df = pd.DataFrame(rows, columns=["vacancy_id", "skill", "year", "month", "occupation_code"])
    return df


def two_years(new_skill_from=2026):
    rows = []
    for year in (2025, 2026):
        for month in range(1, 13):
            for i in range(10):
                v = f"{year}-{month}-{i}"
                rows.append((v, "Python", year, month, "M1805"))
                if year >= new_skill_from and i < 5:
                    rows.append((v, "agent orchestration", year, month, "M1805"))
    return ads(rows)


class Report(unittest.TestCase):
    def test_a_new_skill_and_the_biggest_rise_are_named(self):
        r = refresh.changes(two_years(), vocabulary={"Python"}, incomplete_months=0)
        self.assertEqual(r["period"], ("2025-01", "2026-12"))
        self.assertEqual(r["unknown_skills"], [("agent orchestration", 50.0)])
        self.assertEqual(r["rising"][0], ("agent orchestration", 0.0, 50.0))

    def test_the_newest_months_are_left_out(self):
        r = refresh.changes(two_years(), vocabulary={"Python"}, incomplete_months=3)
        self.assertEqual(r["period"][1], "2026-09")


class Folder(unittest.TestCase):
    def test_downloads_never_land_on_the_research_files(self):
        """The publisher revises history, so the CSVs the results were built from cannot be downloaded again."""
        self.assertNotEqual(refresh.DOWNLOADS.resolve(), RAW_DIR.resolve())
        self.assertNotIn(RAW_DIR.resolve(), refresh.DOWNLOADS.resolve().parents)


class Validate(unittest.TestCase):
    def test_good_data_has_no_problems(self):
        self.assertEqual(refresh.validate(two_years(), previous_end="2026-07"), [])

    def test_older_data_than_before_is_a_problem(self):
        self.assertIn("ends 2026-12", " ".join(refresh.validate(two_years(), previous_end="2027-03")))

    def test_a_missing_month_is_a_problem(self):
        df = two_years()
        df = df[~((df.year == 2025) & (df.month == 6))]
        self.assertIn("2025-06", " ".join(refresh.validate(df, previous_end="2026-07")))

    def test_a_sudden_drop_in_ads_is_a_problem(self):
        df = two_years()
        df = df[~((df.year == 2026) & (df.month == 3) & (df.vacancy_id > "2026-3-1"))]
        self.assertIn("2026-03", " ".join(refresh.validate(df, previous_end="2026-07")))

    def test_missing_columns_are_named(self):
        self.assertEqual(refresh.missing_columns(COLUMNS[:-1]), [COLUMNS[-1]])


class Gate(unittest.TestCase):
    NOW = {"test_top3_accuracy": 0.92, "test_macro_F1": 0.36}

    def test_equal_or_better_passes(self):
        self.assertEqual(refresh.gate(self.NOW, {"test_top3_accuracy": 0.93, "test_macro_F1": 0.36}), [])

    def test_a_drop_beyond_the_margin_fails_and_says_which(self):
        problems = refresh.gate(self.NOW, {"test_top3_accuracy": 0.93, "test_macro_F1": 0.30})
        self.assertEqual(len(problems), 1)
        self.assertIn("test_macro_F1", problems[0])

    def test_a_missing_measure_fails(self):
        self.assertTrue(refresh.gate(self.NOW, {"test_top3_accuracy": 0.93}))


if __name__ == "__main__":
    unittest.main()
