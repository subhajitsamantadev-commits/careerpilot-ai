import re

from app.planner import generate_json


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
    # cache=False so every interview gets fresh questions
    return generate_json(prompt, temperature=0.6, cache=False, required_keys=("questions",))


def _score(value):
    """Turn 8, 8.4 or '8/10' into a whole number from 0 to 10."""
    match = re.search(r"\d+(?:\.\d+)?", str(value))
    if not match:
        return 0
    return max(0, min(10, round(float(match.group()))))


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
    result = generate_json(
        prompt, temperature=0.2, required_keys=("clarity", "technical_depth", "confidence")
    )
    for key in ("clarity", "technical_depth", "confidence"):
        result[key] = _score(result.get(key))
    result["overall"] = round(
        (result["clarity"] + result["technical_depth"] + result["confidence"]) / 3 * 10
    )
    result.setdefault("strengths", [])
    result.setdefault("improvements", [])
    result.setdefault("better_answer", "")
    return result 