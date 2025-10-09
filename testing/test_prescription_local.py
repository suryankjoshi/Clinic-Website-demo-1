# scripts/test_prescription_local.py
import os, sys
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(CURRENT_DIR)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from services.prescription_generate import generate_prescription_pdf

patient = {"name":"John Doe","age":34,"weight":"72 kg","sex":"M","head_circ":"","height":"175 cm"}
visit = {"date":"2025-10-06"}
exam_findings = [{"label":"Pallor","value":""},{"label":"Throat","value":"Congested"}]
investigations = [{"label":"CBC","value":""},{"label":"CRP","value":"Stat"}]
medications = [
    {"drug":"Paracetamol","dose":"500 mg","freq":"TID","duration":"5 days","instructions":"After food"},
    {"drug":"Levocetirizine","dose":"5 mg","freq":"HS","duration":"3 days","instructions":""},
]
extras = {
    "symptoms_important":"High fever last night",
    "symptoms_extra":"",
    "findings_notes":"Hydration adequate",
    "investigations_notes":"",
    "results_text":"",
    "remarks":"Review if fever persists",
}

pdf_path = generate_prescription_pdf(patient, visit, exam_findings, investigations, medications, extras)
print("Saved:", pdf_path)
