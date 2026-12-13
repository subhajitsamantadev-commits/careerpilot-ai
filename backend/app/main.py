from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.interview import evaluate_answer, generate_questions
from app.matcher import list_roles, match_roles
from app.parser import parse_resume
from app.planner import generate_learning_path

from fastapi.responses import RedirectResponse

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"

app = FastAPI(title="CareerPilot AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse(url="/app/")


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
        raise HTTPException(status_code=502, detail=f"AI service failed: {e}")


class QuestionsRequest(BaseModel):
    role: str
    skills: list[str] = []
    count: int = Field(5, ge=1, le=10)
    difficulty: str = "beginner"


class EvaluateRequest(BaseModel):
    role: str
    question: str
    ideal_points: list[str] = []
    answer: str = Field(..., min_length=5, max_length=3000)


@app.post("/api/interview/questions")
def interview_questions(req: QuestionsRequest):
    try:
        return generate_questions(req.role, req.skills, req.count, req.difficulty)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI service failed: {e}")


@app.post("/api/interview/evaluate")
def interview_evaluate(req: EvaluateRequest):
    try:
        return evaluate_answer(req.role, req.question, req.ideal_points, req.answer)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI service failed: {e}")


# Keep this at the very end so it does not override the API routes
app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")