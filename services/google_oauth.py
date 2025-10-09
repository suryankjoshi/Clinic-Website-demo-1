# services/google_oauth.py
from __future__ import annotations
import time
from typing import Optional

import streamlit as st
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow

from services.firebase_init import init_firebase

SCOPES = [
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive",
    "openid",
]


COLLECTION = "service_tokens"
DOC_ID = "google_oauth"   # one doc to hold the refresh token

def _client_config():
    return {
        "web": {
            "client_id": st.secrets["GOOGLE_OAUTH_CLIENT_ID"],
            "project_id": "streamlit-oauth",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_secret": st.secrets["GOOGLE_OAUTH_CLIENT_SECRET"],
            "redirect_uris": [st.secrets["GOOGLE_OAUTH_REDIRECT_URI"]],
            "javascript_origins": [st.secrets["GOOGLE_OAUTH_REDIRECT_URI"].rstrip("/")],
        }
    }

def _creds_from_dict(d: dict) -> Credentials:
    return Credentials(
        token=d.get("token"),
        refresh_token=d.get("refresh_token"),
        token_uri=d.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=d.get("client_id") or st.secrets["GOOGLE_OAUTH_CLIENT_ID"],
        client_secret=d.get("client_secret") or st.secrets["GOOGLE_OAUTH_CLIENT_SECRET"],
        scopes=d.get("scopes") or SCOPES,
    )

def _creds_to_dict(creds: Credentials) -> dict:
    return {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes or SCOPES),
        "ts": int(time.time()),
    }

def _load_creds_from_firestore() -> Optional[Credentials]:
    db, _ = init_firebase()
    snap = db.collection(COLLECTION).document(DOC_ID).get()
    if not snap.exists:
        return None
    data = snap.to_dict() or {}
    if not data.get("refresh_token"):
        return None
    return _creds_from_dict(data)

def _save_creds_to_firestore(creds: Credentials):
    db, _ = init_firebase()
    db.collection(COLLECTION).document(DOC_ID).set(_creds_to_dict(creds), merge=True)

# ---------- PUBLIC API ----------

def begin_oauth_flow_url(state: str) -> str:
    """Create the Google auth URL (redirect-based) with offline access."""
    flow = Flow.from_client_config(_client_config(), scopes=SCOPES,
                                   redirect_uri=st.secrets["GOOGLE_OAUTH_REDIRECT_URI"])
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent select_account",  # force refresh_token + allow switching account
        state=state,
    )
    return auth_url

def exchange_code_save_creds(code: str) -> Credentials:
    """Exchange ?code=... for tokens and persist refresh_token in Firestore."""
    flow = Flow.from_client_config(_client_config(), scopes=SCOPES,
                                   redirect_uri=st.secrets["GOOGLE_OAUTH_REDIRECT_URI"])
    flow.fetch_token(code=code)
    creds = flow.credentials
    if not creds.refresh_token:
        raise RuntimeError("No refresh_token returned; consent must include 'offline' and 'prompt=consent'.")
    _save_creds_to_firestore(creds)
    return creds

def get_persistent_creds() -> Optional[Credentials]:
    """Load creds from Firestore and auto-refresh if needed."""
    creds = _load_creds_from_firestore()
    if not creds:
        return None
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_creds_to_firestore(creds)
    return creds
