# pages/4_Medications.py — dropdown text box pattern (default=Custom), inline rows, aligned
import streamlit as st
from typing import List, Dict, Any
import re
from services import db_dummy

st.set_page_config(page_title="Medication", page_icon="💊", layout="wide")

# ---------- helpers ----------
def get_pid() -> str | None:
    qp = st.query_params
    if "pid" in qp and qp["pid"]:
        return qp["pid"]
    return st.session_state.get("pid")

def parse_brand(med: str) -> str:
    # formulation_brand_strength -> brand
    parts = med.split("_", 2)
    return parts[1] if len(parts) >= 2 else med

def pretty(med: str) -> str:
    return med.replace("_", " ").title()

# "dropdown text box": a selectbox that includes "Custom" and, when chosen, shows a text_input below it.
# Default selection is "Custom". If an initial value matches a preset, it selects that preset.
def dropdown_textbox(label: str, key_base: str, options: List[str], placeholder: str = "", initial: str = "") -> str:
    """
    options must include "Custom" (ideally at index 0).
    Always renders the dropdown. When "Custom" is selected, shows a text box right under it.
    Returns the chosen preset or typed custom text (stripped).
    """
    sel_key = f"{key_base}_sel"
    txt_key = f"{key_base}_txt"

    # Initialize default selection/state
    if sel_key not in st.session_state:
        if initial and initial in options:
            st.session_state[sel_key] = initial
            st.session_state[txt_key] = ""
        else:
            st.session_state[sel_key] = "Custom"
            st.session_state[txt_key] = initial or ""

    # Dropdown (always visible)
    choice = st.selectbox(label, options, key=sel_key, label_visibility="collapsed")

    # If Custom, show the text input under it
    if choice == "Custom":
        val = st.text_input(
            " ", value=st.session_state.get(txt_key, ""),
            key=txt_key, placeholder=placeholder, label_visibility="collapsed"
        )
        return val.strip()
    else:
        # keep text box state tidy
        st.session_state[txt_key] = ""
        return choice

# ---------- constants ----------
DOSAGE_UNITS = ["mg", "ml", "drops", "puff", "sachet", "IU"]  # Unit stays dropdown-only
DOSE_OPTIONS = ["Custom", "0.5", "1.0", "1.5", "2.0", "5.0", "10.0"]
FREQ_OPTIONS = ["Custom", "1", "2", "3", "4", "OD", "BD", "TDS", "QID", "HS", "PRN"]
DUR_OPTIONS  = ["Custom", "3", "5", "7", "10", "14"]

# ---------- state ----------
if "selected_meds" not in st.session_state:
    st.session_state.selected_meds = []
if "rx_meds" not in st.session_state:
    st.session_state["rx_meds"] = []  # ensure initialized

pid = get_pid()
if not pid:
    st.error("No patient selected.")
    st.stop()

st.title(f"Medication — Patient: {pid}")

# Load master + existing per-patient meds (from patient file)
master_meds = db_dummy.list_meds()
existing_bundle = db_dummy.get_patient_meds(pid)    # {"items":[...], "remarks":""}
existing_items: List[Dict[str, Any]] = existing_bundle.get("items", [])
existing_map = {it.get("med"): it for it in existing_items}
existing_remarks = existing_bundle.get("remarks", "")

# Preselect previously saved meds
for med in existing_map:
    if med in master_meds and med not in st.session_state.selected_meds:
        st.session_state.selected_meds.append(med)

# ---------- search ----------
search = st.text_input("Search brand", placeholder="type brand name (live filter)")
def match_brand(m: str) -> bool:
    return (not search) or (search.lower() in parse_brand(m).lower())
filtered = [m for m in master_meds if match_brand(m)]

# ---------- header ----------
hdr = st.container()
with hdr:
    c1, c2, c3, c4, c5 = st.columns([4, 2, 1.2, 2, 2])  # narrower Unit column
    c1.markdown("**Medication (check to add)**")
    c2.markdown("**Dose**")
    c3.markdown("**Unit**")
    c4.markdown("**Frequency/day**")
    c5.markdown("**Duration (days)**")

