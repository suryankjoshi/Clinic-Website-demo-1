# services/firebase_init.py
import json
import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore, storage

_db = None
_bucket = None

def init_firebase():
    global _db, _bucket
    if _db and _bucket:
        return _db, _bucket

    if not firebase_admin._apps:
        # Read everything from Streamlit Secrets
        sa = json.loads(st.secrets["FIREBASE_SERVICE_ACCOUNT_JSON"])
        cred = credentials.Certificate(sa)
        firebase_admin.initialize_app(cred, {
            "projectId": st.secrets["FIREBASE_PROJECT_ID"],
            "storageBucket": st.secrets["FIREBASE_STORAGE_BUCKET"],
        })

    _db = firestore.client()
    _bucket = storage.bucket()
    return _db, _bucket
