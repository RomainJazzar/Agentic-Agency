## Agentic RH Matching (HelloWork + RAG + LangGraph + Email)

### Objectif
- Ingest des CV PDF -> chunking -> embeddings -> Vector DB (Qdrant)
- Récupérer des offres via HelloWork API
- Agent LangGraph : matching CV ↔ offres (score + justification + email)
- Envoi d'email si score >= threshold (anti-spam via SQLite)
- API REST via FastAPI
- Docker compose: API + Qdrant

---

## 1) Installation (local)
1) Copier `.env.example` en `.env` puis remplir:
- OPENAI_API_KEY / modèle
- HelloWork base_url + key
- SMTP (Outlook/Gmail/etc.)

2) Installer les dépendances:
```bash
python -m venv .venv
# Windows:
.\.venv\Scripts\activate
pip install -r requirements.txt
```

3) Lancer:
```bash
uvicorn src.main:app --reload
```

---

## 2) Run avec Docker (recommandé)
```bash
docker compose up --build
```

API: http://localhost:8000  
Qdrant: http://localhost:6333

---

## 3) Tester l'API
### Ingest un CV (PDF)
- `POST /ingest/cv` (multipart file)

### Matcher
- `POST /match` JSON:
```json
{
  "user_email":"you@example.com",
  "query":"Data Analyst Python SQL",
  "location":"Marseille",
  "threshold":78,
  "notify":true
}
```

---

## 4) Intégration HelloWork
Les endpoints dans `src/tools/hellowork_client.py` sont des placeholders.
➡️ Remplace seulement `search_offers()` et `get_offer()` selon le code fourni par votre prof.
Le reste du projet ne change pas.