payload_items: List[Dict[str, Any]] = []

# ---------- rows ----------
for med in filtered:
    old = existing_map.get(med, {})
    checked_default = med in st.session_state.selected_meds

    row = st.container()
    with row:
        c1, c2, c3, c4, c5 = st.columns([4, 2, 1.2, 2, 2])

        with c1:
            chk = st.checkbox(pretty(med), key=f"chk_{med}", value=checked_default)

        if chk:
            if med not in st.session_state.selected_meds:
                st.session_state.selected_meds.append(med)

            # Dose: dropdown text box (default Custom)
            with c2:
                dose_text = dropdown_textbox(
                    " ",
                    key_base=f"dose_{med}",
                    options=DOSE_OPTIONS,
                    placeholder="e.g., 5 / 10",
                    initial=old.get("dose_text", "")
                )

            # Unit: simple dropdown
            with c3:
                unit_prev = old.get("dosage_unit") or old.get("dosage_unit_sel")
                idx_unit = DOSAGE_UNITS.index(unit_prev) if unit_prev in DOSAGE_UNITS else 0
                sel_unit = st.selectbox(
                    " ", DOSAGE_UNITS, index=idx_unit, key=f"unit_sel_{med}",
                    label_visibility="collapsed"
                )

            # Frequency: dropdown text box (default Custom)
            with c4:
                freq_val = dropdown_textbox(
                    " ",
                    key_base=f"freq_{med}",
                    options=FREQ_OPTIONS,
                    placeholder="e.g., 1 / 2 / OD / PRN",
                    initial=old.get("frequency", "")
                )

            # Duration: dropdown text box (default Custom)
            with c5:
                dur_val = dropdown_textbox(
                    " ",
                    key_base=f"dur_{med}",
                    options=DUR_OPTIONS,
                    placeholder="days (e.g., 5 / 7 / 10)",
                    initial=str(old.get("duration_days") or "")
                )

            # Instructions row (full width)
            pad, instr_col = st.columns([0.25, 4.75])
            with instr_col:
                instr = st.text_area(
                    "Special instructions",
                    value=old.get("instructions", ""),
                    key=f"instr_{med}", height=70,
                    placeholder="e.g., after food / at bedtime / avoid driving"
                )

            payload_items.append({
                "med": med,
                "dose_text": dose_text,
                "dosage_unit": sel_unit,
                "frequency": freq_val,
                "duration_days": dur_val,
                "instructions": instr.strip(),
                # legacy for compatibility
                "dosage_unit_sel": sel_unit,
            })

            st.markdown("---")
        else:
            if med in st.session_state.selected_meds:
                st.session_state.selected_meds.remove(med)

# Keep latest payload in session for saving/redirect
st.session_state["rx_meds"] = payload_items

# ---------- Add medication to master ----------
st.subheader("Add Medication to Master List")
with st.form("add_med_form", clear_on_submit=True):
    new_med = st.text_input(
        "New medication (format: formulation_brand_strength)",
        placeholder="e.g., tab_dolo_625"
    )
    submitted_add = st.form_submit_button("Add medication")
    if submitted_add:
        if not re.match(r"^[^_]+_[^_]+_[^_]+$", new_med.strip()):
            st.error("Use pattern: formulation_brand_strength (exactly two underscores).")
        else:
            ok = db_dummy.add_med(new_med.strip())
            if ok:
                st.success(f"Added: {new_med.strip()}")
                st.rerun()
            else:
                st.error("Failed to add medication.")

st.divider()

# ---------- Remarks + Save ----------
remarks = st.text_area(
    "Remarks (prints at end of prescription)",
    value=existing_remarks, height=100, key="remarks_box"
)

if st.button("💾 Save and go to Prescription"):
    # Save meds INSIDE patient file (no visits)
    pid = st.session_state.get("pid") or pid
    db_dummy.save_patient_meds(pid, {
        "items": st.session_state.get("rx_meds", []),
        "remarks": remarks,
    })

    # carry context and redirect
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    st.switch_page("pages/5_Prescription.py")
