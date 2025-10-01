# pages/2_Symptoms.py
import streamlit as st
import datetime
from services import db_dummy
from services.session_utils import apply_new_visit_fresh_state


apply_new_visit_fresh_state()

st.set_page_config(page_title="Symptoms", page_icon="📝", layout="wide")

# ---------- helpers ----------
def now_iso():
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def get_pid() -> str | None:
    qp = st.query_params
    if "pid" in qp and qp["pid"]:
        return qp["pid"]
    return st.session_state.get("pid")

def load_existing(patient_id: str):
    doc = db_dummy.get_patient(patient_id)
    if not doc:
        return None, {}
    return doc, (doc.get("symptoms") or {})

def goto_examination(pid: str):
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    st.switch_page("pages/3_Examination Findings.py")

def slug_symptom(label: str) -> str:
    return "_".join(label.strip().lower().split())

def pretty(label_key: str) -> str:
    return label_key.replace("_", " ").title()

# ---------- page ----------
pid = get_pid()
if not pid:
    st.error("No patient selected. Open this page from Home after choosing/creating a patient.")
    st.stop()

doc, existing = load_existing(pid)
if doc is None:
    st.error("Patient not found.")
    st.stop()

# Header
left, right = st.columns([3, 2])
with left:
    st.title("Symptoms")
with right:
    st.metric("Patient", doc.get("name", ""))
    a = doc.get("age", {"years": 0, "months": 0, "days": 0})
    st.caption(f"Age: {a.get('years',0)}y {a.get('months',0)}m {a.get('days',0)}d")

st.divider()

# Prefill from existing (DICT schema: {symptom_key: note})
# Prefill from today's record in history (not from doc["symptoms"])
today_str = datetime.date.today().isoformat()
# today_str = st.session_state.get("today_override", date.today()).isoformat()

hist = db_dummy.get_exams(pid) or []
today_rec = next((r for r in hist if r.get("date") == today_str), {})

selected_dict = today_rec.get("symptoms", {}) if isinstance(today_rec.get("symptoms", {}), dict) else {}
pref_selected = list(selected_dict.keys())
pref_notes_map = selected_dict

pref_important = today_rec.get("symptoms_important", "")
pref_extra = today_rec.get("symptoms_extra", "")


# Load editable symptoms list from wrappers (JSON is the only source of truth)
COMMON_SYMPTOMS = db_dummy.get_common_symptoms()

# --- Checklist with per-item note boxes ---
st.markdown("### Common Symptoms")

selected_map = {}
for key in COMMON_SYMPTOMS:
    label = pretty(key)
    col_cb, col_note = st.columns([1, 3])
    with col_cb:
        checked = st.checkbox(label, key=f"cb_{key}", value=(key in pref_selected))
    with col_note:
        note_val = ""
        if checked:
            note_val = st.text_input(
                f"Note for {label}",
                value=pref_notes_map.get(key, ""),
                key=f"note_{key}",
                label_visibility="collapsed",
            )
    if checked:
        selected_map[key] = note_val

# --- Add Symptom (uses db_dummy wrappers) ---
st.markdown("#### Add Symptom")

if "show_add_symptom" not in st.session_state:
    st.session_state.show_add_symptom = False
if "new_symptom_text" not in st.session_state:
    st.session_state.new_symptom_text = ""

row = st.columns([6, 1])
with row[1]:
    if not st.session_state.show_add_symptom:
        if st.button("➕ Add Symptom", use_container_width=True):
            st.session_state.show_add_symptom = True
            st.rerun()
    else:
        with st.container(border=True):
            st.session_state.new_symptom_text = st.text_input(
                "New symptom",
                value=st.session_state.new_symptom_text,
                key="new_symptom_text_input",
                placeholder="e.g., Neck pain",
            )
            c_add, c_cancel = st.columns(2)
            if c_add.button("Add", key="btn_add_symptom"):
                label = st.session_state.new_symptom_text
                if not label or not label.strip():
                    st.warning("Enter a symptom name.")
                else:
                    key = slug_symptom(label)
                    if key in COMMON_SYMPTOMS:
                        st.info(f"{pretty(key)} already exists.")
                    else:
                        db_dummy.add_common_symptom(key)
                        st.success(f"Added: {pretty(key)}")
                        st.session_state.new_symptom_text = ""
                        st.session_state.show_add_symptom = False
                        st.rerun()
            if c_cancel.button("Cancel", key="btn_cancel_symptom"):
                st.session_state.new_symptom_text = ""
                st.session_state.show_add_symptom = False
                st.rerun()

st.markdown("### Important past information")
important_past_info = st.text_area(" ", value=pref_important, key="important_past_info", height=120, label_visibility="collapsed")

st.markdown("### Extra notes")
extra_notes = st.text_area("  ", value=pref_extra, key="extra_notes", height=140, label_visibility="collapsed")

# Buttons
c1, c2 = st.columns([2, 2])
with c1:
    save_btn = st.button("Save", type="primary")
with c2:
    next_btn = st.button("Save & Next → Examination")

timestamp = now_iso()

def do_save():
    today_str = datetime.date.today().isoformat()
    # today_str = st.session_state.get("today_override", date.today()).isoformat()
    hist = db_dummy.get_exams(pid) or []
    base = next((r for r in hist if r.get("date") == today_str), {"date": today_str})

    # Update ONLY the symptoms-related fields
    base["symptoms"] = selected_map
    base["symptoms_important"] = important_past_info.strip()
    base["symptoms_extra"] = extra_notes.strip()

    db_dummy.add_exam(pid, base)  # date-keyed overwrite (merged)


if save_btn:
    do_save()
    st.success("Symptoms saved.")

if next_btn:
    do_save()
    goto_examination(pid)
