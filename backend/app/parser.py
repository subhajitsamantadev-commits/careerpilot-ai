import json
import re
from pathlib import Path

import pdfplumber

SKILLS_FILE = Path(__file__).resolve().parent.parent / "data" / "skills.json"
SKILLS = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))


def extract_text(file_obj) -> str:
    """Read all text from a PDF file object."""
    text = ""
    with pdfplumber.open(file_obj) as pdf:
        for page in pdf.pages:
            text += (page.extract_text() or "") + "\n"
    return text.strip()


def extract_email(text: str):
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    return m.group(0) if m else None


def extract_phone(text: str):
    m = re.search(r"(\+?\d{1,3}[\s-]?)?\d{10}", text.replace(" ", ""))
    return m.group(0) if m else None


def extract_skills(text: str):
    lower = text.lower()
    found = []
    for skill in SKILLS:
        if re.search(r"(?<![a-z])" + re.escape(skill) + r"(?![a-z])", lower):
            found.append(skill)
    return found


def extract_name(text: str):
    for line in text.splitlines():
        line = line.strip()
        if line and len(line.split()) <= 4 and "@" not in line:
            return line
    return None


def extract_education(text: str):
    keywords = ["b.tech", "btech", "b.e", "m.tech", "mtech", "bsc", "msc",
                "bca", "mca", "mba", "bachelor", "master", "diploma", "phd"]
    lines = []
    for line in text.splitlines():
        if any(k in line.lower() for k in keywords):
            lines.append(line.strip())
    return lines[:4]


def parse_resume(file_obj) -> dict:
    text = extract_text(file_obj)
    return {
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text),
        "education": extract_education(text),
        "raw_text": text,
    }