from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.parser import parse_resume

app = FastAPI(title="CareerPilot AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"status": "CareerPilot AI is running"}


@app.post("/api/parse-resume")
async def parse(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file")
    try:
        data = parse_resume(file.file)
    except Exception:
        raise HTTPException(status_code=422, detail="Could not read this PDF")
    if not data["raw_text"]:
        raise HTTPException(status_code=422, detail="No text found. Is it a scanned PDF?")
    return data