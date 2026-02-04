from __future__ import annotations

import re
import unicodedata
from typing import List, Dict

SKILLS_DB = [
    "python", "java", "javascript", "react", "sql", "aws", "docker", "kubernetes",
    "machine learning", "communication", "anglais", "gestion de projet"
]

def _normalize(text: str) -> str:
    text = text.lower()
    text = "".join(
        ch for ch in unicodedata.normalize("NFD", text)
        if unicodedata.category(ch) != "Mn"
    )
    text = re.sub(r"\s+", " ", text).strip()
    return text

def _compile_patterns(skills: List[str]) -> Dict[str, re.Pattern]:
    patterns = {}
    for s in skills:
        s_norm = _normalize(s)
        if " " in s_norm:
            pat = re.compile(rf"\b{re.escape(s_norm)}\b", re.IGNORECASE)
        else:
            pat = re.compile(rf"\b{re.escape(s_norm)}\b", re.IGNORECASE)
        patterns[s_norm] = pat
    return patterns

_PATTERNS = _compile_patterns(SKILLS_DB)

def extract_skills(text: str) -> List[str]:
    t = _normalize(text)
    found = []
    for skill_norm, pat in _PATTERNS.items():
        if pat.search(t):
            found.append(skill_norm)
    return found
