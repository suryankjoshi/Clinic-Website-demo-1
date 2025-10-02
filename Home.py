# Home.py
import streamlit as st
import os, json, uuid, datetime
from datetime import date, timedelta
from services.date_utils import get_today, TEST_MODE

# ====== CONFIG ======
DATA_DIR = "data/patients"
INDEX_PATH = "data/index.json"
os.makedirs(DATA_DIR, exist_ok=True)

# ====== UTIL ======
def slug_name(name: str) -> str:
    return (name or "").strip().lower()

def compute_dob_from_age(y: int, m: int, d: int) -> str | None:
    y = int(y or 0); m = int(m or 0); d = int(d or 0)
    if y == 0 and m == 0 and d == 0:
        return None
    # Work with a date object (not string) for arithmetic
    ref = get_today()
    # subtract days
    ref = ref - timedelta(days=d)
    # subtract months safely
    month = ref.month - m
    year = ref.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    # subtract years
    year -= y
    # clamp day for resulting month/year
    day = min(
        ref.day,
        [
            31,
            29 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31
        ][month - 1]
    )
    try:
        dob = datetime.date(year, month, day)
        return dob.isoformat()
    except Exception:
        return None

def today_date():
    # unified "today" (respects test override)
    return get_today().isoformat()

def load_index() -> list[dict]:
    if not os.path.exists(INDEX_PATH):
        return []
    try:
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_index(entries: list[dict]):
    os.makedirs(os.path.dirname(INDEX_PATH), exist_ok=True)
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)

def index_add(entry: dict):
    idx = load_index()
    idx.append(entry)
    save_index(idx)

def search_index_by_name(q: str, limit=10) -> list[dict]:
    q = slug_name(q)
    if not q:
        return []
    idx = load_index()
    hits = [e for e in idx if q in e.get("name_lc", "")]
    return hits[:limit]

