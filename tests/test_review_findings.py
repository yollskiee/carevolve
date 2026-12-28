"""Problems found by the branch review (27 Dec 2026), each pinned by a test."""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import streamlit as st
from streamlit.testing.v1 import AppTest

from carevolve.config import ROOT
from carevolve.data import seed, store
from carevolve.pipeline import refresh

sys.path.insert(0, str(ROOT / "app"))
from state import results  # noqa: E402
from state.keys import RESULTS_KEY  # noqa: E402


class FirstStart(unittest.TestCase):
    def test_the_health_check_waits_for_the_server_that_accepts_connections(self):
        """On a new volume Postgres first starts a temporary server on a socket only; a socket check passes too early."""
        self.assertIn('"pg_isready", "-h", "127.0.0.1"', (ROOT / "compose.yaml").read_text())


class Republish(unittest.TestCase):
    def run_app(self, version, session):
        with mock.patch.object(results, "published_version", return_value=version), \
                mock.patch.object(results, "st") as st:
            st.session_state = session
            results.drop_stale_results()
        return st.cache_resource.clear.called

    def test_new_data_clears_what_was_loaded_and_the_session_results(self):
        results._loaded = None
        session = {}
        self.assertFalse(self.run_app(1, session))
        session[RESULTS_KEY] = {"old": 1}
        self.assertFalse(self.run_app(1, session))
        self.assertIn(RESULTS_KEY, session)
        self.assertTrue(self.run_app(2, session))
        self.assertNotIn(RESULTS_KEY, session)

    def test_a_simulation_from_the_old_data_is_dropped(self):
        results._loaded = None
        session = {}
        self.run_app(1, session)
        session["_whatif"] = {"old": 1}
        self.run_app(2, session)
        self.assertNotIn("_whatif", session)

    def test_files_have_no_version_and_nothing_is_touched(self):
        results._loaded = None
        session = {RESULTS_KEY: {"kept": 1}}
        self.assertFalse(self.run_app(None, session))
        self.assertEqual(session, {RESULTS_KEY: {"kept": 1}})


class ModelAndData(unittest.TestCase):
    """The model is inside the app image; data published for another model must never be used with it."""

    def test_data_for_another_model_keeps_what_is_loaded(self):
        results.published_version.clear()
        self.addCleanup(results.published_version.clear)
        with mock.patch.object(results, "_loaded", 1), mock.patch.object(results.store, "version", return_value=2), \
                mock.patch.object(results.store, "models_match", return_value=False):
            self.assertEqual(results.published_version(), 1)

    def test_it_is_refused_at_start(self):
        results.load_assets.clear()
        self.addCleanup(results.load_assets.clear)
        with mock.patch.object(results.store, "source", return_value="db"), \
                mock.patch.object(results.store, "models_match", return_value=False), \
                self.assertRaises(results.store.OutOfDate):
            results.load_assets()

    def load(self, versions, matches):
        """load_assets() against a database that answers these versions and match results, in order."""
        results.load_assets.clear()
        self.addCleanup(results.load_assets.clear)
        with mock.patch.object(results.store, "version", side_effect=versions), \
                mock.patch.object(results.store, "models_match", side_effect=matches), \
                mock.patch.object(results.rec, "load_app_assets", side_effect=lambda: {}) as read, \
                mock.patch.object(results.ah, "research_figures", return_value={"of": "this load"}):
            return results.load_assets(), read.call_count

    def test_a_publish_during_the_load_is_read_again_not_cached(self):
        assets, reads = self.load(versions=[1, 2, 2, 2], matches=[True, True, True, True])
        self.assertEqual((reads, results._loaded), (2, 2))

    def test_a_publish_for_other_models_during_the_load_is_never_cached(self):
        with self.assertRaises(results.store.OutOfDate):
            self.load(versions=[1, 2], matches=[True, False])

    def test_the_test_figures_come_from_the_same_load(self):
        assets, _ = self.load(versions=[1, 1], matches=[True, True])
        self.assertEqual(assets["figures"], {"of": "this load"})
        with mock.patch.object(results, "load_assets", return_value=assets):
            results.figures.clear()
            self.addCleanup(results.figures.clear)
            self.assertEqual(results.figures(), {"of": "this load"})

    def test_a_database_without_the_models_record_asks_for_a_rebuild(self):
        with mock.patch.object(store, "source", return_value="db"), \
                mock.patch.object(store, "document", side_effect=KeyError("models")):
            self.assertFalse(store.models_match())

    def test_the_published_hash_is_compared_with_the_apps_own_files(self):
        with mock.patch.object(store, "source", return_value="db"), \
                mock.patch.object(store, "document", return_value={"sha256": store.model_hash()}):
            self.assertTrue(store.models_match())
        with mock.patch.object(store, "source", return_value="db"), \
                mock.patch.object(store, "document", return_value={"sha256": "other"}):
            self.assertFalse(store.models_match())

    def test_a_new_model_file_reloads_the_data(self):
        names = {p.name for p in seed.inputs()}
        for name in (*store.MODEL_FILES, "store.py"):
            self.assertIn(name, names)


