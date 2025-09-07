# pages/3_Examination_Findings.py
import streamlit as st
import datetime
from services import db_dummy

st.set_page_config(page_title="Examination Findings", page_icon="🩺", layout="wide")

# ================= helpers =================
def now_iso():
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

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

# load last exam (prefill)
try:
    prev_list = db_dummy.get_exams(pid) or []
except AttributeError:
    prev_list = db_dummy.get_exam_history(pid) if hasattr(db_dummy, "get_exam_history") else []
last = prev_list[-1] if prev_list else {}

# ---------- FINDINGS ----------
st.subheader("Examination Findings")

COMMON_FINDINGS = db_dummy.get_common_findings()
findings_checked, findings_item_notes = [], {}

for i, f in enumerate(COMMON_FINDINGS):
    col_chk, col_note = st.columns([1.2, 3.8])
    k_chk, k_note = f"chk_find_{sanitize_key(f)}_{i}", f"note_find_{sanitize_key(f)}_{i}"
    checked = col_chk.checkbox(f, value=f in last.get("findings_checked", []), key=k_chk)
    default_note = (last.get("findings_item_notes", {}) or {}).get(f, "")
    if checked:
        findings_checked.append(f)
        note = col_note.text_input("Note", value=default_note, key=k_note, placeholder="Add detail for this finding…")
        findings_item_notes[f] = note
    else:
        col_note.markdown("&nbsp;", unsafe_allow_html=True)

findings_notes = st.text_area(
    "Additional Findings (free text)",
    value=last.get("findings_notes", ""),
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
inv_checked, inv_item_notes = [], {}

for j, test in enumerate(COMMON_INVESTIGATIONS):
    col_chk, col_note = st.columns([1.2, 3.8])
    k_chk, k_note = f"chk_inv_{sanitize_key(test)}_{j}", f"note_inv_{sanitize_key(test)}_{j}"
    checked = col_chk.checkbox(test, value=test in last.get("investigations_checked", []), key=k_chk)
    default_note = (last.get("investigations_item_notes", {}) or {}).get(test, "")
    if checked:
        inv_checked.append(test)
        note = col_note.text_input(
            "Note", value=default_note, key=k_note, placeholder="Add detail (e.g., reason/priority)…"
        )
        inv_item_notes[test] = note
    else:
        col_note.markdown("&nbsp;", unsafe_allow_html=True)

inv_notes = st.text_area(
    "Additional Investigations (free text)",
    value=last.get("investigations_notes", ""),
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
        value=last.get("results_text", ""),
        placeholder="e.g., CBC: Hb 11.2 g/dL, WBC 8.1k, Platelets 2.3L; CRP 4 mg/L…",
        height=140,
    )
    submitted = st.form_submit_button("💾 Save Examination")
    

if submitted:
    record = {
        "ts": now_iso(),
        "findings_checked": findings_checked,
        "findings_item_notes": findings_item_notes,
        "findings_notes": findings_notes.strip(),
        "investigations_checked": inv_checked,
        "investigations_item_notes": inv_item_notes,
        "investigations_notes": inv_notes.strip(),
        "results_text": results_txt.strip(),
    }
    if hasattr(db_dummy, "add_exam"):
        db_dummy.add_exam(pid, record)
    elif hasattr(db_dummy, "save_exam"):
        db_dummy.save_exam(pid, record)
    elif hasattr(db_dummy, "append_exam"):
        db_dummy.append_exam(pid, record)
    else:
        st.error("db_dummy is missing an exam-save method.")
        st.stop()
    st.success("Examination saved.")
    
    db_dummy.save_section(pid, "investigations", "results_text", results_txt)
    st.session_state["pid"] = pid  # ensure Medications page knows the patient
    st.switch_page("pages/4_Medications.py")


