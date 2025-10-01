# services/session_utils.py
# Centralized "start fresh" controls for a NEW VISIT across all pages ≥ Symptoms.

import streamlit as st

NEW_VISIT_FLAG = "new_visit"

# Call this when user clicks "New Visit" anywhere (e.g., History page)
def start_new_visit(pid: str):
    st.session_state[NEW_VISIT_FLAG] = True
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    # nuke any lingering visit context
    st.session_state.pop("visit_id", None)
    if "visit_id" in st.query_params:
        del st.query_params["visit_id"]

# Call this at the TOP of every page starting from Symptoms (inclusive)
def apply_new_visit_fresh_state():
    if st.session_state.pop(NEW_VISIT_FLAG, False):
        # clear all per-visit/session form caches (extend list as your keys evolve)
        for k in [
            "visit_id",
            "symptoms_payload",
            "examination_payload",
            "investigations_payload",
            "advice_list",
            "general_notes",
            "meds_items",
            "meds_remarks",
        ]:
            st.session_state.pop(k, None)
        if "visit_id" in st.query_params:
            del st.query_params["visit_id"]
