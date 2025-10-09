# services/google_login_once.py
import secrets, streamlit as st
from services.google_oauth import begin_oauth_flow_url, exchange_code_save_creds, get_persistent_creds

def ensure_google_oauth_once(button_label: str = "Authorize Google (one-time)"):
    # already stored?
    if get_persistent_creds():
        st.success("Google Docs/Drive is authorized (stored).")
        return True

    # handle callback
    qp = st.query_params
    if "code" in qp:
        try:
            exchange_code_save_creds(qp["code"])
            st.success("Google authorized and saved. You can remove this button now.")
            # clean URL
            st.query_params.clear()
            st.rerun()
        except Exception as e:
            st.error(f"Auth failed: {e}")
            return False

    # not authorized yet -> show link
    auth_url = begin_oauth_flow_url(secrets.token_urlsafe(16))
    st.link_button(button_label, auth_url, type="primary")
    return False