def write_patient_doc(doc: dict):
    pid = doc["patient_id"]
    path = os.path.join(DATA_DIR, f"{pid}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)

def read_patient_doc(pid: str) -> dict | None:
    path = os.path.join(DATA_DIR, f"{pid}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def find_existing_by_name_dob(name_lc: str, dob: str | None):
    if dob is None:
        return None
    for e in load_index():
        if e.get("name_lc") == name_lc and e.get("dob") == dob:
            return e
    return None

def goto_symptoms(pid: str):
    st.session_state["pid"] = pid            # fallback
    st.query_params["pid"] = pid             # URL param
    st.switch_page("pages/2_Symptoms.py")    # redirect

def goto_history(pid: str):
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    st.switch_page("pages/2_History.py")

# ====== UI ======
st.set_page_config(page_title="Home", page_icon="🏠", layout="wide")
st.title("Home")

# picker shows current override (or real today)
if TEST_MODE:
    pick = st.date_input("Working date", value=st.session_state.get("today_override", get_today()))
    if st.button("Use this date"):
        st.session_state["today_override"] = pick
        st.success(f"Using {pick.isoformat()} across all pages")

left, right = st.columns([7, 5])

with left:
    st.subheader("New Patient")

    name = st.text_input("Name", key="name")

    c1, c2, c3 = st.columns(3)
    with c1:
        age_y = st.number_input("Age (Years)", min_value=0, step=1, value=0, key="age_y")
    with c2:
        age_m = st.number_input("Age (Months)", min_value=0, step=1, value=0, key="age_m")
    with c3:
        age_d = st.number_input("Age (Days)", min_value=0, step=1, value=0, key="age_d")

    w1, w2 = st.columns(2)
    with w1:
        weight_kg = st.number_input("Weight (kg)", min_value=0, step=1, value=0, key="wkg")
    with w2:
        weight_g = st.number_input("Weight (g)", min_value=0, step=1, value=0, key="wg")

    height_cm = st.number_input("Height (cm)", min_value=0.0, step=0.1, value=0.0, key="hcm")
    head_circ_cm = st.number_input("Head circumference (cm)", min_value=0.0, step=0.1, value=0.0, key="hccm")
    sex = st.selectbox("Sex", ["Male", "Female", "Other"], index=0, key="sex")

    colb1, colb2 = st.columns([3, 2])
    with colb1:
        save_btn = st.button("Save & go to Symptoms", type="primary")
    with colb2:
        if st.button("Clear"):
            for k in ["name", "age_y", "age_m", "age_d", "wkg", "wg", "hcm", "hccm", "sex"]:
                if k in st.session_state:
                    del st.session_state[k]
            st.rerun()

    # --- Save flow ---
    if save_btn:
        name_lc = slug_name(name)
        dob = compute_dob_from_age(age_y, age_m, age_d)
        now = today_date()
        pid = str(uuid.uuid4())
        human_slug = slug_name(name).replace(" ", "_")
        human_id = f"{human_slug}_{dob.replace('-', '')}" if dob else f"{human_slug}"

        new_doc = {
            "patient_id": pid,
            "human_id": human_id,
            "name": name or "",
            "name_lc": name_lc,
            "dob": dob,
            "age": {"years": int(age_y or 0), "months": int(age_m or 0), "days": int(age_d or 0)},
            "sex": sex,
            "weight": {"kg": int(weight_kg or 0), "g": int(weight_g or 0)},
            "height_cm": float(height_cm or 0.0),
            "head_circumference_cm": float(head_circ_cm or 0.0),
            "created_at": now,
        }

        existing = find_existing_by_name_dob(name_lc, dob)
        if existing:
            st.session_state.dup_pending = {"existing_pid": existing["patient_id"], "new_doc": new_doc}
        else:
            # save & go
            write_patient_doc(new_doc)
            index_add({
                "patient_id": pid,
                "name": new_doc["name"],
                "name_lc": new_doc["name_lc"],
                "dob": new_doc["dob"],
                "age": new_doc["age"]
            })
            goto_symptoms(pid)

# ====== Duplicate modal ======
if st.session_state.get("dup_pending"):
    @st.dialog("Patient already exists")
    def dup_dialog():
        dp = st.session_state.dup_pending
        ex = read_patient_doc(dp["existing_pid"])
        exd = ex or {}  # guard None

        st.write("A patient with the **same name & DOB** was found.")
        st.markdown(f"- Existing: **{exd.get('name','')}**  | Age: {exd.get('age',{})}")
        st.markdown(f"- New entry: **{dp['new_doc'].get('name','')}**  | Age: {dp['new_doc'].get('age',{})}")

        c1, c2 = st.columns(2)
        with c1:
            if st.button("Open existing"):
                pid = dp["existing_pid"]
                st.session_state.dup_pending = None
                goto_history(pid)   # go to History for existing

        with c2:
            if st.button("Create new anyway", type="primary"):
                doc = dp["new_doc"]
                write_patient_doc(doc)
                index_add({
                    "patient_id": doc["patient_id"],
                    "name": doc["name"],
                    "name_lc": doc["name_lc"],
                    "dob": doc["dob"],
                    "age": doc["age"]
                })
                st.session_state.dup_pending = None
                goto_symptoms(doc["patient_id"])

    dup_dialog()

# ====== Right: Search Existing ======
with right:
    st.subheader("Search Existing")
    q = st.text_input("Search by name…", key="search_q", label_visibility="collapsed", placeholder="Search by name…")
    if not q:
        st.caption("Start typing a name.")
    hits = search_index_by_name(q, limit=10) if q else []
    if q and not hits:
        st.caption("No patients found.")
    for item in hits:
        row = st.container(border=True)
        with row:
            c1, c2 = st.columns([3, 2])
            with c1:
                st.markdown(f"**{item.get('name','')}**")
            with c2:
                a = item.get("age", {})
                st.markdown(f"Age: {a.get('years',0)}y {a.get('months',0)}m {a.get('days',0)}d")
            if st.button("Open History", key=f"open_{item['patient_id']}"):
                goto_history(item["patient_id"])
