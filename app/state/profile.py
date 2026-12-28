"""The student's skills: the one list every screen reads and changes."""
import streamlit as st

from carevolve import services as ah
from carevolve.domain import skill_names as sn
from state.feedback import flash
from state.keys import (
    DECLINED_KEY,
    DONE_KEY,
    FILES_KEY,
    GAP_LAST_KEY,
    IMPORTED_KEY,
    PICKER_KEY,
    PLAN_KEY,
    SEQ_KEY,
    SKILLS_KEY,
    STUDIO_KEY,
    TOOLS_KEY,
)
from state.plan import _prune_done
from state.results import load_assets, offered
from state.session import plan, skills


# ---------------------------------------------------------------- the student's skills
def _store(new):
    """A change to the student's own list (studio, search box, 'I have this skill', resume import): the plan keeps what
    is still missing, and an imported skill the student removes is remembered as turned down."""
    old = st.session_state.get(SKILLS_KEY, [])
    st.session_state[SKILLS_KEY] = [s for s in dict.fromkeys(new) if s in offered()]
    st.session_state[PLAN_KEY] = ah.plan_pruned(plan(), ah.owned_labels(st.session_state[SKILLS_KEY], load_assets()))
    _prune_done()
    gone = set(old) - set(st.session_state[SKILLS_KEY])
    if gone and st.session_state.get(TOOLS_KEY):
        st.session_state[TOOLS_KEY] = {k: v for k, v in st.session_state[TOOLS_KEY].items() if k not in gone}
    if gone & st.session_state.get(IMPORTED_KEY, set()):
        st.session_state[DECLINED_KEY] = import_declined() | (gone & st.session_state[IMPORTED_KEY])


def set_skills(new):
    """Replace the whole list (example student, clear all, link with ?example=...): a new student, so the plan restarts,
    and so does the memory of imported resumes."""
    st.session_state[SKILLS_KEY] = list(dict.fromkeys(new))
    st.session_state[PLAN_KEY] = {}
    st.session_state.pop(GAP_LAST_KEY, None)
    for key in (IMPORTED_KEY, DECLINED_KEY, FILES_KEY, TOOLS_KEY, DONE_KEY):
        st.session_state.pop(key, None)


def import_declined():
    return set(st.session_state.get(DECLINED_KEY, set()))


def add_imported(labels, declined=(), digest=None, tools=None):
    """Add the skills the student confirmed in a resume review to their own list, after the skills they already have.

    tools: {label: [tool names]} the resume named for skills now in the profile (e.g. Excel for spreadsheets), shown
    in brackets in the student's own skill lists only."""
    _store(skills() + list(labels))
    if tools:
        have = set(skills())
        kept = dict(st.session_state.get(TOOLS_KEY, {}))
        for lab, names in tools.items():
            if lab in have and names:
                kept[lab] = list(dict.fromkeys(list(kept.get(lab, [])) + list(names)))
        st.session_state[TOOLS_KEY] = kept
    st.session_state[IMPORTED_KEY] = set(st.session_state.get(IMPORTED_KEY, set())) | set(labels)
    st.session_state[DECLINED_KEY] = (import_declined() | set(declined)) - set(labels)
    if digest:
        st.session_state[FILES_KEY] = set(st.session_state.get(FILES_KEY, set())) | {digest}


def tools(label):
    """The tools the student's resume named for one of their skills ([] if none)."""
    return list(st.session_state.get(TOOLS_KEY, {}).get(label, []))


def my_name(label):
    """A skill of the student's, as their own skill lists show it: the recognisable name, plus the tools their resume
    named ('Spreadsheets (Excel)'). Elsewhere (what job ads ask for, skills to learn) the plain name, sn.name()."""
    return sn.name(label, tools(label))


def clear_all():
    set_skills([])
    flash("All skills cleared.", ":material/delete:")


def picker_changed():
    _store(st.session_state[PICKER_KEY])


def sync_picker():
    """Give the "Your skills" box its value from the list, before it is drawn (its key is never deleted)."""
    want = [s for s in skills() if s in offered()]
    if st.session_state.get(PICKER_KEY) != want:
        st.session_state[PICKER_KEY] = want


def consume_studio():
    """Apply the studio's newest change. Called at the start of every run, before anything is drawn, so the profile,
    the search box and the results all see the new list in the same run."""
    v = st.session_state.get(STUDIO_KEY)
    if isinstance(v, dict) and int(v.get("seq") or 0) > st.session_state.get(SEQ_KEY, 0):
        st.session_state[SEQ_KEY] = int(v["seq"])
        _store(list(v.get("skills") or []))


def studio_seq():
    return st.session_state.get(SEQ_KEY, 0)


def have_skill(label):
    """The student already has this skill: it joins their skills, so the careers and skill gaps are worked out again."""
    _store(skills() + [label])
    flash(f"Added **{sn.name(label)}** to your skills. Your results are updated.")
