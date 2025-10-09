# pages/3_Examination Findings.py  — Firestore version
import streamlit as st
from services.date_utils import get_today, TEST_MODE
from services.db_adapter import get_patient, ensure_visit, save_visit
from services.firebase_init import init_firebase

st.set_page_config(page_title="Examination Findings", page_icon="🩺", layout="wide")

# ===== Firestore helpers (master lists) =====
_db, _ = init_firebase()

def fetch_common_findings() -> list[str]:
    docs = _db.collection("common_findings").order_by("key").stream()
    return [ (d.to_dict().get("key") or d.id) for d in docs ]

def add_common_finding(label: str):
    key = "".join(ch if ch.isalnum() else "_" for ch in label.strip().lower())[:50]
    _db.collection("common_findings").document(key).set({"key": key, "label": label.strip()}, merge=True)

def fetch_common_investigations() -> list[str]:
    docs = _db.collection("common_investigations").order_by("key").stream()
    return [ (d.to_dict().get("key") or d.id) for d in docs ]

def add_common_investigation(label: str):
    key = "".join(ch if ch.isalnum() else "_" for ch in label.strip().lower())[:50]
    _db.collection("common_investigations").document(key).set({"key": key, "label": label.strip()}, merge=True)

def sanitize_key(s: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in s)[:50]

def get_pid() -> str | None:
    qp = st.query_params
    if "pid" in qp and qp["pid"]:
        return qp["pid"]
    return st.session_state.get("pid")

def goto_meds(pid: str):
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    st.switch_page("pages/4_Medications.py")

def today_ddmmyyyy() -> str:
    return get_today().strftime("%d%m%Y")

# ===== Page =====
st.title("Examination Findings")

pid = get_pid()
if not pid:
    st.error("No patient selected. (Missing pid)")
    st.stop()

patient = get_patient(pid)
if patient is None:
    st.error("Patient not found.")
    st.stop()

# Load today’s visit & prefill
visit_id = today_ddmmyyyy()
visit = ensure_visit(pid, visit_id, defaults={"date": get_today().isoformat()})

pref_findings_map = visit.get("findings", {}) if isinstance(visit.get("findings", {}), dict) else {}
pref_findings_additional = visit.get("findings_notes", "") or ""

pref_inv_map = visit.get("investigations", {}) if isinstance(visit.get("investigations", {}), dict) else {}
pref_inv_additional = visit.get("investigations_notes", "") or ""
pref_results_txt = visit.get("results_text", "") or ""

# ---------- FINDINGS ----------
st.subheader("Examination Findings")

COMMON_FINDINGS = fetch_common_findings()
findings_map = {}

for i, f in enumerate(COMMON_FINDINGS):
    col_chk, col_note = st.columns([1.2, 3.8])
    k_chk, k_note = f"chk_find_{sanitize_key(f)}_{i}", f"note_find_{sanitize_key(f)}_{i}"
    checked = col_chk.checkbox(f.replace("_", " ").title(), value=(f in pref_findings_map), key=k_chk)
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

# add finding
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
                "New finding", value=st.session_state.new_find_text,
                key="new_find_text_input", placeholder="e.g., Rash"
            )
            c_add, c_cancel = st.columns(2)
            if c_add.button("Add", key="btn_add_find"):
                if st.session_state.new_find_text.strip():
                    add_common_finding(st.session_state.new_find_text)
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

COMMON_INVESTIGATIONS = fetch_common_investigations()
inv_map = {}

for j, test in enumerate(COMMON_INVESTIGATIONS):
    col_chk, col_note = st.columns([1.2, 3.8])
    k_chk, k_note = f"chk_inv_{sanitize_key(test)}_{j}", f"note_inv_{sanitize_key(test)}_{j}"
    checked = col_chk.checkbox(test.replace("_", " ").title(), value=(test in pref_inv_map), key=k_chk)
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

# add investigation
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
                "New investigation", value=st.session_state.new_inv_text,
                key="new_inv_text_input", placeholder="e.g., Dengue NS1"
            )
            c_add2, c_cancel2 = st.columns(2)
            if c_add2.button("Add", key="btn_add_inv"):
                if st.session_state.new_inv_text.strip():
                    add_common_investigation(st.session_state.new_inv_text)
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
    patch = {
        "date": get_today().isoformat(),
        "findings": findings_map,
        "findings_notes": (findings_notes or "").strip(),
        "investigations": inv_map,
        "investigations_notes": (inv_notes or "").strip(),
        "results_text": (results_txt or "").strip(),
    }
    save_visit(pid, visit_id, patch)
    st.success("Examination saved.")
    goto_meds(pid)
