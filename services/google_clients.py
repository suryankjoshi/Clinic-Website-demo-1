# services/google_clients.py
from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials
import streamlit as st
from services.google_oauth import get_persistent_creds

SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/documents",
]

def get_drive_client():
    creds = get_persistent_creds()
    if not creds:
        raise RuntimeError("Google not authorized yet. Run OAuth once.")
    return build("drive", "v3", credentials=creds, cache_discovery=False)

def get_docs_client():
    creds = get_persistent_creds()
    if not creds:
        raise RuntimeError("Google not authorized yet. Run OAuth once.")
    return build("docs", "v1", credentials=creds, cache_discovery=False)


