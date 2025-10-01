#!/usr/bin/env python3
# Stand-alone test: fill Final Template.docx with the given values (no JSON parsing)
# and save both DOCX and PDF.

from pathlib import Path
from docxtpl import DocxTemplate
from docx2pdf import convert

# ---------- Fixed values (taken from your message) ----------
visit_date = "01-10-2025"  # from 2025-10-01
patient = {
    "name": "dd",
    "age": "2y 2m",
    "sex": "Male",
    "weight": "4 kg",
    "height": "0.5 cm",
    "head_circ": "0.5 cm",
}

# Symptoms & Examination Findings
exam_findings = [
    {"label": "fever", "value": "dcdc"},
    {"label": "cough", "value": "cdcdcd"},
    {"label": "ear_pain", "value": "cdcdcd"},
    {"label": "Afebrile", "value": "cdcdc"},
    {"label": "Pallor", "value": "cdcdc"},
]
symptoms_important = "cdcdc"
symptoms_extra = "cdcdc"
findings_notes = "cdcdcdc"

# Investigations
investigations = [
    {"label": "CBC", "value": "cdcd"},
    {"label": "CRP", "value": "cdcd"},
]
investigations_notes = "cdcdc"
results_text = "cdcdc"

# Medications
medications = [
    {
        "drug": "tab_dolo_625",
        "dose": "1.5 mg",
        "freq": "2",
        "duration": "5 days",
        "instructions": "cdcdcd",
    },
    {
        "drug": "syrup_dolo_200",
        "dose": "1.5 mg",
        "freq": "4",
        "duration": "10 days",
        "instructions": "cdcdcd",
    },
]
remarks = "dcdcd"

# ---------- Build context exactly for your DOCX placeholders ----------
context = {
    "visit_date": visit_date,
    "patient": patient,
    "exam_findings": exam_findings,
    "symptoms_important": symptoms_important,
    "symptoms_extra": symptoms_extra,
    "findings_notes": findings_notes,
    "investigations": investigations,
    "investigations_notes": investigations_notes,
    "results_text": results_text,
    "medications": medications,
    "remarks": remarks,
    # include if your template uses it; otherwise harmless:
    "advice": "",
}

# ---------- Render and export ----------
root = Path(__file__).resolve().parent
template_path = root / "Final Template.docx"
out_dir = root / "out"
out_dir.mkdir(parents=True, exist_ok=True)
out_docx = out_dir / "prescription_test.docx"
out_pdf = out_dir / "prescription_test.pdf"

doc = DocxTemplate(str(template_path))
doc.render(context)
doc.save(str(out_docx))

# Convert DOCX to PDF (requires Microsoft Word installed)
try:
    convert(str(out_docx), str(out_pdf))
    print(f"Saved:\n  {out_docx}\n  {out_pdf}")
except Exception as e:
    print(f"Saved DOCX only (PDF conversion failed): {out_docx}\nError: {e}")
