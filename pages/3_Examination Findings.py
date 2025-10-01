# pages/3_Examination_Findings.py
import streamlit as st
import datetime
from services import db_dummy
from services.session_utils import apply_new_visit_fresh_state


apply_new_visit_fresh_state()

st.set_page_config(page_title="Examination Findings", page_icon="🩺", layout="wide")

# ================= helpers =================

def get_pid() -> str | None:
    qp = st.query_params
    if "pid" in qp and qp["pid"]:
        return qp["pid"]
    return st.session_state.get("pid")

def sanitize_key(s: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in s)[:50]

# ================= page =================
st.title("Examination Findings")

pid = get_pid()
if not pid:
    st.error("No patient selected. (Missing pid)")
    st.stop()

# Load patient + existing sections for prefill
# Load today's examination record from history (one per day)
today_str = datetime.date.today().isoformat()
hist = db_dummy.get_exams(pid) or []
today_rec = next((r for r in hist if r.get("date") == today_str), {})

# Prefill maps/text from today's record
pref_findings_map = today_rec.get("findings", {}) if isinstance(today_rec.get("findings", {}), dict) else {}
pref_findings_additional = today_rec.get("findings_notes", "")

pref_inv_map = today_rec.get("investigations", {}) if isinstance(today_rec.get("investigations", {}), dict) else {}
pref_inv_additional = today_rec.get("investigations_notes", "")
pref_results_txt = today_rec.get("results_text", "")


# ---------- FINDINGS ----------
st.subheader("Examination Findings")

COMMON_FINDINGS = db_dummy.get_common_findings()
findings_map = {}

for i, f in enumerate(COMMON_FINDINGS):
    col_chk, col_note = st.columns([1.2, 3.8])
    k_chk, k_note = f"chk_find_{sanitize_key(f)}_{i}", f"note_find_{sanitize_key(f)}_{i}"
    checked = col_chk.checkbox(f, value=(f in pref_findings_map), key=k_chk)
    if checked:
        default_note = pref_findings_map.get(f, "")
        note = col_note.text_input("Note", value=default_note, key=k_note, placeholder="Add detail for this finding…")
        findings_map[f] = note
    else:
        col_note.markdown("&nbsp;", unsafe_allow_html=True)

findings_notes = st.text_area(
    "Additional Findings (free text)",
    value=pref_findings_additional,
    placeholder="e.g., Mild dehydration, anxious appearance...",
    height=100
)

# add finding (toggle panel) — uses db_dummy wrappers
if "show_add_find" not in st.session_state:
    st.session_state.show_add_find = False
if "new_find_text" not in st.session_state:
    st.session_state.new_find_text = ""

add_find_row = st.columns([6, 1])
with add_find_row[1]:
    if not st.session_state.show_add_find:
        if st.button("➕ Add Finding"):
            st.session_state.show_add_find = True
            st.rerun()
    else:
        with st.container(border=True):
            st.session_state.new_find_text = st.text_input(
                "New finding",
                value=st.session_state.new_find_text,
                key="new_find_text_input",
                placeholder="e.g., Rash",
            )
            c_add, c_cancel = st.columns(2)
            if c_add.button("Add", key="btn_add_find"):
                db_dummy.add_common_finding(st.session_state.new_find_text)
                st.session_state.new_find_text = ""
                st.session_state.show_add_find = False
                st.rerun()
            if c_cancel.button("Cancel", key="btn_cancel_find"):
                st.session_state.new_find_text = ""
                st.session_state.show_add_find = False
                st.rerun()

st.divider()

# ---------- INVESTIGATIONS ----------
st.subheader("Investigations Advised")

COMMON_INVESTIGATIONS = db_dummy.get_common_investigations()
inv_map = {}

for j, test in enumerate(COMMON_INVESTIGATIONS):
    col_chk, col_note = st.columns([1.2, 3.8])
    k_chk, k_note = f"chk_inv_{sanitize_key(test)}_{j}", f"note_inv_{sanitize_key(test)}_{j}"
    checked = col_chk.checkbox(test, value=(test in pref_inv_map), key=k_chk)
    if checked:
        default_note = pref_inv_map.get(test, "")
        note = col_note.text_input(
            "Note", value=default_note, key=k_note, placeholder="Add detail (e.g., reason/priority)…"
        )
        inv_map[test] = note
    else:
        col_note.markdown("&nbsp;", unsafe_allow_html=True)

inv_notes = st.text_area(
    "Additional Investigations (free text)",
    value=pref_inv_additional,
    placeholder="e.g., Ferritin, Peripheral smear...",
    height=100
)

# add investigation (toggle panel) — uses db_dummy wrappers
if "show_add_inv" not in st.session_state:
    st.session_state.show_add_inv = False
if "new_inv_text" not in st.session_state:
    st.session_state.new_inv_text = ""

add_inv_row = st.columns([6, 1])
with add_inv_row[1]:
    if not st.session_state.show_add_inv:
        if st.button("➕ Add Test"):
            st.session_state.show_add_inv = True
            st.rerun()
    else:
        with st.container(border=True):
            st.session_state.new_inv_text = st.text_input(
                "New investigation",
                value=st.session_state.new_inv_text,
                key="new_inv_text_input",
                placeholder="e.g., Dengue NS1",
            )
            c_add2, c_cancel2 = st.columns(2)
            if c_add2.button("Add", key="btn_add_inv"):
                db_dummy.add_common_investigation(st.session_state.new_inv_text)
                st.session_state.new_inv_text = ""
                st.session_state.show_add_inv = False
                st.rerun()
            if c_cancel2.button("Cancel", key="btn_cancel_inv"):
                st.session_state.new_inv_text = ""
                st.session_state.show_add_inv = False
                st.rerun()

st.divider()

# ---------- RESULTS + SAVE ----------
with st.form("exam_save_form", clear_on_submit=False):
    st.subheader("Investigation Results")
    results_txt = st.text_area(
        "Results (free text)",
        value=pref_results_txt,
        placeholder="e.g., CBC: Hb 11.2 g/dL, WBC 8.1k, Platelets 2.3L; CRP 4 mg/L…",
        height=140,
    )
    submitted = st.form_submit_button("💾 Save Examination")

if submitted:
    today_str = datetime.date.today().isoformat()
    # today_str = st.session_state.get("today_override", date.today()).isoformat()

    hist = db_dummy.get_exams(pid) or []
    base = next((r for r in hist if r.get("date") == today_str), {"date": today_str})

    # Update ONLY the examination-related fields
    base.update({
        "findings": findings_map,
        "findings_notes": findings_notes.strip(),
        "investigations": inv_map,
        "investigations_notes": inv_notes.strip(),
        "results_text": results_txt.strip(),
    })

    db_dummy.add_exam(pid, base)  # date-keyed overwrite (but we merged above)

    st.success("Examination saved.")
    st.session_state["pid"] = pid
    st.switch_page("pages/4_Medications.py")

