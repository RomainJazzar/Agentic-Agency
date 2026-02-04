from __future__ import annotations

import uuid
from typing import Dict, Any, List

import fitz  # PyMuPDF
from qdrant_client.http import models as qmodels

from .skill_extract import extract_skills
from .vector_store import get_embeddings, ensure_collection, upsert_points

def extract_pdf_text(pdf_bytes: bytes) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    parts = []
    for page in doc:
        parts.append(page.get_text("text"))
    return "\n".join(parts).strip()

def chunk_text(text: str, chunk_size: int = 900, overlap: int = 120) -> List[str]:
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunks.append(text[start:end])
        start = max(end - overlap, end)
    return chunks

def ingest_cv_bytes(pdf_bytes: bytes, filename: str) -> Dict[str, Any]:
    text = extract_pdf_text(pdf_bytes)
    chunks = chunk_text(text)

    emb = get_embeddings()
    dim = len(emb.embed_query("dimension_probe"))
    ensure_collection(dim)

    cv_id = str(uuid.uuid4())
    points = []

    for idx, chunk in enumerate(chunks):
        skills = extract_skills(chunk)
        vec = emb.embed_query(chunk)

        payload = {
            "cv_id": cv_id,
            "source": filename,
            "chunk_id": idx,
            "skills_str": ",".join(skills),
            **{f"has_{s.replace(' ', '_')}": (s in skills) for s in set(skills)},
            "text": chunk,
        }

        points.append(qmodels.PointStruct(id=str(uuid.uuid4()), vector=vec, payload=payload))

    upsert_points(points)
    return {"cv_id": cv_id, "filename": filename, "chunks": len(chunks), "chars": len(text)}
