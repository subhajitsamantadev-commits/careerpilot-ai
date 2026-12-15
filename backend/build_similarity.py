r"""Run this ONCE on your own computer (it needs sentence-transformers, already in your venv):

    .\venv\Scripts\python.exe build_similarity.py

It reads data/skills.json and data/roles.json, embeds every skill with the
all-MiniLM-L6-v2 model, and saves the cosine similarity of every skill pair to
data/skill_similarity.json. The deployed app then needs no PyTorch.
"""
import json
from pathlib import Path

try:
    from sentence_transformers import SentenceTransformer, util
except ImportError:
    raise SystemExit("Install it first:  pip install sentence-transformers")

DATA = Path(__file__).resolve().parent / "data"
skills = json.loads((DATA / "skills.json").read_text(encoding="utf-8"))
roles = json.loads((DATA / "roles.json").read_text(encoding="utf-8"))

names = set(s.lower() for s in skills)
for spec in roles.values():
    for group in ("required", "nice_to_have"):
        names.update(s.lower() for s in spec[group])
names = sorted(names)

model = SentenceTransformer("all-MiniLM-L6-v2")
embeddings = model.encode(names, convert_to_tensor=True)
sim = util.cos_sim(embeddings, embeddings)

table = {
    a: {b: round(float(sim[i][j]), 3) for j, b in enumerate(names) if i != j}
    for i, a in enumerate(names)
}
out = DATA / "skill_similarity.json"
out.write_text(json.dumps(table, separators=(",", ":")), encoding="utf-8")
print(f"Saved similarity for {len(names)} skills ({out.stat().st_size // 1024} KB) to {out}")