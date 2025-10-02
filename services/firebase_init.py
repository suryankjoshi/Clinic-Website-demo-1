# services/firebase_init.py
import os
import firebase_admin
from firebase_admin import credentials, firestore, storage

# Local dev: keep firebase_key.json in project root (and in .gitignore)
KEY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "firebase_key.json")
KEY_PATH = os.path.normpath(KEY_PATH)

# CHANGE THIS to your bucket (from Firebase Storage > Files)
FIREBASE_STORAGE_BUCKET = "YOUR_BUCKET.appspot.com"  # e.g., opd-website-xxxxx.appspot.com

_app = None
_db = None
_bucket = None

def init_firebase():
    global _app, _db, _bucket
    if _app is None:
        if not os.path.exists(KEY_PATH):
            raise FileNotFoundError(f"firebase_key.json not found at {KEY_PATH}")
        cred = credentials.Certificate(KEY_PATH)
        _app = firebase_admin.initialize_app(cred, {"storageBucket": FIREBASE_STORAGE_BUCKET})
        _db = firestore.client()
        _bucket = storage.bucket()  # uses the bucket set above
    return _db, _bucket