class Reload(unittest.TestCase):
    def test_the_checksum_covers_the_code_that_shapes_the_rows(self):
        names = {p.name for p in seed.inputs()}
        for name in ("001_schema.sql", "seed.py", "tables.py", "research.py"):
            self.assertIn(name, names)

    def test_a_new_migration_reloads_the_data(self):
        with tempfile.TemporaryDirectory() as d:
            sql = Path(d) / "002_more.sql"
            with mock.patch.object(seed, "MIGRATIONS", Path(d)):
                before = seed.checksum()
                sql.write_text("SELECT 1;")
                self.assertNotEqual(seed.checksum(), before)

    def test_an_optional_model_that_was_never_built_does_not_stop_the_seed(self):
        with mock.patch.object(seed, "OTHER", ROOT / "models" / "not_built.joblib"):
            self.assertTrue(seed.checksum())


class ReusedIds(unittest.TestCase):
    def test_one_id_in_two_occupations_is_two_ads(self):
        rows = [("1", "Python", 2026, 1, "M1805"), ("1", "SQL", 2026, 1, "M1810")]
        df = refresh.pd.DataFrame(rows, columns=["vacancy_id", "skill", "year", "month", "occupation_code"])
        r = refresh.changes(df, vocabulary=set(), incomplete_months=0)
        self.assertEqual(sorted(r["unknown_skills"]), [("Python", 50.0), ("SQL", 50.0)])


class DatabaseDown(unittest.TestCase):
    def test_the_student_gets_a_message_not_a_traceback(self):
        down = {"CAREVOLVE_DATA_SOURCE": "db", "PGHOST": "127.0.0.1", "PGPORT": "1", "PGPASSWORD": "x"}
        st.cache_resource.clear()                       # nothing loaded yet, as after a restart
        self.addCleanup(st.cache_resource.clear)
        with mock.patch.dict(os.environ, down):
            at = AppTest.from_file(str(ROOT / "app" / "Home.py"), default_timeout=90).run()
        self.assertEqual([e.value for e in at.exception], [])
        self.assertEqual(len(at.error), 1)
        self.assertIn("cannot reach its database", at.error[0].value)
        self.assertEqual([b.label for b in at.button], ["Try again"])


class NoDeprecatedCalls(unittest.TestCase):
    def test_streamlit_calls_due_for_removal_are_not_used(self):
        code = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "app").rglob("*.py"))
        for gone in ("components.html", "use_container_width"):
            self.assertNotIn(gone, code)


    def test_the_motion_script_survives_the_sanitizer(self):
        """st.html drops a script whose text looks like it holds a tag, without any error (28 Dec 2026)."""
        at = AppTest.from_file(str(ROOT / "app" / "Home.py"), default_timeout=90).run()
        body = next(e.proto.body for e in at.get("html") if "cv-motion" in e.proto.body and "<script>" in e.proto.body)
        inner = body.removeprefix("<script>").removesuffix("</script>")
        self.assertNotRegex(inner, r"<[/\w!]")


class ScanGates(unittest.TestCase):
    def test_ci_runs_the_scans_with_pinned_scanners(self):
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
        self.assertIn("sh tests/scan.sh", ci)
        self.assertIn("fetch-depth: 0", ci)                     # the secret scan reads the whole history
        script = (ROOT / "tests" / "scan.sh").read_text()
        images = re.findall(r"^(?:TRIVY|SEMGREP|LEAKS)=(\S+)", script, re.M)
        self.assertEqual(len(images), 3)
        for image in images:
            self.assertRegex(image, r":[\w.]+@sha256:[0-9a-f]{64}$")
        self.assertNotIn("docker.sock", script)                 # no scanner gets control of Docker
        # on Linux, files trivy writes as root could not be removed and the script would fail
        self.assertIn('--user "$(id -u):$(id -g)"', script)


class Locked(unittest.TestCase):
    def test_containers_and_ci_install_from_hashed_lockfiles(self):
        self.assertIn("--require-hashes -r requirements-app.lock", (ROOT / "Dockerfile").read_text())
        self.assertIn("--require-hashes -r requirements.lock", (ROOT / ".github" / "workflows" / "ci.yml").read_text())
        for lock, wanted in (("requirements-app.lock", "requirements-app.txt"), ("requirements.lock", "requirements.txt")):
            text = (ROOT / lock).read_text().lower()
            self.assertIn("--hash=sha256:", text)
            for line in (ROOT / wanted).read_text().lower().splitlines():
                if "==" in line and not line.startswith("#"):
                    name, version = line.split("==")
                    self.assertIn(f"{name.split('[')[0]}=={version.strip()}", text)


if __name__ == "__main__":
    unittest.main()
