"""Hybrid score = 50% semantic similarity + 30% skill match + 20% ATS formatting."""
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from parser import ats_check, find_skills

WEIGHTS = {"semantic": 0.5, "skills": 0.3, "ats": 0.2}


def chunk(text, size=120, overlap=30):
    """MiniLM only reads about 256 tokens at once, so long documents are split."""
    words = text.split()
    return [" ".join(words[i:i + size]) for i in range(0, max(len(words) - overlap, 1), size - overlap)]


def embed_document(model, text):
    return np.mean(model.encode(chunk(text)), axis=0)


def score_resume(model, text, jd, info):
    similarity = cosine_similarity([embed_document(model, text)], [embed_document(model, jd)])[0][0]
    semantic = float(np.clip(similarity, 0, 1) * 100)
    required, have = find_skills(jd), find_skills(text)
    matched = [s for s in required if s in have]
    skills = 100 * len(matched) / len(required) if required else 0.0
    ats, issues = ats_check(text, info)
    final = WEIGHTS["semantic"] * semantic + WEIGHTS["skills"] * skills + WEIGHTS["ats"] * ats
    return {"final": round(final, 1), "semantic": round(semantic, 1), "skills": round(skills, 1),
            "ats": ats, "matched": matched, "missing": [s for s in required if s not in have],
            "all_skills": have, "issues": issues}


def explain(c):
    d = c["details"]
    return (f"**{c['name']}** is ranked #{c['rank']} with {d['final']}/100 = "
            f"0.5 × {d['semantic']} (semantic) + 0.3 × {d['skills']} (skills) + 0.2 × {d['ats']} (ATS).\n\n"
            f"- Matched skills: {', '.join(d['matched']) or 'none'}\n"
            f"- Missing skills: {', '.join(d['missing']) or 'none'}\n"
            f"- Formatting issues: {', '.join(d['issues']) or 'none'}")
