"""The loaded models (shared) and this session's engine answers."""
import logging

import streamlit as st

from carevolve import engine as rec
from carevolve import services as ah
from carevolve.config import MODEL_DIR
from carevolve.data import store
from state.keys import RESULTS_KEY, WHATIF_KEY
from state.session import skills


log = logging.getLogger("carevolve.app")
_loaded = None                # the data version the shared caches were filled from
VERSION_KEY = "_data_version"


@st.cache_resource(ttl=60, show_spinner=False)
def published_version():
    """The database's data version, asked at most once a minute. If the question fails, what is already loaded stays."""
    try:
        version = store.version()
        if version is not None and not store.models_match():
            log.error("new data needs other models: rebuild with docker compose up --build; keeping the loaded data")
            return _loaded
        return version
    except Exception:                                  # a short database outage must not take the screens down
        log.warning("cannot read the data version; keeping the loaded data", exc_info=True)
        return _loaded


def drop_stale_results():
    """After a new publish: forget everything worked out from the old data (called on every run, Home.py)."""
    global _loaded
    version = published_version()
    if version is None:                                # files, or nothing known yet
        return
    if _loaded is not None and version != _loaded:
        st.cache_resource.clear()
    _loaded = version
    if st.session_state.get(VERSION_KEY) != version:
        st.session_state.pop(RESULTS_KEY, None)
        st.session_state.pop(WHATIF_KEY, None)          # a simulation made from the old data
        st.session_state[VERSION_KEY] = version


@st.cache_resource(show_spinner="Loading the models (first time only)...")
def load_assets():
    """The trained models, tables and test figures (Phases 5-8), loaded once for all students and pages.

    The tables are read one by one, so a publish may land in the middle. The models and the data version are checked
    before and after: a mixed set is read again, never cached (an exception is not cached either)."""
    global _loaded
    for _ in range(3):
        _check_models()
        version = store.version()                    # None when reading files
        assets = rec.load_app_assets()
        assets["figures"] = ah.research_figures(MODEL_DIR)
        _check_models()
        if store.version() == version:
            _loaded = version
            return assets
    raise store.Unavailable("new data kept arriving while it was being loaded")


def _check_models():
    if not store.models_match():
        raise store.OutOfDate("the database holds data for other model files")


@st.cache_resource(show_spinner=False)
def load_skill_table():
    return ah.skill_table(load_assets()["features"])


@st.cache_resource(show_spinner=False)
def load_catalogue():
    """The skills the studio offers (the same 436 as the search box), with what it needs to search and sort them."""
    return ah.studio_catalogue(load_skill_table(), load_assets())


@st.cache_resource(show_spinner=False)
def offered():
    return frozenset(load_skill_table().label)


@st.cache_resource(show_spinner=False)
def figures():
    """The tested results saved with the models (read, never typed again), from the same load as the models."""
    return load_assets()["figures"]

# The engine's answers are kept in the student's own session only (15 Dec 2026). They used to be in st.cache_data,
# which keeps them in the server's memory for every session, keyed by a student's skills, after the page is closed;
# About says the skills are forgotten when the page is closed, and the brief asks for nothing to be cached across
# sessions. A few recent skill sets are kept, so moving between screens does not run the models again.
SESSION_RESULTS = 6


def _remember(key, work, spinner=None):
    memo = st.session_state.setdefault(RESULTS_KEY, {})
    if key not in memo:
        if spinner:
            with st.spinner(spinner):
                memo[key] = work()
        else:
            memo[key] = work()
        while len(memo) > SESSION_RESULTS:
            memo.pop(next(iter(memo)))
    return memo[key]


def result_for(skill_tuple):
    """The engine's answer for one set of skills (careers, skill gaps, jobs beyond IT) and the career cards."""
    def work():
        a = load_assets()
        result = rec.recommend(list(skill_tuple), a)
        return {"result": result, "cards": ah.career_cards(result, list(skill_tuple), a)}
    return _remember(("result", skill_tuple), work, "Finding your careers...")


def current_result():
    # A new skill list shows "Finding your careers..." here. The fixed slot keeps the elements after it in
    # place, so the screen is updated in place (open panels and the scroll position stay).
    with st.container():
        return result_for(tuple(sorted(skills())))


def gaps_for(skill_tuple, role, group):
    """Both gap lists for any IT career (the engine's skill_gap, same lengths as for the top 3: 10 and 5)."""
    def work():
        a = load_assets()
        cols, _ = rec.skill_columns(list(skill_tuple), a["features"])
        full = rec.expand_skills(cols, a["implies"])
        return {kind: rec.skill_gap(role, group, full, a, n=10 if i == 0 else 5, kinds=types)
                for i, (kind, types) in enumerate(rec.GAP_KINDS.items())}
    return _remember(("gaps", skill_tuple, role, group), work)


def career_gaps(opt):
    """The two gap lists for a career option: from the cached result for the top 3, computed for any other career."""
    res = current_result()["result"]
    if opt["rank"] is not None and opt["career"] in res["gaps"]:
        return res["gaps"][opt["career"]]
    return gaps_for(tuple(sorted(skills())), opt["role"], opt["group"])
