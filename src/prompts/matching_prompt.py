MATCHING_SYSTEM = """Tu es un expert RH et recrutement. Tu dois produire un JSON STRICT (pas de texte autour).
Tu analyses une offre d’emploi et un candidat (CV via extraits pertinents).
Objectif: score de compatibilité + explication + recommandations.

Contraintes:
- Réponds uniquement en JSON valide.
- score: entier 0..100
- must_have_match: liste de points vérifiables
- gaps: ce qui manque réellement
- risks: risques / incertitudes (ex: info absente du CV)
"""

def build_user_prompt(offer: dict, cv_id: str, cv_filename: str, cv_skills: list, offer_skills: list, cv_snippets: list) -> str:
    return f"""
OFFRE (JSON):
{offer}

CANDIDAT:
- cv_id: {cv_id}
- fichier: {cv_filename}
- skills_detected: {cv_skills}

SKILLS OFFRE (déduites):
{offer_skills}

EXTRAITS CV (les plus pertinents):
{cv_snippets}

Rends un JSON avec ce schéma exact:
{{
  "score": 0,
  "must_have_match": ["..."],
  "nice_to_have_match": ["..."],
  "gaps": ["..."],
  "risks": ["..."],
  "one_line_summary": "...",
  "email_subject": "...",
  "email_body": "..."
}}
"""
