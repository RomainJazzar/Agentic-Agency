from __future__ import annotations

import os
import json
from typing import Any, Dict, List, TypedDict

from dotenv import load_dotenv
load_dotenv()

from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI

from ..tools.hellowork_client import HelloWorkClient
from ..tools.skill_extract import extract_skills
from ..tools.vector_store import get_embeddings, search
from ..tools.db import already_notified, save_notification
from ..tools.mailer import send_email
from ..prompts.matching_prompt import MATCHING_SYSTEM, build_user_prompt

DEFAULT_THRESHOLD = int(os.getenv("DEFAULT_THRESHOLD", "78"))
MAX_LLM_EVALS_PER_OFFER = int(os.getenv("MAX_LLM_EVALS_PER_OFFER", "5"))
TOP_K_CHUNKS_PER_CV = int(os.getenv("TOP_K_CHUNKS_PER_CV", "4"))

class MatchState(TypedDict, total=False):
    user_email: str
    query: str
    location: str
    threshold: int
    notify: bool
    offers: List[Dict[str, Any]]
    results: List[Dict[str, Any]]

def _offer_to_text(offer: Dict[str, Any]) -> str:
    parts = []
    for k in ["title", "jobTitle", "name", "description", "content", "skills", "profile"]:
        v = offer.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v.strip())
        if isinstance(v, list):
            parts.append(" ".join([str(x) for x in v]))
    return "\n".join(parts).strip()

def node_fetch_offers(state: MatchState) -> MatchState:
    offers = state.get("offers")
    if offers:
        return state
    client = HelloWorkClient()
    state["offers"] = client.search_offers(state["query"], state.get("location"), limit=10)
    return state

def node_match(state: MatchState) -> MatchState:
    llm = ChatOpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=float(os.getenv("OPENAI_TEMPERATURE", "0")),
    )

    emb = get_embeddings()
    threshold = int(state.get("threshold") or DEFAULT_THRESHOLD)
    notify = bool(state.get("notify", False))
    user_email = state["user_email"]

    all_results: List[Dict[str, Any]] = []

    for offer in state.get("offers", [])[:10]:
        offer_text = _offer_to_text(offer)
        if not offer_text:
            continue

        offer_skills = extract_skills(offer_text)
        qvec = emb.embed_query(offer_text)

        hits = search(qvec, limit=40)

        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for h in hits:
            payload = getattr(h, "payload", None) or {}
            cv_id = payload.get("cv_id")
            if not cv_id:
                continue
            grouped.setdefault(cv_id, []).append({
                "score": float(getattr(h, "score", 0.0)),
                "text": payload.get("text", ""),
                "source": payload.get("source", ""),
                "skills_str": payload.get("skills_str", ""),
            })

        scored = []
        for cv_id, items in grouped.items():
            items_sorted = sorted(items, key=lambda x: x["score"], reverse=True)
            top_items = items_sorted[:TOP_K_CHUNKS_PER_CV]
            embed_score = sum(x["score"] for x in top_items) / max(1, len(top_items))

            cv_skills_set = set()
            for it in items_sorted[:8]:
                for s in (it.get("skills_str") or "").split(","):
                    s = s.strip()
                    if s:
                        cv_skills_set.add(s)

            offer_set = set(offer_skills)
            skill_score = (len(cv_skills_set.intersection(offer_set)) / len(offer_set)) if offer_set else 0.0

            combined = 0.65 * embed_score + 0.35 * skill_score
            scored.append((cv_id, combined, top_items, sorted(cv_skills_set)))

        scored.sort(key=lambda x: x[1], reverse=True)
        top_for_llm = scored[:MAX_LLM_EVALS_PER_OFFER]

        offer_key = str(offer.get("id") or offer.get("offer_id") or offer.get("url") or offer.get("link") or offer.get("title") or "offer")
        offer_title = offer.get("title") or offer.get("jobTitle") or offer.get("name") or "Offre"

        for cv_id, pre_score, snippets, cv_skills in top_for_llm:
            cv_filename = snippets[0].get("source") if snippets else "unknown.pdf"
            cv_snippets = [s["text"][:900] for s in snippets if s.get("text")]

            user_prompt = build_user_prompt(
                offer=offer,
                cv_id=cv_id,
                cv_filename=cv_filename,
                cv_skills=cv_skills,
                offer_skills=offer_skills,
                cv_snippets=cv_snippets,
            )

            resp = llm.invoke([
                {"role": "system", "content": MATCHING_SYSTEM},
                {"role": "user", "content": user_prompt},
            ])

            try:
                data = json.loads(resp.content)
            except Exception:
                data = {
                    "score": int(pre_score * 100),
                    "must_have_match": [],
                    "nice_to_have_match": [],
                    "gaps": ["Réponse LLM non parseable (JSON invalide)."],
                    "risks": ["LLM output parsing failed."],
                    "one_line_summary": "Match estimé (fallback)",
                    "email_subject": f"Match CV ↔ Offre {offer_title} ({int(pre_score*100)}/100)",
                    "email_body": "Le modèle n'a pas renvoyé un JSON valide. Score fallback appliqué.",
                }

            final_score = int(data.get("score", 0))
            result: Dict[str, Any] = {
                "offer_key": offer_key,
                "offer_title": offer_title,
                "cv_id": cv_id,
                "cv_filename": cv_filename,
                "score": final_score,
                "pre_score": float(pre_score),
                "llm": data,
            }

            if notify and final_score >= threshold:
                if not already_notified(user_email, offer_key, cv_id):
                    subject = data.get("email_subject") or f"Match trouvé: {offer_title} ({final_score}/100)"
                    body = data.get("email_body") or json.dumps(data, ensure_ascii=False, indent=2)
                    send_email(user_email, subject, body)
                    save_notification(user_email, offer_key, cv_id, final_score)
                    result["email_sent"] = True
                else:
                    result["email_sent"] = False
                    result["email_reason"] = "already_notified"
            else:
                result["email_sent"] = False

            all_results.append(result)

    state["results"] = sorted(all_results, key=lambda r: r["score"], reverse=True)
    return state

def build_graph():
    g = StateGraph(MatchState)
    g.add_node("fetch_offers", node_fetch_offers)
    g.add_node("match", node_match)
    g.set_entry_point("fetch_offers")
    g.add_edge("fetch_offers", "match")
    g.add_edge("match", END)
    return g.compile()
