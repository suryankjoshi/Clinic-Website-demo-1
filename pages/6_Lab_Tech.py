# pages/6_Lab_Upload.py — Batch upload by filename only
# Expects files named: <patient name>_<DDMMYYYY>.pdf
# Saves to: patients/{Patient_Name}/visits/{DDMMYYYY}/labreport/{Patient_Name_DDMMYYYY}.pdf

import re
import streamlit as st
from services.storage_adapter import upload_lab_pdf

st.set_page_config(page_title="🧪 Lab Report Upload (Batch)", layout="wide")
st.title("🧪 Batch Lab Report Upload")

files = st.file_uploader(
    "Drop PDFs named as <patient name>_<DDMMYYYY>.pdf",
    type=["pdf"],
    accept_multiple_files=True,
    label_visibility="collapsed",
)

if st.button("Upload All", type="primary") and files:
    ok, skipped = 0, 0
    for f in files:
        m = re.match(r"^(?P<name>.+)_(?P<date>\d{8})\.pdf$", f.name, flags=re.IGNORECASE)
        if not m:
            skipped += 1
            st.warning(f"Skipped: {f.name} (filename must be '<name>_<DDMMYYYY>.pdf')")
            continue

        patient_name = m.group("name").strip()
        visit_ddmmyyyy = m.group("date")
        final_filename = f"{re.sub(r'[^A-Za-z0-9]+', '_', patient_name).strip('_')}_{visit_ddmmyyyy}.pdf"

        try:
            f.seek(0)
            pdf_bytes = f.read()  # <-- use bytes, not memoryview
            res = upload_lab_pdf(patient_name, visit_ddmmyyyy, final_filename, pdf_bytes)
            ok += 1
            st.success(f"Uploaded: {res['path']}")
        except Exception as e:
            skipped += 1
            st.error(f"Failed: {f.name} ({e})")

    st.info(f"Done. Uploaded: {ok}  •  Skipped: {skipped}")
