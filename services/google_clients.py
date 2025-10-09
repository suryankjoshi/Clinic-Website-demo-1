# services/google_clients.py
import json
import streamlit as st
from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/documents",
]

def _get_creds():
    # read the same service account you already put in Secrets
    if "firebase_service_account" in st.secrets:
        sa = dict(st.secrets["firebase_service_account"])
    else:
        sa = st.secrets["FIREBASE_SERVICE_ACCOUNT_JSON"]
        sa = sa if isinstance(sa, dict) else json.loads(sa)
    return Credentials.from_service_account_info(sa, scopes=SCOPES)

def get_drive_client():
    return build("drive", "v3", credentials=_get_creds(), cache_discovery=False)

def get_docs_client():
    return build("docs", "v1", credentials=_get_creds(), cache_discovery=False)
