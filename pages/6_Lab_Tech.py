# pages/6_Lab_Upload.py

import os
import re
import json
import glob
import base64
from pathlib import Path
from datetime import date
import streamlit as st

# -----------------------
# Config / Paths
# -----------------------
PRESCRIPTIONS_DIR = Path(r"C:\Users\surya\Desktop\Clinic_Website_1\out\prescriptions")
LAB_REPORTS_DIR = Path(r"C:\Users\surya\Desktop\Clinic_Website_1\out\lab_reports")           # <- dir variable
DUMMY_PATIENTS_PATH = Path(r"C:\Users\surya\Desktop\Clinic_Website_1\data\index.json") # optional; only to canonicalize folder name

# -----------------------
# Utilities
# -----------------------
def get_today():
    # Always defer to shared util (handles test mode internally)
    try:
        from services.date_utils import get_today as _get_today
        return _get_today()
    except Exception:
        return date.today()

def ddmmyyyy(d: date) -> str:
    return f"{d.day:02d}{d.month:02d}{d.year}"

def dd_mm_yyyy(d: date) -> str:
    return f"{d.day:02d}-{d.month:02d}-{d.year}"

def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)

def normalize_key(s: str) -> str:
    # case-insensitive + space-insensitive
    return re.sub(r"\s+", "", (s or "").strip().lower())

def load_patient_name_map() -> dict:
    """
    Returns {normalized_key: canonical_display_name}
    Tries to read from DUMMY_PATIENTS_PATH; if missing, returns {}.
    """
    try:
        with open(DUMMY_PATIENTS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}

    names = set()
    if isinstance(data, list):
        for obj in data:
            if isinstance(obj, dict):
                name = obj.get("name") or obj.get("full_name") or obj.get("patient_name")
                if name:
                    names.add(name)
            elif isinstance(obj, str):
                names.add(obj)
    elif isinstance(data, dict):
        for v in data.values():
            if isinstance(v, dict):
                name = v.get("name") or v.get("full_name") or v.get("patient_name")
                if name:
                    names.add(name)

    return {normalize_key(n): n for n in names}

def parse_name_and_date(filename: str):
    """
    Accepts '<name>_<ddmmyyyy>.ext'
    Returns (raw_name, date_str or None) or (None, None) if not matched.
    """
    stem = Path(filename).stem
    m = re.match(r"^(?P<name>.+)_(?P<date>\d{8})$", stem)
    if not m:
        return None, None
    return m.group("name").strip(), m.group("date")

def canonical_patient_folder(raw_name: str, patient_map: dict) -> str:
    key = normalize_key(raw_name)
    return patient_map.get(key, raw_name.strip())

def save_uploaded_file(upload, target_folder: Path) -> Path:
    ensure_dir(target_folder)
    out_path = target_folder / upload.name
    # override on clash
    with open(out_path, "wb") as f:
        f.write(upload.getbuffer())
    return out_path

def render_pdf_inline(pdf_path: Path, height: int = 520):
    try:
        with open(pdf_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        st.markdown(
            f"""
            <iframe
                src="data:application/pdf;base64,{b64}"
                width="100%"
                height="{height}px"
                style="border:none;"
            ></iframe>
            """,
            unsafe_allow_html=True,
        )
    except Exception as e:
        st.info(f"Could not preview: {pdf_path.name} ({e})")

def find_todays_prescriptions(prescriptions_root: str, today_ddmmyyyy: str):
    root = Path(prescriptions_root)
    candidates = list(root.rglob("*.pdf"))  # recursive
    seen = set()
    per_patient = {}

    for fp in candidates:
        stem = fp.stem  # e.g., "John_Doe_02102025"
        if not stem.lower().endswith(f"_{today_ddmmyyyy}"):
            continue
        key_path = fp.resolve()
        if key_path in seen:
            continue
        seen.add(key_path)

        patient = re.sub(rf"_{today_ddmmyyyy}$", "", stem, flags=re.IGNORECASE)
        # keep the latest file per patient (by mtime)
        cur = per_patient.get(patient)
        if (cur is None) or (fp.stat().st_mtime > cur.stat().st_mtime):
            per_patient[patient] = fp

    # return one entry per patient, sorted by patient name
    return sorted([(p, per_patient[p]) for p in per_patient.keys()], key=lambda x: x[0].lower())



# -----------------------
# UI
# -----------------------
st.set_page_config(page_title="Lab Upload", page_icon="🧪", layout="wide")
st.title("🧪 Lab Report Upload")

# Ensure base dirs
ensure_dir(Path(PRESCRIPTIONS_DIR))
ensure_dir(Path(LAB_REPORTS_DIR))

# Load patient map for canonical folder naming (optional)
patient_map = load_patient_name_map()

today = get_today()
today_ddmmyyyy = ddmmyyyy(today)      # for filename matching
today_display = dd_mm_yyyy(today)     # for header display

# ------------- Upload Section -------------
st.subheader("Upload Reports (PDF or DOCX)")
st.caption("Filename format: `<patient_name>_<ddmmyyyy>.(pdf|docx)`  •  Example: `John Doe_02102025.pdf`")

uploads = st.file_uploader(
    "Select one or more files",
    type=["pdf", "docx"],
    accept_multiple_files=True,
    label_visibility="collapsed",
)

if uploads:
    for upl in uploads:
        raw_name, date_part = parse_name_and_date(upl.name)
        if raw_name is None:
            # accept even if pattern doesn't match; save at root LAB_REPORTS_DIR
            saved = save_uploaded_file(upl, Path(LAB_REPORTS_DIR))
            st.success(f"Saved: {saved.name}")
            continue

        # folder under canonical patient name (case/space-insensitive match)
        folder_name = canonical_patient_folder(raw_name, patient_map)
        target_folder = Path(LAB_REPORTS_DIR) / folder_name
        saved = save_uploaded_file(upl, target_folder)
        st.success(f"Saved: {folder_name}/{saved.name}")

st.markdown("---")


# ------------- Today's Prescriptions (read-only) -------------
st.subheader(f"Today's Prescriptions ({today_display})")

presc = find_todays_prescriptions(PRESCRIPTIONS_DIR, today_ddmmyyyy)
if not presc:
    st.info("No prescriptions found for today.")
else:
    for patient_name, pdf_path in presc:
        with st.container(border=True):
            st.markdown(f"**{patient_name}**")
            render_pdf_inline(pdf_path, height=480)

