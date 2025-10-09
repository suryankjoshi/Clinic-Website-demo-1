# services/google_clients.py
import os, pickle, pathlib
from functools import lru_cache
from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials as SACreds
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

SCOPES = [
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive",  # full Drive under YOUR account
]

USE_OAUTH = True  # <-- use your account (fixes quota)

@lru_cache(maxsize=1)
def _get_creds():
    if USE_OAUTH:
        token_pkl = pathlib.Path("secrets/token.pickle")
        creds = None
        if token_pkl.exists():
            creds = pickle.loads(token_pkl.read_bytes())
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file("secrets/client_secret.json", SCOPES)
                creds = flow.run_local_server(port=0)
            token_pkl.write_bytes(pickle.dumps(creds))
        return creds
    else:
        sa_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON_PATH", "secrets/service_account.json")
        return SACreds.from_service_account_file(sa_path, scopes=SCOPES)

@lru_cache(maxsize=1)
def get_drive_client():
    return build("drive", "v3", credentials=_get_creds(), cache_discovery=False)

@lru_cache(maxsize=1)
def get_docs_client():
    return build("docs", "v1", credentials=_get_creds(), cache_discovery=False)
