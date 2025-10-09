# pages/Fetch_Prescription_PDF.py
import base64
from datetime import datetime
import streamlit as st
from services.firebase_init import init_firebase

st.set_page_config(page_title="Fetch Prescription PDF", page_icon="📄")
st.title("Prescription PDF – Preview & Download")

db, bucket = init_firebase()

patient_id = st.text_input("Patient ID", "")
visit_id = st.text_input(
    "Visit ID (ddmmyyyy)", datetime.now().strftime("%d%m%Y")
)

if st.button("Fetch PDF"):
    if not patient_id.strip() or not visit_id.strip():
        st.error("Enter patient ID and visit ID.")
        st.stop()

    doc_ref = db.collection("patients").document(patient_id)\
                .collection("visits").document(visit_id)
    snap = doc_ref.get()
    if not snap.exists:
        st.warning("Visit not found.")
        st.stop()

    data = snap.to_dict() or {}
    url = data.get("prescription_pdf_url")
    path = data.get("prescription_pdf_path")

    pdf_bytes = None
    preview_html = None

    # Prefer stored download URL (fast path)
    if url:
        st.success("Found stored download URL.")
        # Inline preview via iframe
        st.components.v1.html(
            f'<iframe src="{url}" width="100%" height="700px" style="border:1px solid #444;border-radius:8px;"></iframe>',
            height=720
        )
        # Optional: also load bytes for download button (if you want local download)
        if path:
            try:
                blob = bucket.blob(path)
                pdf_bytes = blob.download_as_bytes()
            except Exception:
                pdf_bytes = None
        # If no bytes, just give a link button
        if pdf_bytes:
            st.download_button("Download PDF", data=pdf_bytes, file_name=f"{visit_id}.pdf", mime="application/pdf")
        else:
            st.link_button("Open in new tab", url)
        st.stop()

    # If no stored URL, try fetching via Storage path
    if path:
        try:
            blob = bucket.blob(path)
            pdf_bytes = blob.download_as_bytes()
        except Exception as e:
            st.error(f"Could not fetch from Storage path.\n{e}")
            st.stop()

        # Preview using data URI
        b64 = base64.b64encode(pdf_bytes).decode("utf-8")
        preview_html = f'''
        <iframe
            src="data:application/pdf;base64,{b64}"
            width="100%" height="700px"
            style="border:1px solid #444;border-radius:8px;"
        ></iframe>
        '''
        st.components.v1.html(preview_html, height=720)
        st.download_button("Download PDF", data=pdf_bytes, file_name=f"{visit_id}.pdf", mime="application/pdf")
    else:
        st.info("No prescription_pdf_url or prescription_pdf_path stored on this visit.")
