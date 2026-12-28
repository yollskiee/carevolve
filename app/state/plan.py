"""The learning plan: skills saved to learn, per career, for this session."""
import streamlit as st

from carevolve.domain import skill_names as sn
from state.feedback import flash
from state.keys import DONE_KEY, PLAN_KEY
from state.session import plan


# ---------------------------------------------------------------- the learning plan
def toggle_plan(career, label):
    """Save a skill to learn for a career, or take it out of the plan again (an intention, not a skill the student has)."""
    p = {k: list(v) for k, v in plan().items()}
    items = p.setdefault(career, [])
    name = sn.name(label)
    if label in items:
        items.remove(label)
        flash(f"Removed **{name}** from your learning plan.", ":material/bookmark_remove:")
    else:
        items.append(label)
        flash(f"Saved **{name}** to your learning plan.", ":material/bookmark_added:")
    st.session_state[PLAN_KEY] = {k: v for k, v in p.items() if v}
    _prune_done()


def clear_plan():
    st.session_state[PLAN_KEY] = {}
    st.session_state.pop(DONE_KEY, None)
    flash("Your learning plan is empty again.", ":material/delete:")


# A saved skill's practice task can be marked done (15 Dec 2026). This is progress for the student only: it never adds
# the skill to their skills, so it changes no career, gap list or ranking ("I have this skill" does that).
def done_id(career, label):
    return f"{career}::{label}"


def activity_done(career, label):
    return done_id(career, label) in st.session_state.get(DONE_KEY, set())


def mark_done(career, label, widget_key):
    """The "Practice task done" box of a saved skill changed."""
    done = set(st.session_state.get(DONE_KEY, set()))
    if st.session_state.get(widget_key):
        done.add(done_id(career, label))
    else:
        done.discard(done_id(career, label))
    st.session_state[DONE_KEY] = done


def _prune_done():
    """Forget the done marks of skills no longer in the plan."""
    if st.session_state.get(DONE_KEY):
        keep = {done_id(c, lab) for c, labels in plan().items() for lab in labels}
        st.session_state[DONE_KEY] = st.session_state[DONE_KEY] & keep


def plan_size():
    return sum(len(v) for v in plan().values())
