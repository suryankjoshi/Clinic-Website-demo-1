# pages/5_Prescription.py — Generate via Google Docs (OAuth) + Preview + Upload (patients/{name}/visits/{date}/...)

from pathlib import Path
from datetime import datetime
import re
import base64
import streamlit as st
import io
import fitz  # PyMuPD
from services.date_utils import get_today, TEST_MODE
from services.db_adapter import get_patient, ensure_visit  # Firestore-backed adapter
from services.storage_adapter import upload_prescription_pdf
from services.prescription_generate import generate_prescription_pdf
from services.firebase_init import init_firebase

st.set_page_config(page_title="Prescription", layout="wide")
st.title("Prescription")

_db, _bucket = init_firebase()

def _fmt_age(p) -> str:
    a = p.get("age") or {}
    y = int(a.get("years") or 0); m = int(a.get("months") or 0); d = int(a.get("days") or 0)
    if y: return f"{y}y {m}m"
    if m: return f"{m}m {d}d"
    return f"{d}d"

def _fmt_weight(w) -> str:
    if not w: return ""
    kg = w.get("kg"); g = w.get("g")
    if kg and g: return f"{kg} kg {int(g)} g"
    if kg: return f"{kg} kg"
    if g: return f"{int(g)} g"
    return ""

def _kv_list_from_dict(d: dict | None):
    if not d: return []
    return [{"label": str(k).replace("_"," ").title(), "value": str(v)} for k, v in d.items()]

def _kv_list_from_parent_children(symptoms: dict[str, list[str]] | None):
    if not symptoms: return []
    out = []
    for parent, children in symptoms.items():
        child_txt = ", ".join([c.replace("_"," ").title() for c in (children or [])])
        out.append({"label": parent.replace("_"," ").title(), "value": child_txt})
    return out

# replace existing render_pdf_from_storage with this:
def render_pdf_from_storage(path: str):
    blob = _bucket.blob(path)
    pdf_bytes = blob.download_as_bytes()

    # Render each page to PNG (works on iPad/Chrome reliably)
    imgs = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        for page in doc:
            pix = page.get_pixmap(dpi=144)  # crisp but lightweight
            imgs.append(io.BytesIO(pix.tobytes("png")))

    for i, img in enumerate(imgs, 1):
        st.image(img, caption=f"Page {i}", use_container_width=True)

    st.download_button("Download PDF", data=pdf_bytes,
                       file_name=path.split("/")[-1], mime="application/pdf")


def get_pid() -> str | None:
    return st.session_state.get("pid") or st.query_params.get("pid")

pid = get_pid()
if not pid:
    st.error("No patient selected."); st.stop()

patient = get_patient(pid)
if not patient:
    st.error("Patient not found."); st.stop()

visit_dt = get_today()
visit_id = visit_dt.strftime("%d%m%Y")  # DDMMYYYY
visit = ensure_visit(pid, visit_id, defaults={"date": visit_dt.isoformat()})

raw_date = visit.get("date") or patient.get("created_at") or get_today().isoformat()
try:
    visit_date = datetime.fromisoformat(str(raw_date).replace("Z","")).strftime("%d-%m-%Y")
except Exception:
    visit_date = str(raw_date)

patient_block = {
    "name": patient.get("name",""),
    "age": _fmt_age(patient),
    "sex": patient.get("sex",""),
    "weight": _fmt_weight(patient.get("weight")),
    "height": (f"{patient.get('height_cm')} cm" if patient.get("height_cm") is not None else ""),
    "head_circ": (f"{patient.get('head_circumference_cm')} cm" if patient.get("head_circumference_cm") is not None else ""),
}

exam_findings = (
    _kv_list_from_parent_children(visit.get("symptoms")) +
    _kv_list_from_dict(visit.get("findings"))
)

sym_notes = visit.get("symtoms_notes") or visit.get("symptoms_notes") or {}
if isinstance(sym_notes, dict):
    def _normalize(k: str) -> str:
        return (k or "").strip().lower().replace(" ", "_")
    notes_norm = {_normalize(k): (v or "") for k, v in sym_notes.items()}
    for item in exam_findings:
        lab = item.get("label") or ""
        note = notes_norm.get(_normalize(lab))
        if note:
            v = (item.get("value") or "").strip()
            item["value"] = f"{v}: {note}" if v else note

investigations = _kv_list_from_dict(visit.get("investigations"))

meds_block = visit.get("medications") or {}
meds = []
for it in meds_block.get("items", []):
    unit = it.get("dosage_unit_sel") or it.get("dosage_unit") or ""
    dose = f"{it.get('dose_text','')}{(' ' + unit) if unit else ''}".strip()
    dur  = str(it.get("duration_days") or "")
    dur_txt = f"{dur} days" if dur else ""
    name = str(it.get("med") or "").strip()  # already a LABEL
    meds.append({
        "label": name,
        "dose": dose,
        "freq": str(it.get("frequency") or ""),
        "duration": dur_txt,
        "instructions": str(it.get("instructions") or "")
    })

extras = {
    "symptoms_important": visit.get("symptoms_important",""),
    "symptoms_extra": visit.get("symptoms_extra",""),
    "findings_notes": visit.get("findings_notes",""),
    "investigations_notes": visit.get("investigations_notes",""),
    "results_text": visit.get("results_text",""),
    "remarks": (visit.get("medications") or {}).get("remarks",""),
}

patient_map = {
    "name": patient.get("name",""),
    "age": patient_block["age"],
    "weight": patient_block["weight"],
    "sex": patient_block["sex"],
    "head_circ": patient_block["head_circ"],
    "height": patient_block["height"],
}
visit_map = {"date": visit_date}

pdf_path_str = generate_prescription_pdf(
    patient=patient_map,
    visit=visit_map,
    exam_findings=exam_findings,
    investigations=investigations,
    medications=meds,
    extras=extras,
    keep_google_copy=False,
)
pdf_path = Path(pdf_path_str)

st.subheader("Preview")
if pdf_path.exists() and pdf_path.stat().st_size > 0:
    # read local PDF
    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    # upload to Firebase Storage (patients/{name}/visits/{DDMMYYYY}/prescription/{name_DDMMYYYY}.pdf)
    patient_name = patient.get("name") or "patient"
    up = upload_prescription_pdf(patient_name, visit_id, pdf_bytes)

    st.success(f"UPLOADED TO → {up['path']}")

    # render from cloud (base64 iframe + download button)
    render_pdf_from_storage(up["path"])
else:
    st.warning("PDF not created. Re-run after confirming Google OAuth, template ID, and token permissions.")

