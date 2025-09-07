# render_prescription_html.py
# Renders your Word-filtered Template.htm with hard-coded values into an output HTML.

from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

# ---- CONFIG ----
TEMPLATE_PATH = Path("C:/Users/surya/Desktop/Clinic_Website_1/data/Final_temp.htm")             # path to your uploaded .htm
OUTPUT_PATH = Path("testing/Prescription_rendered.html") # where to write the filled HTML

# ---- HARD-CODED DATA (EDIT THESE) ----
data = {
    "name": "Rohan Kumar",
    "age": "5",
    "weight": "18 kg",
    "head_circum": "48 cm",
    "height": "110 cm",
    "sex": "Male",
    "visit_date": "27 Aug 2025",

    # Symptoms
    "symptoms": [
        {"name": "Fever", "notes": "2 days, intermittent"},
        {"name": "Cough", "notes": "mild, mostly at night"},
    ],
    "symptom_general": "Irritable, reduced appetite.",

    # Examination Findings
    "examination_findings": [
        {"name": "Chest", "notes": "Bilateral crepitations"},
        {"name": "Throat", "notes": "Congestion present"},
    ],
    "exam_general": "Mild respiratory distress.",

    # Investigations
    "investigations_advised": [
        {"name": "CBC", "notes": "Report tomorrow"},
        {"name": "CRP", "notes": "If fever persists"},
    ],
    "investigation_general": "Consider chest X-ray if no improvement.",

    # Diagnosis
    "diagnoses": "Acute bronchitis",

    # Medications (table)
    "meds": [
        {"brand": "Paracetamol", "dose_unit": "250 mg", "frequency": "TID", "duration": "3 days", "instructions": "After food"},
        {"brand": "Salbutamol Syrup", "dose_unit": "2.5 ml", "frequency": "TID", "duration": "5 days", "instructions": "If wheeze"},
    ],

    # Advice
    "advice": "Steam inhalation twice daily; adequate fluids; review in 3 days.",
}

# ---- RENDER ----
env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_PATH.parent or ".")),
    autoescape=select_autoescape(enabled_extensions=("htm", "html"))
)
template = env.get_template(TEMPLATE_PATH.name)
html = template.render(**data)

OUTPUT_PATH.write_text(html, encoding="utf-8")
print(f"OK: wrote {OUTPUT_PATH.resolve()}")
