# services/db_dummy.py
# ==================== Restructured (with meds stored inside patient file) ====================

# --- Imports ---
import os
import json
import uuid
import datetime
import re
from typing import Optional, Literal, Dict, Any, List

# --- Paths / Constants ---
DATA_DIR_PATIENTS = "data/patients"
INDEX_PATH = "data/index.json"
LISTS_DIR = "data"

SYMPTOMS_JSON = os.path.join(LISTS_DIR, "common_symptoms.json")
EXAM_FINDINGS_JSON = os.path.join(LISTS_DIR, "examination_findings.json")
INVESTIGATIONS_JSON = os.path.join(LISTS_DIR, "investigations.json")

MEDICATION_MASTER_JSON = os.path.join(LISTS_DIR, "medicationlist.json")
_MED_TRIPLE_TOKEN = re.compile(r"^[^_]+_[^_]+_[^_]+$")  # formulation_brand_strength

# Ensure folders
os.makedirs(DATA_DIR_PATIENTS, exist_ok=True)
os.makedirs(LISTS_DIR, exist_ok=True)


# ======================================================================
# Utils
# ======================================================================
def _now_iso() -> str:
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def _slug(s: str) -> str:
    return (s or "").strip().lower()

def _read_json(path: str) -> Optional[dict]:
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def _write_json(path: str, obj: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

def _load_index() -> List[dict]:
    return _read_json(INDEX_PATH) or []

def _save_index(idx: List[dict]):
    _write_json(INDEX_PATH, idx)

def _patient_path(pid: str) -> str:
    return os.path.join(DATA_DIR_PATIENTS, f"{pid}.json")


# ======================================================================
# List-file helpers (for common checklists)
# ======================================================================
def _ensure_list_file(path: str):
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=2)

def _load_list_file(path: str) -> List[str]:
    _ensure_list_file(path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, str)]
    except Exception:
        pass
    return []

