import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ROLES = json.loads((DATA_DIR / "roles.json").read_text(encoding="utf-8"))

# Cosine similarity between every pair of skills, computed once with the
# all-MiniLM-L6-v2 model by build_similarity.py. Because every skill comes from
# a fixed list (skills.json / roles.json), the deployed app needs no PyTorch.
_SIM_FILE = DATA_DIR / "skill_similarity.json"
if _SIM_FILE.exists():
    SIMILARITY = json.loads(_SIM_FILE.read_text(encoding="utf-8"))
else:
    SIMILARITY = {}
    print("[matcher] data/skill_similarity.json not found. Run build_similarity.py once.")

SIMILARITY_THRESHOLD = 0.75   # how close in meaning counts as "related"
RELATED_CREDIT = 0.6          # partial credit for a related skill
REQUIRED_WEIGHT = 80
NICE_WEIGHT = 20

_model = None
_live_cache = {}


def _live_similarity(a, b):
    """Fallback for a skill pair that is not in the precomputed table (needs sentence-transformers)."""
    global _model
    key = tuple(sorted((a, b)))
    if key in _live_cache:
        return _live_cache[key]
    try:
        from sentence_transformers import SentenceTransformer, util
    except ImportError:
        return 0.0
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    ea, eb = _model.encode([a, b], convert_to_tensor=True)
    value = float(util.cos_sim(ea, eb)[0][0])
    _live_cache[key] = value
    return value


def similarity(a, b):
    if a == b:
        return 1.0
    row = SIMILARITY.get(a)
    if row is not None and b in row:
        return row[b]
    return _live_similarity(a, b)


def _score_skills(needed, have):
    """Return (score 0-1, matched, related, missing) for a list of needed skills."""
    matched, related, missing = [], [], []
    if not needed:
        return 1.0, matched, related, missing

    points = 0.0
    for skill in needed:
        if skill in have:
            matched.append(skill)
            points += 1.0
            continue
        best, best_sim = None, 0.0
        for owned in have:
            sim = similarity(skill, owned)
            if sim > best_sim:
                best, best_sim = owned, sim
        if best is not None and best_sim >= SIMILARITY_THRESHOLD:
            related.append({"needed": skill, "you_have": best})
            points += RELATED_CREDIT
            continue
        missing.append(skill)
    return points / len(needed), matched, related, missing


def match_roles(candidate_skills):
    have = sorted(set(s.lower() for s in candidate_skills))

    results = []
    for role, spec in ROLES.items():
        req_score, req_ok, req_rel, req_miss = _score_skills(spec["required"], have)
        nice_score, nice_ok, nice_rel, nice_miss = _score_skills(spec["nice_to_have"], have)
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