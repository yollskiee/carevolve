"""Read the student's skills and learning plan from the session."""
import streamlit as st

from state.keys import PLAN_KEY, SKILLS_KEY


def skills():
    return st.session_state.setdefault(SKILLS_KEY, [])


def plan():
    return st.session_state.setdefault(PLAN_KEY, {})
