# pages/4_Medications.py — Firestore version
import streamlit as st
from typing import List, Dict, Any
import re
from services.date_utils import get_today, TEST_MODE
from services.db_adapter import ensure_visit, save_visit, get_patient
from services.firebase_init import init_firebase

st.set_page_config(page_title="Medication", page_icon="💊", layout="wide")

# ---------- Firestore master list helpers ----------
_db, _ = init_firebase()

from functools import lru_cache

ALLOWED_RX_KEYS = {
    "med", "dose_text", "dosage_unit", "frequency",
    "duration_days", "instructions", "dosage_unit_sel"
}

def _sanitize_item(it: dict) -> dict:
    return {k: (it.get(k) or "") for k in ALLOWED_RX_KEYS}


@lru_cache(maxsize=1)
def _med_label_map() -> dict:
    m = {}
    for d in _db.collection("common_meds").stream():
        doc = d.to_dict() or {}
        k = (doc.get("key") or d.id or "").strip()
        v = (doc.get("label") or "").strip()
        if k and v:
            m[k] = v
    return m

def label_for_key(k: str) -> str:
    if not k: return ""
    return _med_label_map().get(k, k.replace("_", " ").title())

def list_meds_fs() -> List[str]:
    docs = _db.collection("common_meds").order_by("key").stream()
    out = []
    for d in docs:
        data = d.to_dict() or {}
        key = (data.get("key") or d.id).strip()
        out.append(key)
    return out

def add_med_fs(key: str) -> bool:
    try:
        _db.collection("common_meds").document(key).set({"key": key}, merge=True)
        return True
    except Exception:
        return False

# ---------- helpers ----------
def get_pid() -> str | None:
    qp = st.query_params
    if "pid" in qp and qp["pid"]:
        return qp["pid"]
    return st.session_state.get("pid")

def parse_brand(med: str) -> str:
    parts = med.split("_", 2)
    return parts[1] if len(parts) >= 2 else med

def pretty(med: str) -> str:
    return med.replace("_", " ").title()

def dropdown_textbox(label: str, key_base: str, options: List[str], placeholder: str = "", initial: str = "") -> str:
    sel_key = f"{key_base}_sel"
    txt_key = f"{key_base}_txt"
    if sel_key not in st.session_state:
        if initial and initial in options:
            st.session_state[sel_key] = initial
            st.session_state[txt_key] = ""
        else:
            st.session_state[sel_key] = "Custom"
            st.session_state[txt_key] = initial or ""
    choice = st.selectbox(label, options, key=sel_key, label_visibility="collapsed")
    if choice == "Custom":
        val = st.text_input(" ", value=st.session_state.get(txt_key, ""), key=txt_key, placeholder=placeholder, label_visibility="collapsed")
        return val.strip()
    else:
        st.session_state[txt_key] = ""
        return choice

# ---------- constants ----------
DOSAGE_UNITS = ["mg", "ml", "drops", "puff", "sachet", "IU"]
DOSE_OPTIONS = ["Custom", "0.5", "1.0", "1.5", "2.0", "5.0", "10.0"]
FREQ_OPTIONS = ["Custom", "1", "2", "3", "4", "OD", "BD", "TDS", "QID", "HS", "PRN"]
DUR_OPTIONS  = ["Custom", "3", "5", "7", "10", "14"]

# ---------- state ----------
if "selected_meds" not in st.session_state:
    st.session_state.selected_meds = []
if "rx_meds" not in st.session_state:
    st.session_state["rx_meds"] = []

pid = get_pid()
if not pid:
    st.error("No patient selected.")
    st.stop()

# optional: show patient name
pdoc = get_patient(pid) or {}
st.title(f"Medication — Patient: {pdoc.get('name','')}")

# Load master list (Firestore)
master_meds = list_meds_fs()

# Prefill from today’s visit
visit_id = get_today().strftime("%d%m%Y")
visit = ensure_visit(pid, visit_id, defaults={"date": get_today().isoformat()})

