import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

_client_instance = None


def _client():
    global _client_instance
    if _client_instance is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is missing in backend/.env")
        _client_instance = genai.Client(api_key=key)
    return _client_instance


def generate_learning_path(role, missing_skills, weeks, hours_per_week):
    prompt = f"""
You are a career mentor for Indian engineering students and freshers.
Create a {weeks}-week learning roadmap for the role "{role}".
The student studies about {hours_per_week} hours per week.
Skills the student is missing: {", ".join(missing_skills) or "none, so focus on projects and interview prep"}.

Rules:
- Use only FREE resources (YouTube, freeCodeCamp, NPTEL, official docs, Kaggle).
- Each week has a clear theme, 2-4 concrete tasks, 1-2 free resources, and one small deliverable.
- The last week must be a portfolio project and interview preparation.

Return ONLY JSON in exactly this shape:
{{
  "role": "{role}",
  "total_weeks": {weeks},
  "weeks": [
    {{
      "week": 1,
      "theme": "string",
      "skills_covered": ["string"],
      "tasks": ["string"],
      "resources": [{{"title": "string", "type": "video|course|docs|practice"}}],
      "deliverable": "string"
    }}
  ]
}}
"""
    client = _client()
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.4,
        ),
    )
    return json.loads(response.text)
