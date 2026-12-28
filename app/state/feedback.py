"""A short confirmation shown once, after an action."""
import streamlit as st

from state.keys import FLASH_KEY


def flash(text, icon=":material/check_circle:"):
    st.session_state[FLASH_KEY] = (text, icon)


def show_flash():
    f = st.session_state.pop(FLASH_KEY, None)
    if f:
        st.toast(f[0], icon=f[1])
