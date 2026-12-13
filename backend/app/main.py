from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.matcher import list_roles, match_roles
from app.parser import parse_resume

from pydantic import BaseModel, Field
from app.planner import generate_learning_path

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


@app.get("/api/roles")
def roles():
    return list_roles()


def _read_pdf(file: UploadFile):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file")
    try:
        data = parse_resume(file.file)
    except Exception:
        raise HTTPException(status_code=422, detail="Could not read this PDF")
    if not data["raw_text"]:
        raise HTTPException(status_code=422, detail="No text found. Is it a scanned PDF?")
    return data


@app.post("/api/parse-resume")
async def parse(file: UploadFile = File(...)):
    return _read_pdf(file)


@app.post("/api/analyze-resume")
async def analyze(file: UploadFile = File(...), target_role: Optional[str] = Form(None)):
    data = _read_pdf(file)
    results = match_roles(data["skills"])

    response = {
        "profile": {k: data[k] for k in ("name", "email", "phone", "skills", "education")},
        "top_roles": results[:3],
        "all_roles": results,
    }
    if target_role:
        chosen = next((r for r in results if r["role"].lower() == target_role.lower()), None)
        if not chosen:
            raise HTTPException(status_code=404, detail="Unknown role")
        response["target_role"] = chosen
    return response
class PathRequest(BaseModel):
    role: str
    missing_skills: list[str] = []
    weeks: int = Field(8, ge=2, le=16)
    hours_per_week: int = Field(8, ge=1, le=40)


@app.post("/api/learning-path")
def learning_path(req: PathRequest):
    try:
        return generate_learning_path(
            req.role, req.missing_skills, req.weeks, req.hours_per_week
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=502, detail=f"AI service failed: {e}")