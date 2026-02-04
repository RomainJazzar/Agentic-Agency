from __future__ import annotations

import os
from typing import Dict, Any, List, Optional
import requests

class HelloWorkClient:
    """
    IMPORTANT:
    - Remplace seulement ces méthodes si l’API du prof a d’autres endpoints.
    - Le reste du projet ne change pas.
    """
    def __init__(self):
        self.base_url = os.getenv("HELLOWORK_BASE_URL", "").rstrip("/")
        self.api_key = os.getenv("HELLOWORK_API_KEY", "")

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    def search_offers(self, query: str, location: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        url = f"{self.base_url}/offers/search"  # placeholder
        payload = {"query": query, "location": location, "limit": limit}
        r = requests.post(url, json=payload, headers=self._headers(), timeout=20)
        r.raise_for_status()
        data = r.json()
        return data.get("offers", data)

    def get_offer(self, offer_id: str) -> Dict[str, Any]:
        url = f"{self.base_url}/offers/{offer_id}"  # placeholder
        r = requests.get(url, headers=self._headers(), timeout=20)
        r.raise_for_status()
        return r.json()
