# pages/3_Prescription.py
import io
import os
import datetime as dt
import tempfile
from pathlib import Path

import streamlit as st
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm

# swap later (from services import db_firebase as db)
from services import db_dummy as db

st.set_page_config(page_title="Prescription", page_icon="🧾", layout="centered")

TEMPLATE_PATH = "data/Prescription_template.docx"  # your .docx template
HEADER_WIDTH_MM = 180

# ---------- helpers ----------
def get_pid() -> str | None:
    qp = st.query_params
    if "pid" in qp and qp["pid"]:
        return qp["pid"]
    return st.session_state.get("pid")

def get_visit_id() -> str | None:
    qp = st.query_params
    if "visit_id" in qp and qp["visit_id"]:
        return qp["visit_id"]
    return st.session_state.get("visit_id")

def _age_from_dob(dob_iso: str | None) -> str:
    if not dob_iso:
        return ""
    try:
        dob = dt.date.fromisoformat(dob_iso)
        today = dt.date.today()
        years = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        return str(years)
    except Exception:
        return ""

def _line_items(items):
    if not items:
        return []
    out = []
    for it in items:
        name = (it.get("name") or "").strip()
        notes = (it.get("notes") or "").strip()
        if name or notes:
            out.append({"name": name, "notes": notes})
    return out

def _meds_rows(meds):
    if not meds:
        return []
    rows = []
    for m in meds:
        row = {
            "drug": (m.get("drug") or "").strip(),
            "dose": (m.get("dose") or "").strip(),
            "route": (m.get("route") or "").strip(),
            "freq": (m.get("freq") or "").strip(),
            "days": (m.get("days") or "").strip(),
            "notes": (m.get("notes") or "").strip(),
        }
        # keep only rows with at least a drug name or dose
        if row["drug"] or row["dose"]:
            rows.append(row)
    return rows

def _safe(ctx: dict, key: str, value):
    """Only keep fields that actually have data (non-empty)."""
    if isinstance(value, list):
        if value:  # non-empty list
            ctx[key] = value
    else:
        if value is not None and str(value).strip() != "":
            ctx[key] = value

def build_context(pid: str, visit_id: str):
    patient = db.get_patient(pid) or {}
    visit = db.get_visit(pid, visit_id) or {}

    ctx = {}

    # Demographics (ONLY if present)
    _safe(ctx, "name", patient.get("name"))
    age = _age_from_dob(patient.get("dob"))
    _safe(ctx, "age", age)
    _safe(ctx, "sex", patient.get("sex"))

    # Prefer visit weight, else patient baseline
    _safe(ctx, "weight", visit.get("weight") or patient.get("weight"))

    # Visit date
    visit_date_iso = visit.get("timestamp") or visit.get("visit_date")
    if not visit_date_iso:
        visit_date_iso = dt.datetime.now().isoformat()
    try:
        visit_dt = dt.datetime.fromisoformat(visit_date_iso.replace("Z", "+00:00"))
    except Exception:
        visit_dt = dt.datetime.now()
    _safe(ctx, "visit_date", visit_dt.strftime("%d %b %Y"))

    # Sections (one line per item; keep only if non-empty)
    _safe(ctx, "symptoms", _line_items(visit.get("symptoms")))
    _safe(ctx, "examination_findings", _line_items(visit.get("examination_findings")))
    _safe(ctx, "investigations_advised", _line_items(visit.get("investigations_advised")))

    # Diagnoses / advice / followup
    _safe(ctx, "diagnoses", visit.get("diagnoses"))
    _safe(ctx, "advice", visit.get("advice"))
    _safe(ctx, "followup_date", visit.get("followup_date"))

    # Medications (table rows; only if any)
    _safe(ctx, "meds", _meds_rows(visit.get("medications")))

    # Doctor details
    _safe(ctx, "doctor_name", visit.get("doctor_name") or patient.get("doctor_name"))
    _safe(ctx, "reg_no", visit.get("reg_no") or patient.get("reg_no"))

    # Optional clinic header image
    header_path = (visit.get("clinic_header") or patient.get("clinic_header") or "").strip()
    if header_path and Path(header_path).exists():
        ctx["_header_img_path"] = header_path

    return ctx

def render_docx(template_path: str, out_path: str, context: dict):
    tpl = DocxTemplate(template_path)
    # Add header image only if present
    if context.get("_header_img_path"):
        context["header_image"] = InlineImage(tpl, context["_header_img_path"], width=Mm(HEADER_WIDTH_MM))
    tpl.render(context)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    tpl.save(out_path)

def convert_docx_to_pdf(input_path: str, output_path: str) -> bool:
    # 1) Try docx2pdf (MS Word on Windows)
    try:
        from docx2pdf import convert
        convert(input_path, output_path)
        return Path(output_path).exists()
    except Exception:
        pass
    # 2) LibreOffice headless
    try:
        out_dir = str(Path(output_path).parent.resolve())
        import subprocess
        cmd = ["soffice", "--headless", "--convert-to", "pdf", "--outdir", out_dir, str(Path(input_path).resolve())]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        produced = Path(out_dir) / (Path(input_path).stem + ".pdf")
        if produced.exists():
            Path(output_path).unlink(missing_ok=True)
            produced.replace(output_path)
            return True
    except Exception:
        pass
    return False

def make_filename(name: str | None, dt_str: str) -> str:
    safe = "".join(c for c in (name or "Patient") if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
    return f"Prescription_{safe}_{dt_str}.pdf"

# ---------- UI ----------
st.title("Prescription")

pid = get_pid()
visit_id = get_visit_id()
if not pid or not visit_id:
    st.error("Missing patient or visit.")
    st.stop()

ctx = build_context(pid, visit_id)
date_token = dt.datetime.now().strftime("%Y%m%d")
outfile_name = make_filename(ctx.get("name"), date_token)

left, right = st.columns([1, 2])
with left:
    if st.button("Generate PDF", type="primary", use_container_width=True):
        with st.spinner("Building prescription..."):
            tmpdir = tempfile.mkdtemp(prefix="presc_")
            docx_path = os.path.join(tmpdir, f"{Path(outfile_name).stem}.docx")
            pdf_path = os.path.join(tmpdir, outfile_name)

            render_docx(TEMPLATE_PATH, docx_path, ctx)
            ok = convert_docx_to_pdf(docx_path, pdf_path)

            if not ok or not Path(pdf_path).exists():
                st.error("PDF conversion failed. Install Microsoft Word (docx2pdf) or LibreOffice.")
            else:
                with open(pdf_path, "rb") as f:
                    pdf_bytes = f.read()
                st.download_button(
                    "Download Prescription (PDF)",
                    data=pdf_bytes,
                    file_name=outfile_name,
                    mime="application/pdf",
                    use_container_width=True,
                )

with right:
    # Minimal header preview — ONLY fields that exist
    preview_bits = []
    if "name" in ctx: preview_bits.append(f"**Patient:** {ctx['name']}")
    if "age" in ctx or "sex" in ctx:
        preview_bits.append(f"**Age/Sex:** {ctx.get('age','')}/{ctx.get('sex','')}".rstrip("/"))
    if "visit_date" in ctx: preview_bits.append(f"**Visit:** {ctx['visit_date']}")
    if "weight" in ctx: preview_bits.append(f"**Weight:** {ctx['weight']} kg")
    st.markdown("  \n".join(preview_bits))
 