def _save_list_file(path: str, items: List[str]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump([str(x) for x in items if isinstance(x, str)], f, ensure_ascii=False, indent=2)

def _add_item_to_list(path: str, item: str) -> None:
    item = (item or "").strip()
    if not item:
        return
    lst = _load_list_file(path)
    if item not in lst:
        lst.append(item)
        _save_list_file(path, lst)


# ======================================================================
# Public wrappers: Common Symptoms
# ======================================================================
def get_common_symptoms() -> List[str]:
    return _load_list_file(SYMPTOMS_JSON)

def save_common_symptoms(items: List[str]) -> None:
    _save_list_file(SYMPTOMS_JSON, items)

def add_common_symptom(item: str) -> None:
    _add_item_to_list(SYMPTOMS_JSON, item)


# ======================================================================
# Public wrappers: Common Examination Findings
# ======================================================================
def get_common_findings() -> List[str]:
    return _load_list_file(EXAM_FINDINGS_JSON)

def save_common_findings(items: List[str]) -> None:
    _save_list_file(EXAM_FINDINGS_JSON, items)

def add_common_finding(item: str) -> None:
    _add_item_to_list(EXAM_FINDINGS_JSON, item)


# ======================================================================
# Public wrappers: Common Investigations
# ======================================================================
def get_common_investigations() -> List[str]:
    return _load_list_file(INVESTIGATIONS_JSON)

def save_common_investigations(items: List[str]) -> None:
    _save_list_file(INVESTIGATIONS_JSON, items)

def add_common_investigation(item: str) -> None:
    _add_item_to_list(INVESTIGATIONS_JSON, item)


# ======================================================================
# Patient interface (Demographics / Home page)
# ======================================================================
def create_patient(demo: Dict[str, Any]) -> str:
    """Create new patient; returns patient_id (UUID)."""
    pid = str(uuid.uuid4())
    dob = demo.get("dob")
    human_id = (
        f"{_slug(demo.get('name', '')).replace(' ', '_')}_{dob.replace('-', '')}"
        if dob else f"{_slug(demo.get('name', '')).replace(' ', '_')}"
    )
    now = _now_iso()
    doc = {
        "patient_id": pid,
        "human_id": human_id,
        "name": demo.get("name", ""),
        "name_lc": _slug(demo.get("name", "")),
        "dob": dob,
        "age": demo.get("age", {"years": 0, "months": 0, "days": 0}),
        "weight": demo.get("weight", {"kg": 0, "g": 0}),
        "height_cm": demo.get("height_cm", 0.0),
        "head_circumference_cm": demo.get("head_circumference_cm", 0.0),
        "created_at": now,
        "updated_at": now,
        # placeholders for later pages
        "symptoms": {},
        "examination": {},        # current/latest exam data if needed
        "investigations": {},     # current/latest investigations section if needed
        "examination_history": [],# list of saved examination records
        # medications stored inline (same style as symptoms)
        "medications": {"items": [], "remarks": "", "updated_at": now}
    }
    _write_json(_patient_path(pid), doc)

    idx = _load_index()
    idx.append({
        "patient_id": pid,
        "name": doc["name"],
        "name_lc": doc["name_lc"],
        "dob": doc["dob"],
        "age": doc["age"]
    })
    _save_index(idx)
    return pid

def get_patient(patient_id: str) -> Optional[Dict[str, Any]]:
    return _read_json(_patient_path(patient_id))

def update_demographics(patient_id: str, demo: Dict[str, Any]) -> bool:
    doc = get_patient(patient_id)
    if not doc:
        return False
    for k in ["name", "dob", "age", "weight", "height_cm", "head_circumference_cm"]:
        if k in demo:
            if k == "name":
                doc["name"] = demo["name"]
                doc["name_lc"] = _slug(demo["name"])
            else:
                doc[k] = demo[k]
    doc["updated_at"] = _now_iso()
    _write_json(_patient_path(patient_id), doc)

    # update index entry
    idx = _load_index()
    for e in idx:
        if e.get("patient_id") == patient_id:
            e["name"] = doc["name"]
            e["name_lc"] = doc["name_lc"]
            e["dob"] = doc["dob"]
            e["age"] = doc["age"]
            break
    _save_index(idx)
    return True

def search_patients(name_query: str, limit: int = 10) -> List[Dict[str, Any]]:
    q = _slug(name_query)
    if not q:
        return []
    idx = _load_index()
    hits = [e for e in idx if q in e.get("name_lc", "")]
    return hits[:limit]

def find_duplicate(name: str, dob: Optional[str]) -> Optional[dict]:
    """Return first matching index entry by (name_lc, dob)."""
    if not dob:
        return None
    name_lc = _slug(name)
    for e in _load_index():
        if e.get("name_lc") == name_lc and e.get("dob") == dob:
            return e
    return None


# ======================================================================
# Per-patient Visits (kept for compatibility; not used by meds now)
# Stored at: data/patients/{pid}.visits.json as a dict: {visit_id: {...}}
# ======================================================================
def _visits_path(pid: str) -> str:
    return os.path.join(DATA_DIR_PATIENTS, f"{pid}.visits.json")

def _read_visits(pid: str) -> Dict[str, Any]:
    path = _visits_path(pid)
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        return data if isinstance(data, dict) else {}

def _write_visits(pid: str, data: Dict[str, Any]) -> None:
    _write_json(_visits_path(pid), data)

def create_visit(pid: str, visit: Dict[str, Any]) -> str:
    """
    Create a new visit for patient pid. Returns visit_id.
    Adds created_at (UTC, Z) if missing.
    """
    if not get_patient(pid):
        raise KeyError(f"patient not found: {pid}")
    visits = _read_visits(pid)
    vid = f"v{int(datetime.datetime.utcnow().timestamp() * 1000)}"
    visit = dict(visit or {})
    visit.setdefault("pid", pid)
    visit.setdefault("visit_id", vid)
    visit.setdefault("created_at", _now_iso())
    visits[vid] = visit
    _write_visits(pid, visits)
    return vid

def get_visit(pid: str, visit_id: str) -> Optional[Dict[str, Any]]:
    visits = _read_visits(pid)
    return visits.get(visit_id)

def set_visit(pid: str, visit_id: str, visit: Dict[str, Any]) -> None:
    visits = _read_visits(pid)
    visits[visit_id] = visit
    _write_visits(pid, visits)

# Optional no-op save() so finalize_prescription() can call it safely if present
def save() -> None:
    return


# ======================================================================
# Generic section save/get
# ======================================================================
PageT = Literal["symptoms", "examination", "investigations"]

def save_section(patient_id: str, page: PageT, section: str, data: Any) -> bool:
    doc = get_patient(patient_id)
    if not doc:
        return False
    if page not in doc:
        doc[page] = {}
    doc[page][section] = data
    doc["updated_at"] = _now_iso()
    _write_json(_patient_path(patient_id), doc)
    return True

def get_section(patient_id: str, page: PageT, section: str) -> Any:
    doc = get_patient(patient_id)
    if not doc:
        return None
    return (doc.get(page) or {}).get(section)


# ======================================================================
# Examination history helpers
# ======================================================================
def get_exams(patient_id: str) -> List[Dict[str, Any]]:
    """Return list of saved examination records (chronological)."""
    doc = get_patient(patient_id)
    if not doc:
        return []
    return doc.get("examination_history", [])

def add_exam(patient_id: str, record: Dict[str, Any]) -> bool:
    """Append/overwrite an examination record by calendar date (YYYY-MM-DD)."""
    doc = get_patient(patient_id)
    if not doc:
        return False

    # Ensure list exists
    hist = doc.get("examination_history", [])
    if not isinstance(hist, list):
        hist = []

    # Use only a date (no time); if missing, set to today (local)
    date_str = record.get("date")
    if not date_str:
        date_str = datetime.date.today().isoformat()  # e.g., "2025-09-30"
        record["date"] = date_str

    # Remove any existing record for the same date, then append the new one
    hist = [r for r in hist if r.get("date") != date_str]
    hist.append(record)

    doc["examination_history"] = hist
    doc["updated_at"] = _now_iso()
    _write_json(_patient_path(patient_id), doc)
    return True



# Backward-compat alias if older code calls these:
def get_exam_history(patient_id: str) -> List[Dict[str, Any]]:
    return get_exams(patient_id)

def append_exam(patient_id: str, record: Dict[str, Any]) -> bool:
    return add_exam(patient_id, record)


# ======================================================================
# Medication master + per-patient meds (NOW INLINE IN PATIENT FILE)
# ======================================================================
def list_meds() -> List[str]:
    """Return the global medication master list (flat list of strings)."""
    return _load_list_file(MEDICATION_MASTER_JSON)

def add_med(med_str: str) -> bool:
    """
    Add a medication (format: formulation_brand_strength) to master list.
    Returns True on success (idempotent), False on invalid format.
    """
    med = (med_str or "").strip()
    if not _MED_TRIPLE_TOKEN.match(med):
        return False
    lst = list_meds()
    if med not in lst:
        lst.append(med)
        _save_list_file(MEDICATION_MASTER_JSON, lst)
    return True

def get_patient_meds(patient_id: str) -> Dict[str, Any]:
    """
    Get per-patient medication bundle from the patient file.
    Shape: {"items": [ {...} ], "remarks": "..." }
    """
    doc = get_patient(patient_id)
    if not doc:
        return {"items": [], "remarks": ""}
    meds = doc.get("medications")
    if isinstance(meds, dict):
        meds.setdefault("items", [])
        meds.setdefault("remarks", "")
        return meds
    return {"items": [], "remarks": ""}

def save_patient_meds(patient_id: str, meds_payload: Dict[str, Any]) -> None:
    """
    Save per-patient medication bundle INSIDE the patient file.
    Expected meds_payload:
      - "items": list[dict]
      - "remarks": str
    """
    doc = get_patient(patient_id)
    if not doc:
        raise KeyError(f"patient not found: {patient_id}")

    items = meds_payload.get("items", [])
    remarks = meds_payload.get("remarks", "")

    doc["medications"] = {
        "items": items,
        "remarks": remarks,
        "updated_at": _now_iso()
    }
    doc["updated_at"] = _now_iso()
    _write_json(_patient_path(patient_id), doc)
    

# ======================================================================
# Prescription (unchanged; visits-based, not used for meds now)
# ====================================================================== 
def finalize_prescription(pid: str, visit_id: str, data: dict) -> None:
    """
    Merge fields (e.g., {'medications': [...]} ) into the visit's 'prescription'.
    Saves back into visits file.
    """
    visit = get_visit(pid, visit_id)
    if not visit:
        raise KeyError(f"visit not found: pid={pid} visit_id={visit_id}")

    presc = visit.get("prescription", {})
    presc.update(data)
    visit["prescription"] = presc

    # Always write back using set_visit
    set_visit(pid, visit_id, visit)


def _today_dd_mm_yyyy() -> str:
    return datetime.datetime.now().strftime("%d %m %Y")

def _expected_artifact_path(pid: str, visit_id: str) -> str:
    return os.path.join("data", "prescriptions", pid, f"{visit_id}.pdf")

def create_visit(pid: str, visit: Dict[str, Any]) -> str:
    if not get_patient(pid):
        raise KeyError(f"patient not found: {pid}")
    visits = _read_visits(pid)
    vid = f"v{int(datetime.datetime.utcnow().timestamp() * 1000)}"

    visit = dict(visit or {})
    visit.setdefault("pid", pid)
    visit.setdefault("visit_id", vid)
    visit["created_at"] = visit.get("created_at") or _today_dd_mm_yyyy()

    artifact = visit.get("artifact") or {}
    if not artifact.get("path"):
        artifact = {"type": "pdf", "path": _expected_artifact_path(pid, vid)}
    visit["artifact"] = artifact

    try:
        os.makedirs(os.path.dirname(artifact["path"]), exist_ok=True)
    except Exception:
        pass

    visits[vid] = visit
    _write_visits(pid, visits)
    return vid