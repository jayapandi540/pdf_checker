from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from diff_core import PDFTableDiffChecker

app = FastAPI()

@app.get("/")
async def root():
    return {"status": "ok", "message": "FastAPI is running"}

@app.post("/compare")
async def compare_pdfs(
    file1: UploadFile = File(...),
    file2: UploadFile = File(...)
):
    if file1.content_type != "application/pdf" or file2.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Both files must be PDFs")

    data1 = await file1.read()
    data2 = await file2.read()

    checker = PDFTableDiffChecker(data1, data2, from_bytes=True)
    checker.run()
    return JSONResponse(content=checker.to_dict())
