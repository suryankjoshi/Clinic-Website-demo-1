# services/storage_adapter.py — patients/{Patient_Name}/visits/{DDMMYYYY}/(prescription|labreport)/...

from __future__ import annotations
from datetime import timedelta
from typing import Dict, List, Optional
import re

from services.firebase_init import init_firebase

_, _bucket = init_firebase()

def _safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", name or "patient").strip("_")

def _prescription_path(patient_name: str, visit_ddmmyyyy: str) -> str:
    safe = _safe_name(patient_name)
    fname = f"{safe}_{visit_ddmmyyyy}.pdf"
    return f"patients/{safe}/visits/{visit_ddmmyyyy}/prescription/{fname}"

def _labreport_dir(patient_name: str, visit_ddmmyyyy: str) -> str:
    safe = _safe_name(patient_name)
    return f"patients/{safe}/visits/{visit_ddmmyyyy}/labreport/"

def _public_url(path: str) -> str:
    return f"https://storage.googleapis.com/{_bucket.name}/{path}"

# ---------- PRESCRIPTION ----------

def upload_prescription_pdf(patient_name: str, visit_ddmmyyyy: str, pdf_bytes: bytes) -> Dict[str, str]:
    """
    Uploads to:
      patients/{Patient_Name}/visits/{DDMMYYYY}/prescription/{Patient_Name_DDMMYYYY}.pdf
    """
    path = _prescription_path(patient_name, visit_ddmmyyyy)
    blob = _bucket.blob(path)
    blob.upload_from_string(pdf_bytes, content_type="application/pdf")
    public_url = _public_url(path)
    signed_url = blob.generate_signed_url(version="v4", expiration=timedelta(days=7), method="GET")
    return {"path": path, "public_url": public_url, "signed_url": signed_url, "filename": path.split("/")[-1]}

def get_prescription_url(patient_name: str, visit_ddmmyyyy: str, prefer: str = "public") -> Optional[Dict[str, str]]:
    path = _prescription_path(patient_name, visit_ddmmyyyy)
    blob = _bucket.blob(path)
    if not blob.exists():
        return None
    public_url = _public_url(path)
    signed_url = blob.generate_signed_url(version="v4", expiration=timedelta(days=7), method="GET")
    return {"path": path, "public_url": public_url, "signed_url": signed_url, "preferred": public_url if prefer == "public" else signed_url}

def delete_prescription_pdf(patient_name: str, visit_ddmmyyyy: str) -> bool:
    path = _prescription_path(patient_name, visit_ddmmyyyy)
    blob = _bucket.blob(path)
    if blob.exists():
        blob.delete()
        return True
    return False

# ---------- LAB REPORTS ----------

def upload_lab_pdf(patient_name: str, visit_ddmmyyyy: str, filename: str, pdf_bytes: bytes) -> Dict[str, str]:
    """
    Uploads to:
      patients/{Patient_Name}/visits/{DDMMYYYY}/labreport/{filename}.pdf
    Pass filename including .pdf (e.g., "cbc_02102025.pdf").
    """
    prefix = _labreport_dir(patient_name, visit_ddmmyyyy)
    if not filename.lower().endswith(".pdf"):
        filename = f"{filename}.pdf"
    path = f"{prefix}{filename}"
    blob = _bucket.blob(path)
    blob.upload_from_string(pdf_bytes, content_type="application/pdf")
    public_url = _public_url(path)
    signed_url = blob.generate_signed_url(version="v4", expiration=timedelta(days=7), method="GET")
    return {"path": path, "public_url": public_url, "signed_url": signed_url, "filename": filename}

def list_lab_pdfs(patient_name: str, visit_ddmmyyyy: str) -> List[Dict[str, str]]:
    prefix = _labreport_dir(patient_name, visit_ddmmyyyy)
    blobs = _bucket.list_blobs(prefix=prefix)
    out: List[Dict[str, str]] = []
    for b in blobs:
        if not b.name.lower().endswith(".pdf"):
            continue
        out.append({
            "path": b.name,
            "public_url": _public_url(b.name),
            "signed_url": b.generate_signed_url(version="v4", expiration=timedelta(days=7), method="GET"),
            "filename": b.name.split("/")[-1],
            "size_bytes": str(b.size or 0),
        })
    return out
