# PDF Table Diff Viewer

A FastAPI + Streamlit web application for comparing two PDF files page-by-page and identifying line-level differences with preserved line numbers.

## Features
- Upload two PDF files for comparison.
- Page-by-page text extraction using **pdfplumber**.
- Highlights:
  - Lines only in PDF 1
  - Lines only in PDF 2
  - Lines that differ at the same positions
- Preserves original line numbers for accurate review.
- FastAPI backend with a Streamlit interactive frontend.

## Requirements
- Python 3.10+

## Installation

Create a `requirements.txt` file containing:

## Install all dependencies:

```bash
pip install -r requirements.txt
```

## Run the Backend (FastAPI)

```bash
uvicorn backend_main:app --reload
```

## Run the Frontend (Streamlit)

```bash
streamlit run streamlit_app.py
```

## Web application Result page image

- output 1:

![screenshot:1](https://raw.githubusercontent.com/jayapandi540/pdf_checker/main/results_images/first_output_image.jpg)

- output 2:

![screenshot:2](https://raw.githubusercontent.com/jayapandi540/pdf_checker/main/results_images/second_output_image.jpg)

- output 3:

![screenshot:3](https://raw.githubusercontent.com/jayapandi540/pdf_checker/main/results_images/second_output_image.jpg)