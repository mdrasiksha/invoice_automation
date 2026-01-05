import os
import streamlit as st
from main import process_invoice



# Ensure folders exist
os.makedirs("samples", exist_ok=True)
os.makedirs("output", exist_ok=True)

st.title("AI Invoice Automation (Offline OCR)")

uploaded_file = st.file_uploader("Upload Invoice PDF", type=["pdf"])

if uploaded_file:
    pdf_path = os.path.join("samples", uploaded_file.name)

    with open(pdf_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    # ✅ REMOVE .pdf and FORCE .xlsx
    base_name = os.path.splitext(uploaded_file.name)[0]
    output_file = os.path.join("output", base_name + ".xlsx")

    process_invoice(pdf_path, output_file)

    st.success("Invoice processed successfully!")

    with open(output_file, "rb") as f:
        st.download_button(
            label="Download Excel",
            data=f,
            file_name=base_name + ".xlsx"
        )
