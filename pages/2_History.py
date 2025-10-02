# pages/2_History.py
import io, os, json
from pathlib import Path
from datetime import date, datetime

import streamlit as st
import fitz  # PyMuPDF
from services.date_utils import get_today, TEST_MODE


# ---------- CONFIG ----------
OUTPUT_DIR    = Path(r"C:\Users\surya\Desktop\Clinic_Website_1\out\prescriptions")

PATIENTS_DIR  = Path("data/patients")
PREVIEW_WIDTH_PX = 420
NEXT_PAGE_SYMPTOMS = "pages/2_Symptoms.py"
# ----------------------------

st.set_page_config(page_title="History", layout="wide")
st.title("History")


def _load_patient_by_pid() -> tuple[dict, str, Path]:
    pid = st.session_state.get("pid") or st.query_params.get("pid")
    if not pid:
        st.error("No patient selected.")
        st.stop()
    p = PATIENTS_DIR / f"{pid}.json"
    if not p.exists():
        st.error(f"Patient JSON not found: {p}")
        st.stop()
    with p.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data, str(pid), p


def _fmt_age_from_patient(p: dict, on_date: date | None = None) -> str:
    on_date = on_date or date.today()
    dob = p.get("dob")
    if dob:
        try:
            dob_d = datetime.fromisoformat(str(dob).replace("Z","")).date()
            years = on_date.year - dob_d.year - ((on_date.month, on_date.day) < (dob_d.month, dob_d.day))
            months = (on_date.year - dob_d.year) * 12 + (on_date.month - dob_d.month) - (1 if on_date.day < dob_d.day else 0)
            if years > 0:
                return f"{years}y {months % 12}m"
            return f"{months}m"
        except Exception:
            pass
    return ""


def _visit_sort_key(v: dict):
    s = str(v.get("date") or v.get("created_at") or "")
    try:
        return datetime.fromisoformat(s.replace("Z",""))
    except Exception:
        return datetime.min


def _get_latest_two_visits(p: dict):
    hist = p.get("examination_history") or []
    hist_sorted = sorted([h for h in hist if isinstance(h, dict)], key=_visit_sort_key, reverse=True)
    latest = hist_sorted[0] if len(hist_sorted) >= 1 else None
    second = hist_sorted[1] if len(hist_sorted) >= 2 else None
    return latest, second


def _pdf_to_images(pdf_path: Path):
    images = []
    with fitz.open(str(pdf_path)) as pdf:
        for page in pdf:
            pix = page.get_pixmap(dpi=120)
            images.append(io.BytesIO(pix.tobytes("png")))
    return images


# ========== PAGE ==========
pdata, pid, ppath = _load_patient_by_pid()



# Header
left, right = st.columns([2, 3])
with left:
    st.markdown(f"**Name:** {pdata.get('name','')}  \n**Age:** {_fmt_age_from_patient(pdata)}  \n**PID:** {pid}")

# Prefill vitals from latest visit
latest, second = _get_latest_two_visits(pdata)
pref_w = (latest or {}).get("weight") or pdata.get("weight") or {"kg": None, "g": None}
pref_h = (latest or {}).get("height_cm") if (latest or {}).get("height_cm") is not None else pdata.get("height_cm")
pref_hc = (latest or {}).get("head_circumference_cm") if (latest or {}).get("head_circumference_cm") is not None else pdata.get("head_circumference_cm")

with right:
    c1, c2, c3, c4 = st.columns([1,1,1,1])
    with c1:
        wkg = st.number_input("Weight (kg)", value=float(pref_w.get("kg") or 0), step=0.1, format="%.1f")
    with c2:
        wg = st.number_input("Weight (g)", value=float(pref_w.get("g") or 0), step=10.0, format="%.0f")
    with c3:
        hcm = st.number_input("Height (cm)", value=float(pref_h or 0), step=0.5, format="%.1f")
    with c4:
        hccm = st.number_input("Head Circ (cm)", value=float(pref_hc or 0), step=0.5, format="%.1f")

# New Visit button
if st.button("New Visit", type="primary"):
    # today = date.today().isoformat()
    today= get_today().isoformat()
    new_visit = {
        "date": today,
        "symptoms": {},
        "symptoms_important": "",
        "symptoms_extra": "",
        "findings": {},
        "findings_notes": "",
        "investigations": {},
        "investigations_notes": "",
        "results_text": "",
        "medications": {"items": [], "remarks": ""},
        "weight": {"kg": wkg, "g": wg},
        "height_cm": hcm,
        "head_circumference_cm": hccm,
    }
    hist = pdata.get("examination_history") or []
    hist.append(new_visit)
    pdata["examination_history"] = hist
    with ppath.open("w", encoding="utf-8") as f:
        json.dump(pdata, f, ensure_ascii=False, indent=2)
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    st.switch_page(NEXT_PAGE_SYMPTOMS)

st.divider()

# Mini previews (latest and second latest) – use saved PDFs
def _mini_preview_block(label: str, visit: dict | None):
    if not visit:
        st.info(f"No {label.lower()} visit found.")
        return
    vdate = visit.get("date") or "—"
    try:
        base = (pdata.get("name") or "patient").replace(" ", "_")
        pdf_name = f"{base}_{vdate.replace('-','')}.pdf"
        pdf_path = OUTPUT_DIR / pdf_name
        st.markdown(f"**{label} visit:** {vdate}")
        if pdf_path.exists():
            for idx, img in enumerate(_pdf_to_images(pdf_path), 1):
                st.image(img, caption=f"Page {idx}", width=PREVIEW_WIDTH_PX)
        else:
            st.warning(f"No saved PDF found at {pdf_path}")
    except Exception as e:
        st.warning(f"Preview failed: {e}")

colA, colB = st.columns(2)
with colA: _mini_preview_block("Latest", latest)
with colB: _mini_preview_block("Second latest", second)
