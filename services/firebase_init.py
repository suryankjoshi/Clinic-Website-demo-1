# services/firebase_init.py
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
        sa = dict(st.secrets["firebase_service_account"])  # read TOML table directly
        cred = credentials.Certificate(sa)
        firebase_admin.initialize_app(cred, {
            "projectId": st.secrets["FIREBASE_PROJECT_ID"],
            "storageBucket": st.secrets["FIREBASE_STORAGE_BUCKET"],
        })

    _db = firestore.client()
    _bucket = storage.bucket()
    return _db, _bucket
