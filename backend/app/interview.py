import json

from google.genai import types

from app.planner import MODEL, _client


def _ask_json(prompt, temperature=0.4):
    client = _client()
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=temperature,
        ),
    )
    return json.loads(response.text)


def generate_questions(role, skills, count, difficulty):
    prompt = f"""
You are a technical interviewer hiring fresh graduates in India for the role "{role}".
The candidate's skills: {", ".join(skills) or "not specified"}.
Create {count} {difficulty}-level interview questions.
Mix: 60% technical, 20% project or scenario based, 20% behavioral.

Return ONLY JSON in exactly this shape:
{{
  "role": "{role}",
  "questions": [
    {{"id": 1, "type": "technical|project|behavioral", "question": "string", "ideal_points": ["key point a good answer covers"]}}
  ]
}}
"""
    return _ask_json(prompt, temperature=0.6)


def evaluate_answer(role, question, ideal_points, answer):
    prompt = f"""
You are a strict but fair interviewer for the role "{role}".
Question: {question}
Key points a good answer covers: {", ".join(ideal_points) or "use your judgement"}
Candidate's answer: \"\"\"{answer}\"\"\"

Score each from 0 to 10:
- clarity: is it well structured and easy to follow?
- technical_depth: is it correct and detailed?
- confidence: does it sound decisive, with examples?

Return ONLY JSON in exactly this shape:
{{
  "clarity": 0,
  "technical_depth": 0,
  "confidence": 0,
  "overall": 0,
  "strengths": ["string"],
  "improvements": ["string"],
  "better_answer": "a short model answer in 3-4 sentences"
}}
"""
    result = _ask_json(prompt, temperature=0.2)
    for key in ("clarity", "technical_depth", "confidence"):
        result[key] = max(0, min(10, int(result.get(key, 0))))
    result["overall"] = round(
        (result["clarity"] + result["technical_depth"] + result["confidence"]) / 3 * 10
    )
    return result