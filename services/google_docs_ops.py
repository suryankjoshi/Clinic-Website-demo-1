# services/google_docs_ops.py
from typing import Optional, Dict, List
from googleapiclient.errors import HttpError
from .google_clients import get_drive_client, get_docs_client

TEMPLATE_ID = "1SI689grzX7DN0YzK9rjo4CPbjce0XlfIE3O7j7DXW44"
OUTPUT_DIR = "out"


def copy_template(template_id: str, new_name: str) -> str:
    drive = get_drive_client()
    body = {"name": new_name}
    try:
        copied = drive.files().copy(
            fileId=template_id,
            body=body,
            supportsAllDrives=True
        ).execute()
        return copied["id"]
    except HttpError as e:
        # Helpful diagnostics
        msg = getattr(e, "content", b"").decode("utf-8", errors="ignore")
        import streamlit as st
        st.error(f"Drive copy failed. Check template sharing & ID. Details: {e.status_code} {msg}")
        raise


def replace_tokens(doc_id: str, replacements: Dict[str, str]) -> None:
    docs = get_docs_client()
    requests = [{
        "replaceAllText": {
            "containsText": {"text": f"{{{{{k}}}}}", "matchCase": True},
            "replaceText": (v or "")
        }
    } for k, v in replacements.items()]
    docs.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()

def export_pdf(doc_id: str, out_path: str) -> str:
    drive = get_drive_client()
    data = drive.files().export(fileId=doc_id, mimeType="application/pdf").execute()
    with open(out_path, "wb") as f:
        f.write(data)
    return out_path

def delete_file(file_id: str) -> None:
    drive = get_drive_client()
    drive.files().delete(fileId=file_id, supportsAllDrives=True).execute()
