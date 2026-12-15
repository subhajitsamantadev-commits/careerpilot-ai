# CareerPilot AI 🚀

**From resume to job-ready: an AI career intelligence platform for students and freshers.**

Built for **SVC Buildathon 2026** · Problem Statement 01: *AI-Powered Education & Career Intelligence Platform*

**Live demo:** https://careerpilot-ai-ryem.onrender.com/app/

> The demo runs on a free server. If it has been idle, the first load can take about a minute.

CareerPilot AI connects the whole career journey in one closed loop. Upload a resume, see which roles you fit, understand your skill gaps, get a week-by-week learning plan, practise a mock interview, and track a readiness score.

## Features

| Stage | Feature | What you get |
|---|---|---|
| 1 | **AI Resume Analyzer** | Name, contact details, education and detected skills from a PDF resume |
| 2 | **Career Recommendation Engine** | 12 roles ranked by match percentage |
| 3 | **Skill Gap Analysis** | Skills you have, related skills, missing required skills, and an explanation |
| 4 | **Personalized Learning Path** | Week-by-week roadmap with tasks, free resources and a deliverable per week |
| 5 | **AI Mock Interview** | 5 role-specific questions, scores for clarity, technical depth and confidence, plus feedback |
| 6 | **Readiness Score** | 70% skill match + 30% interview performance |

## What makes it different

- **Explainable:** every score shows why (for example, "Missing required skills: docker, aws").
- **Real ML, not just a chatbot wrapper:** skills are matched using sentence embeddings (`all-MiniLM-L6-v2`) and cosine similarity. Related skills earn partial credit. Similarities are precomputed once, so the server needs no PyTorch.
- **LLM only for generation:** roadmaps, interview questions and answer feedback come from Gemini. Numeric scoring is calculated in code for consistency.
- **Private by design:** resumes are processed in memory and never stored. The resume file is never sent to the LLM.
- **Free to run:** free API tier, free open-source model, free learning resources.

## Architecture

```
Browser (HTML + Tailwind + JS)
        |
        v
FastAPI backend (Python, Uvicorn)
   |            |               |
   v            v               v
Resume       Matching        Google Gemini API
Parser       Engine          (roadmap, interview
(pdfplumber) (precomputed    questions, scoring)
             MiniLM table)
   \            /
    skills.json, roles.json,
    skill_similarity.json
```

## Tech stack

Python 3, FastAPI, Uvicorn, Pydantic, pdfplumber, sentence-transformers (used offline to build the similarity table), Google Gemini API (`google-genai`), python-dotenv, HTML, Tailwind CSS, JavaScript. Hosted on Render.

## Project structure

```
careerpilot-ai/
  backend/
    app/
      main.py         API routes, validation, serves the frontend
      parser.py       PDF text extraction and resume parsing
      matcher.py      embeddings, similarity, role ranking
      planner.py      Gemini client and learning path generator
      interview.py    interview questions and answer scoring
    data/
      skills.json     48 skills
      roles.json      12 roles (required and nice-to-have skills)
      skill_similarity.json  precomputed skill similarity
    build_similarity.py   builds skill_similarity.json (run once)
    requirements.txt
    .env.example
  frontend/
    index.html        single-page interface
  run.bat             starts the app locally on Windows
  Dockerfile
  README.md
```

## Getting started

**You need:** Python 3.10 or newer, Git, and a free Gemini API key from [aistudio.google.com](https://aistudio.google.com).

```bash
git clone https://github.com/subhajitsamantadev-commits/careerpilot-ai.git
cd careerpilot-ai/backend

python -m venv venv
# Windows:        venv\Scripts\activate
# macOS / Linux:  source venv/bin/activate

pip install -r requirements.txt
```

Create your environment file:

```bash
# Windows:        copy .env.example .env
# macOS / Linux:  cp .env.example .env
```

Open `.env` and set your values:

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

> Gemini model names change over time. If you see a `404 NOT_FOUND` model error, open Google AI Studio, pick a current Flash model and put its name in `GEMINI_MODEL`.

Run the app:

```bash
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/app/** in your browser. Interactive API docs are at **http://127.0.0.1:8000/docs**.

No model download is needed. Skill similarities are already stored in `backend/data/skill_similarity.json`. On Windows you can also double-click `run.bat` to start the app.

## Rebuild the similarity table (optional)

Only needed if you change `skills.json` or `roles.json`:

```bash
pip install sentence-transformers
python build_similarity.py
```

## Deploy on Render (free)

1. Create a **Web Service** from this GitHub repository, language **Python 3**.
2. Build command: `pip install -r backend/requirements.txt`
3. Start command: `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Environment variables: `GEMINI_API_KEY`, `GEMINI_MODEL`, and `PYTHON_VERSION` (for example `3.12.8`).

## How to use

1. Upload a text-based PDF resume and click **Analyze resume**.
2. Review your profile, the ranked roles and the skill gap. Click any role to switch.
3. Click **Generate roadmap** for a personalized learning plan.
4. Click **Start interview**, answer the five questions and read the feedback.
5. Finish the interview to see your readiness score.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/roles` | List supported roles |
| POST | `/api/parse-resume` | Parse a PDF resume into structured data |
| POST | `/api/analyze-resume` | Parse and rank all roles (optional `target_role`) |
| POST | `/api/learning-path` | Generate a week-by-week roadmap |
| POST | `/api/interview/questions` | Generate interview questions |
| POST | `/api/interview/evaluate` | Score an interview answer |

## How scoring works

- Each role has **required** skills (80% weight) and **nice-to-have** skills (20% weight).
- A skill you list earns full credit. A closely related skill (precomputed cosine similarity of at least 0.75) earns 0.6 credit. A missing skill earns none.
- `match % = round(80 x required_score + 20 x nice_to_have_score)`
- Interview answers are scored 0 to 10 on clarity, technical depth and confidence. The overall score and the readiness score are calculated in code.

## Limitations

- Skill detection uses a 48-skill dictionary, so skills outside it are not recognised.
- Scanned (image-only) PDFs are not supported yet.
- The free demo server sleeps when idle, so the first request after a pause is slow.
- Scores are guidance for self-improvement, not hiring decisions.

## Future work

Larger datasets from public job postings, OCR for scanned resumes, full ATS analysis, user accounts with progress history, voice mock interviews, Bengali and Hindi support, and the other Problem Statement 01 areas (admission assistant, student performance prediction).

## Security

Never commit your real API key. `.env` is excluded by `.gitignore`. Use `.env.example` as the template.

## Author

Subhajit Samanta (solo participant)

Documentation: see the project documentation PDF submitted with this project.