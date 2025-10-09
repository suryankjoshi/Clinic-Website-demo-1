# services/prescription_generate.py

import os, json
from functools import lru_cache
from datetime import date
from typing import List, Dict
from .google_docs_ops import copy_template, replace_tokens, export_pdf, delete_file, OUTPUT_DIR
import streamlit as st


MED_FS_COLLECTION = os.getenv("MED_FS_COLLECTION", "common_meds")
TEMPLATE_ID = st.secrets["GOOGLE_DOCS_TEMPLATE_ID"]

@lru_cache(maxsize=1)
def _key_to_label() -> dict:
    """Build {key: label} from Firestore collection where each doc has fields: key, label."""
    try:
        from services.firebase_init import init_firebase
        db, _ = init_firebase()
        mapping = {}
        for doc in db.collection(MED_FS_COLLECTION).stream():
            d = doc.to_dict() or {}
            k = (d.get("key") or doc.id or "").strip()
            v = (d.get("label") or "").strip()
            if k and v:
                mapping[k] = v
        return mapping
    except Exception:
        return {}

def _label_for_key(key: str | None) -> str:
    return _key_to_label().get((key or "").strip(), "")

def _meds_block(meds: list[dict]) -> str:
    if not meds: return "None"
    chunks = []
    for m in meds:
        key  = (m.get("key") or m.get("drug") or m.get("med") or "").strip()
        name = (_label_for_key(key)                          # 1) Firestore collection
                or (m.get("label") or "").strip()            # 2) explicit label (if you sent one)
                or key.replace("_"," ").title())             # 3) fallback
        dose = (m.get("dose") or "").strip()
        freq = (m.get("freq") or "").strip()
        dur  = (m.get("duration") or "").strip()
        inst = (m.get("instructions") or "").strip()
        line1 = "• " + " — ".join([x for x in [name, dose, freq, dur] if x])
        chunks.append(f"{line1}\n{inst}" if inst else line1)
    return "\n\n".join(chunks)
# ----------------------------------------------------------------------

def _bullets(items: List[Dict]) -> str:
    if not items: return "None"
    lines = []
    for it in items:
        lab = (it.get("label") or "").strip()
        val = (it.get("value") or it.get("note") or it.get("notes") or "").strip()
        lines.append(f"• {lab}: {val}" if val else f"• {lab}")
    return "\n".join(lines)

def _meds_block(meds: list[dict]) -> str:
    if not meds: return "None"
    chunks = []
    for m in meds:
        key  = (m.get("drug") or m.get("med") or m.get("key") or "").strip()
        name = (m.get("label") or "").strip() or _label_for_key(key) or key.replace("_"," ").title()
        dose = (m.get("dose") or "").strip()
        freq = (m.get("freq") or "").strip()
        dur  = (m.get("duration") or "").strip()
        inst = (m.get("instructions") or "").strip()
        line1 = "• " + " — ".join([x for x in [name, dose, freq, dur] if x])
        chunks.append(f"{line1}\n{inst}" if inst else line1)
    return "\n\n".join(chunks)

def generate_prescription_pdf(
    patient: Dict, visit: Dict,
    exam_findings: List[Dict], investigations: List[Dict],
    medications: List[Dict], extras: Dict,
    keep_google_copy: bool = False,
) -> str:
    new_name = f"Prescription - {patient.get('name','Unknown')} - {date.today().isoformat()}"
    # put the working copy in the Shared Drive folder if provided
    doc_id = copy_template(TEMPLATE_ID, new_name, parent_folder_id=OUTPUT_FOLDER_ID)

    repl = {
        "VISIT_DATE": visit.get("date") or date.today().isoformat(),
        "PATIENT_NAME": patient.get("name",""),
        "PATIENT_AGE": str(patient.get("age","")),
        "PATIENT_WEIGHT": str(patient.get("weight","")),
        "PATIENT_SEX": patient.get("sex",""),
        "HEAD_CIRC": str(patient.get("head_circ","")),
        "HEIGHT": str(patient.get("height","")),
        "EXAM_FINDINGS_BLOCK": _bullets(exam_findings),
        "SYMPTOMS_IMPORTANT_LINE": f"Important: {extras.get('symptoms_important','')}" if extras.get("symptoms_important") else "",
        "SYMPTOMS_EXTRA_LINE": f"Additional: {extras.get('symptoms_extra','')}" if extras.get("symptoms_extra") else "",
        "FINDINGS_NOTES_LINE": f"Findings notes: {extras.get('findings_notes','')}" if extras.get("findings_notes") else "",
        "INVESTIGATIONS_BLOCK": _bullets(investigations),
        "INVESTIGATIONS_NOTES_LINE": f"Notes: {extras.get('investigations_notes','')}" if extras.get("investigations_notes") else "",
        "RESULTS_TEXT_LINE": f"Results: {extras.get('results_text','')}" if extras.get("results_text") else "",
        "MEDICATIONS_BLOCK": _meds_block(medications),
        "REMARKS_LINE": f"Remarks: {extras.get('remarks','')}" if extras.get("remarks") else "",
    }

    replace_tokens(doc_id, repl)

    safe = (patient.get("name","Unknown")).replace("/", "-")
    out_path = f"{OUTPUT_DIR}/Prescription-{safe}-{date.today().isoformat()}"
    pdf_path = export_pdf(doc_id, out_path)

    if not keep_google_copy:
        try:
            delete_file(doc_id)   # moves to trash
            empty_trash()         # permanently clears trash to avoid quota buildup
        except Exception:
            pass

    return pdf_path
