import copy
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Main model, then backups. If one model is busy (503) or retired (404),
# the next one is tried automatically. Change them in backend/.env if needed.
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
_fallbacks = os.getenv("GEMINI_FALLBACK_MODELS", "gemini-3.1-flash-lite,gemini-3.5-flash,gemini-3.6-flash")
MODELS = [MODEL] + [m.strip() for m in _fallbacks.split(",") if m.strip() and m.strip() != MODEL]

ATTEMPTS_PER_MODEL = 2
BACKOFF_SECONDS = 1.5

_client_instance = None
_cache = {}


def _client():
    global _client_instance
    if _client_instance is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is missing in backend/.env")
        _client_instance = genai.Client(api_key=key)
    return _client_instance


def _classify(error):
    """Decide what to do after a failed AI call: retry, skip_model or fatal."""
    code = getattr(error, "code", None)
    text = str(error)
    if code in (401, 403) or "API key not valid" in text or "PERMISSION_DENIED" in text:
        return "fatal"
    if code in (400, 404) or "NOT_FOUND" in text or "INVALID_ARGUMENT" in text:
        return "skip_model"
    return "retry"  # 429, 500, 502, 503, 504, network errors, anything else


def generate_json(prompt, temperature=0.4, cache=True, required_keys=()):
    """Ask Gemini for JSON. Retries busy errors, falls back to other models, validates the result."""
    key = (prompt, temperature)
    if cache and key in _cache:
        return copy.deepcopy(_cache[key])

    client = _client()
    last_error = None
    for model in MODELS:
        for attempt in range(ATTEMPTS_PER_MODEL):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=temperature,
                    ),
                )
                data = json.loads(response.text)
                if not isinstance(data, dict) or any(k not in data for k in required_keys):
                    raise ValueError("AI returned an incomplete answer")
            except (json.JSONDecodeError, ValueError, TypeError) as e:
                last_error = e          # bad or incomplete output: just ask again
                continue
            except Exception as e:
                last_error = e
                kind = _classify(e)
                if kind == "fatal":
                    raise RuntimeError("Gemini rejected the request. Check GEMINI_API_KEY in backend/.env") from e
                if kind == "skip_model":
                    break               # this model is unavailable: go to the next one
                time.sleep(BACKOFF_SECONDS * (attempt + 1))
                continue

            if cache:
                if len(_cache) >= 64:
                    _cache.pop(next(iter(_cache)))
                _cache[key] = copy.deepcopy(data)
            return data

    print(f"[AI] every model failed. Last error: {last_error!r}")
    raise RuntimeError("The AI service is busy right now. Please wait a minute and try again.")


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
    return generate_json(prompt, temperature=0.4, required_keys=("weeks",))