existing_bundle = visit.get("medications", {}) if isinstance(visit.get("medications", {}), dict) else {}
existing_items: List[Dict[str, Any]] = existing_bundle.get("items", [])
existing_map = {it.get("med"): it for it in existing_items if isinstance(it, dict)}
existing_remarks = existing_bundle.get("remarks", "")

# Preselect previously saved meds that are in master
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
    c1, c2, c3, c4, c5 = st.columns([4, 2, 1.2, 2, 2])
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
            chk = st.checkbox(label_for_key(med), key=f"chk_{med}", value=checked_default)


        if chk:
            if med not in st.session_state.selected_meds:
                st.session_state.selected_meds.append(med)

            with c2:
                dose_text = dropdown_textbox(" ", key_base=f"dose_{med}", options=DOSE_OPTIONS, placeholder="e.g., 5 / 10", initial=str(old.get("dose_text") or ""))

            with c3:
                unit_prev = old.get("dosage_unit") or old.get("dosage_unit_sel")
                idx_unit = DOSAGE_UNITS.index(unit_prev) if unit_prev in DOSAGE_UNITS else 0
                sel_unit = st.selectbox(" ", DOSAGE_UNITS, index=idx_unit, key=f"unit_sel_{med}", label_visibility="collapsed")

            with c4:
                freq_val = dropdown_textbox(" ", key_base=f"freq_{med}", options=FREQ_OPTIONS, placeholder="e.g., 1 / 2 / OD / PRN", initial=str(old.get("frequency") or ""))

            with c5:
                dur_val = dropdown_textbox(" ", key_base=f"dur_{med}", options=DUR_OPTIONS, placeholder="days (e.g., 5 / 7 / 10)", initial=str(old.get("duration_days") or ""))

            pad, instr_col = st.columns([0.25, 4.75])
            with instr_col:
                instr = st.text_area("Special instructions", value=old.get("instructions", ""), key=f"instr_{med}", height=70, placeholder="e.g., after food / at bedtime / avoid driving")

            label = label_for_key(med)
            payload_items.append(_sanitize_item({
                "med": label,
                "dose_text": dose_text,
                "dosage_unit": sel_unit,
                "frequency": freq_val,
                "duration_days": dur_val,
                "instructions": instr.strip(),
                "dosage_unit_sel": sel_unit,
            }))


            st.markdown("---")
        else:
            if med in st.session_state.selected_meds:
                st.session_state.selected_meds.remove(med)

# Keep latest payload in session
st.session_state["rx_meds"] = payload_items

# ---------- Add medication to master ----------
st.subheader("Add Medication to Master List")
with st.form("add_med_form", clear_on_submit=True):
    new_med = st.text_input("New medication (format: formulation_brand_strength)", placeholder="e.g., tab_dolo_625")
    submitted_add = st.form_submit_button("Add medication")
    if submitted_add:
        if not re.match(r"^[^_]+_[^_]+_[^_]+$", new_med.strip()):
            st.error("Use pattern: formulation_brand_strength (exactly two underscores).")
        else:
            ok = add_med_fs(new_med.strip())
            if ok:
                st.success(f"Added: {new_med.strip()}")
                st.rerun()
            else:
                st.error("Failed to add medication.")

st.divider()

# ---------- Remarks + Save ----------
remarks = st.text_area("Remarks (prints at end of prescription)", value=existing_remarks, height=100, key="remarks_box")

def _sanitize_item(it: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "med": it.get("med", ""),                      # label only
        "dose_text": it.get("dose_text", ""),
        "dosage_unit": it.get("dosage_unit", ""),
        "frequency": it.get("frequency", ""),
        "duration_days": it.get("duration_days", ""),
        "instructions": it.get("instructions", "").strip(),
        "dosage_unit_sel": it.get("dosage_unit_sel", ""),
    }

if st.button("💾 Save and go to Prescription"):
    clean_items = [_sanitize_item(x) for x in st.session_state.get("rx_meds", [])]

    patch = {
        "date": get_today().isoformat(),
        "medications": {
            "items": clean_items,          # ← only allowed fields
            "remarks": remarks.strip(),
        }
    }
    save_visit(pid, visit_id, patch)      # ensure this performs a full overwrite of 'medications'
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    st.switch_page("pages/5_Prescription.py")

