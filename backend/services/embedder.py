from sentence_transformers import SentenceTransformer
from typing import List, Dict
import numpy as np

_model = None

def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        print("Loading embedding model... (first time only)")
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        print("Embedding model loaded.")
    return _model

def embed_texts(texts: List[str]) -> np.ndarray:
    model = get_model()
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    return embeddings

def embed_query(query: str) -> np.ndarray:
    model = get_model()
    embedding = model.encode([query], normalize_embeddings=True)
    return embedding[0]

