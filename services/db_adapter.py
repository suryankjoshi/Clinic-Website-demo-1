# services/db_adapter.py
from typing import Any, Dict, Optional
from services.firebase_init import init_firebase

# Initialize Firestore (safe for Streamlit reruns)
_db, _ = init_firebase()

def _patient_ref(patient_id: str):
    return _db.collection("patients").document(patient_id)

def _visit_ref(patient_id: str, visit_id_ddmmyyyy: str):
    return _patient_ref(patient_id).collection("visits").document(visit_id_ddmmyyyy)

def get_patient(patient_id: str) -> Optional[Dict[str, Any]]:
    """
    Return patient doc as dict (with added 'id'), or None if not found.
    """
    snap = _patient_ref(patient_id).get()
    if not snap.exists:
        return None
    data = snap.to_dict() or {}
    data["id"] = snap.id
    return data

def get_today_visit(patient_id: str, visit_id_ddmmyyyy: str) -> Optional[Dict[str, Any]]:
    """
    Return visit doc as dict (with added 'id'), or None if not found.
    visit_id_ddmmyyyy must be like 'ddmmyyyy' (e.g., '02102025').
    """
    snap = _visit_ref(patient_id, visit_id_ddmmyyyy).get()
    if not snap.exists:
        return None
    data = snap.to_dict() or {}
    data["id"] = snap.id
    return data

def save_visit(patient_id: str, visit_id_ddmmyyyy: str, data: Dict[str, Any]) -> None:
    """
    Create or update the visit document (overwrite/merge).
    Use this to upsert the full visit payload (symptoms/findings/medications/etc.).
    """
    if not isinstance(data, dict):
        raise TypeError("data must be a dict")
    _visit_ref(patient_id, visit_id_ddmmyyyy).set(data, merge=True)

def ensure_visit(patient_id: str, visit_id_ddmmyyyy: str, defaults: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Ensure a visit doc exists. If missing, create with 'defaults' (or empty).
    Return the resulting doc dict.
    """
    ref = _visit_ref(patient_id, visit_id_ddmmyyyy)
    snap = ref.get()
    if not snap.exists:
        ref.set(defaults or {}, merge=True)
        snap = ref.get()
    data = snap.to_dict() or {}
    data["id"] = snap.id
    return data

def create_patient_full(payload: Dict[str, Any]) -> str:
    """
    Expects keys exactly like your dummy:
    name, name_lc, dob (or None), age{years,months,days}, sex,
    weight{kg,g}, height_cm, head_circumference_cm
    """
    ref = _db.collection("patients").document()  # Auto-ID
    ref.set(payload, merge=True)
    return ref.id
