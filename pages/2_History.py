# pages/2_History.py — Firestore patient + visits, cloud PDF previews (2 per row, latest → earliest)

import re
from datetime import date, datetime
import streamlit as st

from services.date_utils import get_today, TEST_MODE
from services.firebase_init import init_firebase
from services.storage_adapter import get_prescription_url  # patients/{Name}/visits/{DDMMYYYY}/prescription/...
import io
import fitz  # PyMuPDF
# ...


# ---------- CONFIG ----------
NEXT_PAGE_SYMPTOMS = "pages/2_Symptoms.py"
IFRAME_HEIGHT_PX = 560  # two previews per row
# ----------------------------

st.set_page_config(page_title="History", layout="wide")
st.title("History")

_db, _bucket = init_firebase()   # was: _db, _ = init_firebase()


def _pid() -> str | None:
    return st.session_state.get("pid") or st.query_params.get("pid")


def _fmt_age_from_patient(p: dict, on_date: date | None = None) -> str:
    on_date = on_date or date.today()
    dob = p.get("dob")
    if dob:
        try:
            dob_d = datetime.fromisoformat(str(dob).replace("Z", "")).date()
            years = on_date.year - dob_d.year - (
                (on_date.month, on_date.day) < (dob_d.month, dob_d.day)
            )
            months = (on_date.year - dob_d.year) * 12 + (on_date.month - dob_d.month) - (1 if on_date.day < dob_d.day else 0)
            if years > 0:
                return f"{years}y {months % 12}m"
            return f"{months}m"
        except Exception:
            return ""
    return ""


def _visit_sort_key(v: dict):
    s = str(v.get("date") or v.get("created_at") or "")
    try:
        return datetime.fromisoformat(s.replace("Z", ""))
    except Exception:
        return datetime.min


def _ddmmyyyy_from_iso(s: str | None) -> str | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(str(s).replace("Z", "")).date()
        return dt.strftime("%d%m%Y")
    except Exception:
        raw = str(s).replace("-", "")
        return raw if raw.isdigit() and len(raw) == 8 else None


def _render_pdf_from_storage(path: str):
    """Download PDF bytes from GCS and render pages as images (iPad-safe)."""
    try:
        blob = _bucket.blob(path)
        pdf_bytes = blob.download_as_bytes()
        imgs = []
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            for page in doc:
                pix = page.get_pixmap(dpi=144)
                imgs.append(io.BytesIO(pix.tobytes("png")))
        for i, img in enumerate(imgs, 1):
            st.image(img, caption=f"Page {i}", use_container_width=True)
    except Exception as e:
        st.warning(f"Preview failed: {e}")



def _pairwise(lst, n=2):
    for i in range(0, len(lst), n):
        yield lst[i:i+n]


# ========== LOAD PATIENT ==========
pid = _pid()
if not pid:
    st.error("No patient selected.")
    st.stop()

pdoc = _db.collection("patients").document(pid).get()
if not pdoc.exists:
    st.error(f"Patient not found in Firestore: {pid}")
    st.stop()
pdata = pdoc.to_dict() or {}
pname = pdata.get("name") or "patient"

# Header
left, right = st.columns([2, 3])
with left:
    st.markdown(
        f"**Name:** {pdata.get('name','')}  \n**Age:** {_fmt_age_from_patient(pdata)}  \n**PID:** {pid}"
    )

# ========== FETCH ALL VISITS (LATEST → EARLIEST) ==========
visits_ref = _db.collection("patients").document(pid).collection("visits")
visits_raw = []
for d in visits_ref.stream():
    v = d.to_dict() or {}
    v["_id"] = d.id  # often DDMMYYYY
    visits_raw.append(v)

hist_sorted = sorted(visits_raw, key=_visit_sort_key, reverse=True)
latest = hist_sorted[0] if hist_sorted else {}

# Prefill vitals from latest visit (fallback to patient doc)
pref_w = (latest or {}).get("weight") or pdata.get("weight") or {"kg": None, "g": None}
pref_h = (latest or {}).get("height_cm") if (latest or {}).get("height_cm") is not None else pdata.get("height_cm")
pref_hc = (latest or {}).get("head_circumference_cm") if (latest or {}).get("head_circumference_cm") is not None else pdata.get("head_circumference_cm")

with right:
    c1, c2, c3, c4 = st.columns([1, 1, 1, 1])
    with c1:
        wkg = st.number_input("Weight (kg)", value=float((pref_w or {}).get("kg") or 0), step=0.1, format="%.1f")
    with c2:
        wg = st.number_input("Weight (g)", value=float((pref_w or {}).get("g") or 0), step=10.0, format="%.0f")
    with c3:
        hcm = st.number_input("Height (cm)", value=float(pref_h or 0), step=0.5, format="%.1f")
    with c4:
        hccm = st.number_input("Head Circ (cm)", value=float(pref_hc or 0), step=0.5, format="%.1f")

# ========== NEW VISIT ==========
if st.button("New Visit", type="primary"):
    today_iso = get_today().isoformat()
    visit_id = get_today().strftime("%d%m%Y")  # DDMMYYYY
    new_visit = {
        "date": today_iso,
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
        "created_at": today_iso,
    }
    _db.collection("patients").document(pid).collection("visits").document(visit_id).set(new_visit, merge=True)
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    st.switch_page(NEXT_PAGE_SYMPTOMS)

st.divider()

# ========== CLOUD PDF PREVIEWS FOR ALL VISITS (2 per row) ==========
left, _right = st.columns([1, 1])  # render previews only in left half
with left:
    for row_idx, pair in enumerate(_pairwise(hist_sorted, 2), start=1):
        c1, c2 = st.columns(2, gap="small")  # two cards per row
        for col, visit in zip((c1, c2), pair):
            with col:
                vdate_iso = visit.get("date")
                ddmmyyyy = _ddmmyyyy_from_iso(vdate_iso)
                st.markdown(f"**Visit:** {vdate_iso or '—'}")

                if not ddmmyyyy:
                    st.warning("Invalid visit date; cannot locate cloud PDF.")
                    continue

                res = get_prescription_url(pname, ddmmyyyy, prefer="signed")
                if not res:
                    st.warning("No prescription PDF found in cloud storage for this visit.")
                    continue

                # image-based preview from Storage (iPad-safe)
                _render_pdf_from_storage(res.get("path") or "")
        st.divider()