# pages/5_Prescription.py
import io
from pathlib import Path
from datetime import datetime, date
import os
import tempfile
import time
import streamlit as st
from docxtpl import DocxTemplate
from docx2pdf import convert  # uses Microsoft Word
import fitz  # PyMuPDF
import base64

from services.date_utils import get_today, TEST_MODE


# ----------------- EDIT THESE TWO FULL PATHS -----------------
TEMPLATE_PATH = r"C:\Users\surya\Desktop\Clinic_Website_1\data\Final Template.docx"
OUTPUT_DIR    = r"C:\Users\surya\Desktop\Clinic_Website_1\out\prescriptions"
# -------------------------------------------------------------

st.set_page_config(page_title="Prescription", layout="wide")
st.title("Prescription")


def get_patient_data() -> dict:
    """
    Load the fresh patient record using st.session_state['pid'] (or query param 'pid').
    """
    import json
    from pathlib import Path
    import streamlit as st

    pid = st.session_state.get("pid") or st.query_params.get("pid")
    if not pid:
        st.error("No patient selected. Missing both session_state['pid'] and query param 'pid'].")
        st.stop()

    p = Path("data/patients") / f"{pid}.json"
    if not p.exists():
        st.error(f"Patient JSON not found for pid={pid} at:\n{p}")
        st.stop()

    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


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
    return [{"label": str(k), "value": str(v)} for k, v in d.items()]

def _select_todays_visit(p: dict) -> dict:
    # today = date.today().isoformat()
    today = get_today().isoformat()
    hist = p.get("examination_history") or []
    by_date = {h.get("date"): h for h in hist if "date" in h}
    return by_date.get(today) or (hist[0] if hist else {})

def _build_context(p: dict) -> tuple[dict, str]:
    visit = _select_todays_visit(p)

    patient = {
        "name": p.get("name") or "",
        "age": _fmt_age(p),
        "sex": p.get("sex") or "",
        "weight": _fmt_weight(p.get("weight")),
        "height": f"{p.get('height_cm')} cm" if p.get("height_cm") is not None else "",
        "head_circ": f"{p.get('head_circumference_cm')} cm" if p.get("head_circumference_cm") is not None else "",
    }

    raw_date = visit.get("date") or p.get("created_at") or date.today().isoformat()
    try:
        visit_date = datetime.fromisoformat(str(raw_date).replace("Z","")).strftime("%d-%m-%Y")
    except Exception:
        visit_date = str(raw_date)

    exam_findings = _kv_list_from_dict(visit.get("symptoms")) + _kv_list_from_dict(visit.get("findings"))
    investigations = _kv_list_from_dict(visit.get("investigations"))

    meds_block = visit.get("medications") or {}
    meds = []
    for it in meds_block.get("items", []):
        unit = it.get("dosage_unit_sel") or it.get("dosage_unit") or ""
        dose = f"{it.get('dose_text','')}{(' ' + unit) if unit else ''}".strip()
        dur = (it.get("duration_days") or "")
        dur = f"{dur} days" if str(dur) else ""
        meds.append({
            "drug": str(it.get("med") or ""),
            "dose": dose,
            "freq": str(it.get("frequency") or ""),
            "duration": dur,
            "instructions": str(it.get("instructions") or "")
        })

    context = {
        "visit_date": visit_date,
        "patient": patient,
        "exam_findings": exam_findings,
        "symptoms_important": visit.get("symptoms_important") or "",
        "symptoms_extra": visit.get("symptoms_extra") or "",
        "findings_notes": visit.get("findings_notes") or "",
        "investigations": investigations,
        "investigations_notes": visit.get("investigations_notes") or "",
        "results_text": visit.get("results_text") or "",
        "medications": meds,
        "remarks": meds_block.get("remarks") or "",
        "advice": "",
    }
    return context, (visit.get("date") or date.today().isoformat())

def render_docx_temp(template_path: str, ctx: dict) -> Path:
    """Render the template to a temporary .docx and return its path (caller deletes)."""
    # NamedTemporaryFile must be closed before Word can reopen it on Windows
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
    tmp_path = Path(tmp.name)
    tmp.close()

    doc = DocxTemplate(template_path)
    doc.render(ctx)
    doc.save(str(tmp_path))
    return tmp_path


def export_pdf(docx_path: Path, out_pdf: Path):
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    # capture old mtime (if any), then remove the file
    old_mtime = out_pdf.stat().st_mtime if out_pdf.exists() else None
    if out_pdf.exists():
        try:
            out_pdf.unlink()
        except Exception:
            pass

    try:
        from win32com.client import DispatchEx, gencache, constants
        gencache.EnsureDispatch("Word.Application")
        word = DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(
            FileName=str(docx_path),
            ReadOnly=True,
            AddToRecentFiles=False,
            ConfirmConversions=False,
        )
        try:
            doc.ExportAsFixedFormat(
                OutputFileName=str(out_pdf),
                ExportFormat=constants.wdExportFormatPDF,
                OpenAfterExport=False,
            )
        finally:
            doc.Close(False)
            word.Quit()

        # --- wait until the file is actually updated ---
        deadline = time.time() + 5.0  # up to 5s
        while time.time() < deadline:
            if out_pdf.exists() and out_pdf.stat().st_size > 0:
                if old_mtime is None or out_pdf.stat().st_mtime != old_mtime:
                    break
            time.sleep(0.15)

    except Exception as e:
        st.error(f"PDF export failed: {e}")


def render_pdf_inline(pdf_path: Path, height: int = 800):
    with open(pdf_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    st.markdown(
        f"""
        <iframe
            src="data:application/pdf;base64,{b64}#toolbar=1&navpanes=1&scrollbar=1"
            width="100%"
            height="{height}px"
            style="border:none;"
        ></iframe>
        """,
        unsafe_allow_html=True,
    )

# ========= Execute on page load (no buttons) =========
# after building context
pdata = get_patient_data()
ctx, visit_iso = _build_context(pdata)

patient_name_safe = (pdata.get("name") or "patient").replace(" ", "_")

try:
    # if visit_iso is ISO string, parse it
    visit_date_obj = datetime.fromisoformat(str(visit_iso).replace("Z", "")).date()
except Exception:
    # fallback to today's date (this will respect TEST_MODE if enabled)
    visit_date_obj = get_today()

visit_ddmmyyyy = visit_date_obj.strftime("%d%m%Y")

base = f"{patient_name_safe}_{visit_ddmmyyyy}"
out_dir = Path(OUTPUT_DIR)
pdf_path  = out_dir / f"{base}.pdf"


# render to temp DOCX, export to PDF, then delete the temp DOCX
tmp_docx = render_docx_temp(TEMPLATE_PATH, ctx)
try:
    export_pdf(tmp_docx, pdf_path)
finally:
    try:
        os.unlink(tmp_docx)
    except Exception:
        pass


st.subheader("Preview")
if pdf_path.exists() and pdf_path.stat().st_size > 0:
    render_pdf_inline(pdf_path, height=820)
    st.success(f"SAVED PDF → {pdf_path}")
else:
    st.warning("PDF not created. Check Microsoft Word is installed/activated and the template path is correct.")
    
   