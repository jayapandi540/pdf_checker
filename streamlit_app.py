import base64
import streamlit as st
import requests

API_ROOT = "http://127.0.0.1:8000"
API_URL = f"{API_ROOT}/compare"

st.set_page_config(page_title="PDF Diff Checker", layout="wide")
st.markdown("## 📑 PDF Diff (Single Preview)")

# ---------- 1) Upload PDFs ----------
st.markdown("### 📤 Upload PDFs")
col1, col2 = st.columns(2)
with col1:
    file1 = st.file_uploader("PDF 1", type=["pdf"], key="pdf1")
with col2:
    file2 = st.file_uploader("PDF 2", type=["pdf"], key="pdf2")

# ---------- 2) Single compact preview ----------
st.markdown("### 👁️ Preview")
preview_choice = st.radio(
    "Select file to preview",
    options=["PDF 1", "PDF 2"],
    horizontal=True,
)

pdf_to_show = file1 if preview_choice == "PDF 1" else file2

if pdf_to_show is not None:
    pdf_bytes = pdf_to_show.getvalue()
    base64_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
    pdf_display = f"""
        <iframe src="data:application/pdf;base64,{base64_pdf}"
                width="100%" height="400px"
                style="border:1px solid #444; border-radius:4px;"
                type="application/pdf"></iframe>
    """
    st.markdown(pdf_display, unsafe_allow_html=True)
else:
    st.info("Upload a PDF to see the preview here.")

st.markdown("---")

# ---------- 3) Compare PDFs (below preview) ----------
st.markdown("### 🔍 Compare PDFs")
compare_btn = st.button("🚀 Run Comparison", use_container_width=True)

if compare_btn:
    if not file1 or not file2:
        st.warning("Please upload both PDFs before comparing.")
    else:
        files = {
            "file1": (file1.name, file1.getvalue(), "application/pdf"),
            "file2": (file2.name, file2.getvalue(), "application/pdf"),
        }
        try:
            with st.spinner("Comparing..."):
                resp = requests.post(API_URL, files=files, timeout=120)
        except requests.exceptions.RequestException as e:
            st.error(f"Request error: {e}")
        else:
            if resp.status_code != 200:
                st.error(f"API error {resp.status_code}: {resp.text}")
            else:
                data = resp.json()

                tab1, tab2, tab3 = st.tabs(["Only in pdf1", "Only in pdf2", "Different line"])

                # Only in PDF 1
                with tab1:
                    for page, lines in data["only_in_pdf1"].items():
                        with st.expander(f"Page {page}", expanded=False):
                            if lines:
                                for i, r in enumerate(lines, 1):
                                    st.write(f"{i}. {r}")
                            else:
                                st.write("No unique lines.")

                # Only in PDF 2
                with tab2:
                    for page, lines in data["only_in_pdf2"].items():
                        with st.expander(f"Page {page}", expanded=False):
                            if lines:
                                for i, r in enumerate(lines, 1):
                                    st.write(f"{i}. {r}")
                            else:
                                st.write("No unique lines.")

                # Differences
                with tab3:
                    for page, diffs in data["different_lines"].items():
                        with st.expander(f"Page {page}", expanded=False):
                            if diffs:
                                for d in diffs:
                                    st.markdown(f"**line {d['line_number']}**")
                                    st.write(f"PDF 1: {d['pdf1_text']}")
                                    st.write(f"PDF 2: {d['pdf2_text']}")
                                    st.markdown("---")
                            else:
                                st.write("No differing lines.")
