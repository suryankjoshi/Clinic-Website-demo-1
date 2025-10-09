# services/google_docs_ops.py
from __future__ import annotations
from pathlib import Path
from typing import Dict, List
import io

from googleapiclient.http import MediaIoBaseDownload
from googleapiclient.errors import HttpError

from services.google_clients import get_drive_client, get_docs_client

# All PDFs are written here; callers pass a filename stem.
OUTPUT_DIR = "/tmp"


def copy_template(template_id: str, new_name: str) -> str:
    """Copy a Docs template into the authorized user's Drive and return new file ID."""
    drive = get_drive_client()
    body = {"name": new_name}
    copied = drive.files().copy(
        fileId=template_id,
        body=body,
        supportsAllDrives=True,
    ).execute()
    return copied["id"]


def replace_tokens(doc_id: str, mapping: Dict[str, str]) -> None:
    """
    Replace tokens in the Google Doc via batchUpdate.
    For each key 'FOO' we try common placeholders:
      {{FOO}}, <<FOO>>, [[FOO]], and FOO (exact).
    """
    if not mapping:
        return

    docs = get_docs_client()
    requests: List[Dict] = []

    def _mk_req(placeholder: str, repl: str) -> Dict:
        return {
            "replaceAllText": {
                "containsText": {"text": placeholder, "matchCase": True},
                "replaceText": repl or "",
            }
        }

    for k, v in mapping.items():
        key = str(k).strip()
        val = str(v or "")
        if not key:
            continue
        # Try multiple placeholder styles
        requests.append(_mk_req(f"{{{{{key}}}}}", val))   # {{FOO}}
        requests.append(_mk_req(f"<<{key}>>", val))       # <<FOO>>
        requests.append(_mk_req(f"[[{key}]]", val))       # [[FOO]]
        requests.append(_mk_req(key, val))                # plain FOO (exact matches)

    try:
        docs.documents().batchUpdate(
            documentId=doc_id,
            body={"requests": requests},
        ).execute()
    except HttpError as e:
        # Surface a clear error in Streamlit if present
        try:
            import streamlit as st  # optional; safe if running in Streamlit
            details = getattr(e, "content", b"").decode("utf-8", errors="ignore")
            st.error(f"Docs replace failed: {e.status_code} {details}")
        except Exception:
            pass
        raise


def export_pdf(doc_id: str, out_path_stem: str) -> str:
    """
    Export the Google Doc to PDF and write to disk.
    out_path_stem: path without .pdf (e.g., '/tmp/Prescription-Name-2025-10-09')
    Returns the final PDF path.
    """
    drive = get_drive_client()
    pdf_bytes = drive.files().export_media(
        fileId=doc_id, mimeType="application/pdf"
    ).execute()

    out_dir = Path(OUTPUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = Path(f"{out_path_stem}.pdf")
    if not pdf_path.is_absolute():
        pdf_path = out_dir / f"{Path(out_path_stem).name}.pdf"

    pdf_path.write_bytes(pdf_bytes)
    return str(pdf_path)


def delete_file(file_id: str) -> None:
    """Move a file to trash (and delete) to avoid Drive buildup."""
    drive = get_drive_client()
    drive.files().delete(fileId=file_id, supportsAllDrives=True).execute()


def empty_trash() -> None:
    """Empty the authorized user's trash; ignore if not supported."""
    drive = get_drive_client()
    try:
        drive.files().emptyTrash().execute()
    except HttpError:
        pass
