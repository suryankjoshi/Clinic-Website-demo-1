# services/firebase_init.py
import firebase_admin
from firebase_admin import credentials, firestore, storage

# 🔑 Path to your service account key file
KEY_PATH = r"C:\Users\surya\Desktop\Clinic_Website_1\firebase_key.json"

# 🔑 Your Firebase Storage bucket name (from Firebase Console → Storage)
FIREBASE_STORAGE_BUCKET = "opd-website-5fbf2.firebasestorage.app" # change this

def init_firebase():
    """
    Initialize Firebase once and return Firestore + Storage clients.
    Safe for Streamlit reloads.
    """
    # Only initialize once (avoid Streamlit rerun warnings)
    if not firebase_admin._apps:
        cred = credentials.Certificate(KEY_PATH)
        firebase_admin.initialize_app(cred, {"storageBucket": FIREBASE_STORAGE_BUCKET})
    
    db = firestore.client()
    bucket = storage.bucket()
    return db, bucket
