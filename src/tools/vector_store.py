from __future__ import annotations
import os
from typing import List, Optional, Tuple

from dotenv import load_dotenv
load_dotenv()

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from langchain_openai import OpenAIEmbeddings

def get_embeddings():
    # Fast, no torch, no cuda.
    # You can change the model if your prof wants a specific one.
    return OpenAIEmbeddings(
        api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small"),
    )

def get_qdrant() -> Tuple[QdrantClient, str]:
    url = os.getenv("QDRANT_URL", "http://qdrant:6333")
    collection = os.getenv("QDRANT_COLLECTION", "cv_chunks")
    return QdrantClient(url=url), collection

def ensure_collection(dim: int):
    client, collection = get_qdrant()
    collections = [c.name for c in client.get_collections().collections]
    if collection in collections:
        return
    client.create_collection(
        collection_name=collection,
        vectors_config=qmodels.VectorParams(size=dim, distance=qmodels.Distance.COSINE),
    )

def upsert_points(points: List[qmodels.PointStruct]):
    client, collection = get_qdrant()
    client.upsert(collection_name=collection, points=points)

def search(query_vector: List[float], limit: int = 20, filter_: Optional[qmodels.Filter] = None):
    client, collection = get_qdrant()
    return client.search(collection_name=collection, query_vector=query_vector, limit=limit, query_filter=filter_)
