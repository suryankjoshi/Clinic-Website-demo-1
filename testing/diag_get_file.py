import os, sys
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__)); REPO_ROOT = os.path.dirname(CURRENT_DIR)
if REPO_ROOT not in sys.path: sys.path.insert(0, REPO_ROOT)

from services.google_clients import get_drive_client

TEMPLATE_ID = "1SI689grzX7DN0YzK9rjo4CPbjce0XlfIE3O7j7DXW44"  # new TEST doc id

drive = get_drive_client()
meta = drive.files().get(
    fileId=TEMPLATE_ID,
    fields="id,name,mimeType,owners(emailAddress),permissions(emailAddress,role,deleted)",
    supportsAllDrives=True
).execute()

print("OK:", meta["id"], meta["name"], meta["mimeType"])
