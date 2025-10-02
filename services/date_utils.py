# services/date_utils.py
from datetime import date
import streamlit as st

TEST_MODE = False # flip here only

def get_today():
    """Return the working 'today' date (overridable in test mode)."""
    if TEST_MODE and "today_override" in st.session_state:
        return st.session_state["today_override"]
    return date.today()
