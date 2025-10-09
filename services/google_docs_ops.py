# services/google_docs_ops.py
from typing import Optional, Dict, List
from googleapiclient.errors import HttpError
from .google_clients import get_drive_client, get_docs_client
import streamlit as st

TEMPLATE_ID = "1SI689grzX7DN0YzK9rjo4CPbjce0XlfIE3O7j7DXW44"


def copy_template(template_id: str, new_name: str, parent_folder_id: str | None = None) -> str:
    drive = get_drive_client()
    body = {"name": new_name}
    if parent_folder_id:
        body["parents"] = [parent_folder_id]
    copied = drive.files().copy(fileId=template_id, body=body, supportsAllDrives=True).execute()
    return copied["id"]

def export_pdf(file_id: str) -> bytes:
    drive = get_drive_client()
    resp = drive.files().export_media(fileId=file_id, mimeType="application/pdf").execute()
    return resp

def delete_file(file_id: str):
    drive = get_drive_client()
    drive.files().delete(fileId=file_id, supportsAllDrives=True).execute()

def empty_trash():
    """Permanently empties the service account's trash."""
    drive = get_drive_client()
    try:
        drive.files().emptyTrash().execute()
    except HttpError:
        # Ignore if not supported / no trash
        pass
