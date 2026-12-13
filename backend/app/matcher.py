import json
from pathlib import Path

from sentence_transformers import SentenceTransformer, util

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ROLES = json.loads((DATA_DIR / "roles.json").read_text(encoding="utf-8"))

SIMILARITY_THRESHOLD = 0.75   # how close in meaning counts as "related"
RELATED_CREDIT = 0.6          # partial credit for a related skill
REQUIRED_WEIGHT = 80
NICE_WEIGHT = 20

_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def _score_skills(needed, have, have_emb):
    """Return (score 0-1, matched, related, missing) for a list of needed skills."""
    matched, related, missing = [], [], []
    if not needed:
        return 1.0, matched, related, missing

    model = get_model()
    points = 0.0
    for skill in needed:
        if skill in have:
            matched.append(skill)
            points += 1.0
            continue
        if have:
            emb = model.encode(skill, convert_to_tensor=True)
            sims = util.cos_sim(emb, have_emb)[0]
            idx = int(sims.argmax())
            if float(sims[idx]) >= SIMILARITY_THRESHOLD:
                related.append({"needed": skill, "you_have": have[idx]})
                points += RELATED_CREDIT
                continue
        missing.append(skill)
    return points / len(needed), matched, related, missing


def match_roles(candidate_skills):
    have = sorted(set(s.lower() for s in candidate_skills))
    have_emb = get_model().encode(have, convert_to_tensor=True) if have else None

    results = []
    for role, spec in ROLES.items():
        req_score, req_ok, req_rel, req_miss = _score_skills(spec["required"], have, have_emb)
        nice_score, nice_ok, nice_rel, nice_miss = _score_skills(spec["nice_to_have"], have, have_emb)
        percent = round(req_score * REQUIRED_WEIGHT + nice_score * NICE_WEIGHT)

        if req_miss:
            reason = "Missing required skills: " + ", ".join(req_miss)
        else:
            reason = "You cover all required skills for this role."

        results.append({
            "role": role,
            "match_percent": percent,
            "matched_skills": req_ok + nice_ok,
            "related_skills": req_rel + nice_rel,
            "missing_required": req_miss,
            "missing_nice_to_have": nice_miss,
            "explanation": reason,
        })

    results.sort(key=lambda r: r["match_percent"], reverse=True)
    return results


def list_roles():
    return list(ROLES.keys())