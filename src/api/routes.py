from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, EmailStr

from ..agents.graph import build_graph
from ..tools.pdf_ingest import ingest_cv_bytes
from ..tools.db import init_db

router = APIRouter()
graph = build_graph()
init_db()

class MatchRequest(BaseModel):
    user_email: EmailStr
    query: str
    location: Optional[str] = None
    threshold: Optional[int] = None
    notify: bool = False
    offers: Optional[List[Dict[str, Any]]] = None

@router.get("/health")
def health():
    return {"ok": True}

@router.post("/ingest/cv")
async def ingest_cv(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Upload a PDF file.")
    content = await file.read()
    info = ingest_cv_bytes(content, file.filename)
    return {"status": "ok", "ingested": info}

@router.post("/match")
def match(req: MatchRequest):
    state = req.model_dump()
    out = graph.invoke(state)
    return {"status": "ok", "results": out.get("results", [])}
