import os
import json
import pickle
import hashlib
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

import fitz
import chromadb
from rank_bm25 import BM25Okapi
import numpy as np

from services.chunker import chunk_text
from services.embedder import embed_texts, embed_query

UPLOADS_DIR = Path(__file__).parent.parent / "uploads"
VECTORSTORE_DIR = Path(__file__).parent.parent / "vectorstore"
BM25_DIR = Path(__file__).parent.parent / "bm25_index"
DOCS_REGISTRY = Path(__file__).parent.parent / "docs_registry.json"

UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)
BM25_DIR.mkdir(parents=True, exist_ok=True)

_chroma_client = None
_collection = None
_bm25_data = None


def _get_collection():
    global _chroma_client, _collection
    if _collection is None:
        _chroma_client = chromadb.PersistentClient(path=str(VECTORSTORE_DIR))
        _collection = _chroma_client.get_or_create_collection(
            name="jarvis_docs",
            metadata={"hnsw:space": "cosine"}
        )
    return _collection


def _load_bm25_data() -> dict:
    global _bm25_data
    bm25_file = BM25_DIR / "bm25_data.pkl"
    if bm25_file.exists():
        with open(bm25_file, "rb") as f:
            _bm25_data = pickle.load(f)
    else:
        _bm25_data = {"corpus": [], "chunk_ids": [], "bm25": None}
    return _bm25_data


def _save_bm25_data(data: dict):
    global _bm25_data
    _bm25_data = data
    bm25_file = BM25_DIR / "bm25_data.pkl"
    with open(bm25_file, "wb") as f:
        pickle.dump(data, f)


def _load_registry() -> dict:
    if DOCS_REGISTRY.exists():
        return json.loads(DOCS_REGISTRY.read_text())
    return {"documents": []}


def _save_registry(registry: dict):
    DOCS_REGISTRY.write_text(json.dumps(registry, indent=2))


def _extract_text(file_path: Path) -> str:
    suffix = file_path.suffix.lower()

    if suffix == ".txt":
        return file_path.read_text(encoding="utf-8", errors="ignore")

    if suffix == ".pdf":
        doc = fitz.open(str(file_path))
        text = ""

        for page_num in range(len(doc)):
            page = doc[page_num]
            page_text = page.get_text()

            if len(page_text.strip()) < 50:
                try:
                    import pytesseract
                    from PIL import Image
                    import io

                    mat = fitz.Matrix(2.0, 2.0)
                    pix = page.get_pixmap(matrix=mat)
                    img_data = pix.tobytes("png")
                    img = Image.open(io.BytesIO(img_data))
                    page_text = pytesseract.image_to_string(img)
                except Exception as ocr_err:
                    print(f"OCR failed for page {page_num}: {ocr_err}")
                    page_text = ""

            text += page_text + "\n"

        doc.close()

        if not text.strip():
            raise ValueError("Could not extract text from PDF — OCR may have failed")

        return text

    raise ValueError(f"Unsupported file type: {suffix}")


def _file_hash(file_path: Path) -> str:
    return hashlib.md5(file_path.read_bytes()).hexdigest()


async def ingest_document(file_path: Path, filename: str) -> dict:
    try:
        registry = _load_registry()
        file_hash = _file_hash(file_path)

        existing = [d for d in registry["documents"] if d["hash"] == file_hash]
        if existing:
            return {
                "status": "already_exists",
                "filename": filename,
                "spoken": f"{filename} is already in my knowledge base."
            }

        text = _extract_text(file_path)
        if not text.strip():
            return {"error": "Could not extract text from file"}

        chunks = chunk_text(text, chunk_size=500, overlap=50)
        if not chunks:
            return {"error": "No chunks generated from document"}

        collection = _get_collection()
        doc_id = f"doc_{file_hash[:8]}"

        texts = [c["text"] for c in chunks]
        embeddings = embed_texts(texts)

        ids = [f"{doc_id}_chunk_{c['chunk_index']}" for c in chunks]
        metadatas = [
            {
                "doc_id": doc_id,
                "filename": filename,
                "chunk_index": c["chunk_index"],
                "word_count": c["word_count"],
                "uploaded_at": datetime.now().isoformat(),
            }
            for c in chunks
        ]

        collection.add(
            ids=ids,
            embeddings=embeddings.tolist(),
            documents=texts,
            metadatas=metadatas,
        )

        bm25_data = _load_bm25_data()
        tokenized = [t.lower().split() for t in texts]
        bm25_data["corpus"].extend(tokenized)
        bm25_data["chunk_ids"].extend(ids)
        bm25_data["bm25"] = BM25Okapi(bm25_data["corpus"])
        _save_bm25_data(bm25_data)

        registry["documents"].append({
            "doc_id": doc_id,
            "filename": filename,
            "hash": file_hash,
            "chunk_count": len(chunks),
            "char_count": len(text),
            "uploaded_at": datetime.now().isoformat(),
        })
        _save_registry(registry)

        return {
            "status": "success",
            "doc_id": doc_id,
            "filename": filename,
            "chunks": len(chunks),
            "spoken": f"I've read {filename} and indexed {len(chunks)} sections. You can now ask me questions about it."
        }

    except Exception as e:
        return {"error": str(e)}


def hybrid_search(query: str, top_k: int = 5, alpha: float = 0.7) -> List[Dict]:
    try:
        collection = _get_collection()
        if collection.count() == 0:
            return []

        query_embedding = embed_query(query)
        dense_results = collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=min(top_k * 2, collection.count()),
            include=["documents", "metadatas", "distances"]
        )

        dense_chunks = {}
        if dense_results["ids"][0]:
            for i, chunk_id in enumerate(dense_results["ids"][0]):
                distance = dense_results["distances"][0][i]
                score = 1 - distance
                dense_chunks[chunk_id] = {
                    "text": dense_results["documents"][0][i],
                    "metadata": dense_results["metadatas"][0][i],
                    "dense_score": score,
                    "bm25_score": 0.0,
                    "hybrid_score": 0.0,
                }

        bm25_data = _load_bm25_data()
        if bm25_data.get("bm25") and bm25_data.get("chunk_ids"):
            tokenized_query = query.lower().split()
            bm25_scores = bm25_data["bm25"].get_scores(tokenized_query)

            max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1
            normalized_bm25 = bm25_scores / max_bm25

            top_bm25_indices = np.argsort(bm25_scores)[::-1][:top_k * 2]
            for idx in top_bm25_indices:
                if idx < len(bm25_data["chunk_ids"]):
                    chunk_id = bm25_data["chunk_ids"][idx]
                    bm25_score = float(normalized_bm25[idx])
                    if chunk_id in dense_chunks:
                        dense_chunks[chunk_id]["bm25_score"] = bm25_score
                    else:
                        try:
                            result = collection.get(
                                ids=[chunk_id],
                                include=["documents", "metadatas"]
                            )
                            if result["ids"]:
                                dense_chunks[chunk_id] = {
                                    "text": result["documents"][0],
                                    "metadata": result["metadatas"][0],
                                    "dense_score": 0.0,
                                    "bm25_score": bm25_score,
                                    "hybrid_score": 0.0,
                                }
                        except Exception:
                            pass

        for chunk_id, chunk in dense_chunks.items():
            chunk["hybrid_score"] = (
                alpha * chunk["dense_score"] +
                (1 - alpha) * chunk["bm25_score"]
            )

        sorted_chunks = sorted(
            dense_chunks.values(),
            key=lambda x: x["hybrid_score"],
            reverse=True
        )

        return sorted_chunks[:top_k]

    except Exception as e:
        print(f"Search error: {e}")
        return []


async def query_documents(question: str, top_k: int = 4, conversation_history: list = []) -> dict:
    try:
        search_query = await rewrite_query(question, conversation_history)

        chunks = hybrid_search(search_query, top_k=top_k)
        if not chunks:
            return {
                "answer": None,
                "spoken": "I don't have any documents loaded yet. Please upload a document first.",
                "sources": [],
                "chunks_used": 0,
            }

        context = "\n\n---\n\n".join([
            f"[From: {c['metadata'].get('filename', 'unknown')}]\n{c['text']}"
            for c in chunks
        ])

        sources = list({c["metadata"].get("filename", "unknown") for c in chunks})

        return {
            "context": context,
            "sources": sources,
            "chunks": chunks,
            "chunks_used": len(chunks),
            "spoken": None,
            "rewritten_query": search_query,
        }

    except Exception as e:
        return {"error": str(e)}


def list_documents() -> List[Dict]:
    registry = _load_registry()
    return registry.get("documents", [])


def delete_document(doc_id: str) -> dict:
    try:
        registry = _load_registry()
        doc = next((d for d in registry["documents"] if d["doc_id"] == doc_id), None)
        if not doc:
            return {"error": "Document not found"}

        collection = _get_collection()
        results = collection.get(where={"doc_id": doc_id})
        if results["ids"]:
            collection.delete(ids=results["ids"])

        bm25_data = _load_bm25_data()
        if bm25_data.get("chunk_ids"):
            indices_to_keep = [
                i for i, cid in enumerate(bm25_data["chunk_ids"])
                if not cid.startswith(f"doc_{doc_id[4:]}")
            ]
            bm25_data["corpus"] = [bm25_data["corpus"][i] for i in indices_to_keep]
            bm25_data["chunk_ids"] = [bm25_data["chunk_ids"][i] for i in indices_to_keep]
            if bm25_data["corpus"]:
                bm25_data["bm25"] = BM25Okapi(bm25_data["corpus"])
            else:
                bm25_data["bm25"] = None
            _save_bm25_data(bm25_data)

        registry["documents"] = [d for d in registry["documents"] if d["doc_id"] != doc_id]
        _save_registry(registry)

        return {"status": "deleted", "filename": doc["filename"]}

    except Exception as e:
        return {"error": str(e)}
    

async def rewrite_query(query: str, conversation_history: list) -> str:
    if not conversation_history or len(conversation_history) < 2:
        return query

    vague_triggers = [
        "that", "it", "this", "those", "them", "the same",
        "more about", "tell me more", "what about", "and",
        "the first", "the second", "the third", "previous",
        "you mentioned", "earlier", "again", "expand"
    ]

    query_lower = query.lower().strip()
    is_vague = any(t in query_lower for t in vague_triggers) or len(query.split()) < 4

    if not is_vague:
        return query

    recent = conversation_history[-4:]
    context_lines = []
    for msg in recent:
        role = "User" if msg["role"] == "user" else "Assistant"
        content = msg.get("content", "")
        if isinstance(content, str) and len(content) < 200:
            context_lines.append(f"{role}: {content}")

    if not context_lines:
        return query

    context = "\n".join(context_lines)

    try:
        from groq import AsyncGroq
        import os
        client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))
        response = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Rewrite the user's follow-up question into a complete standalone search query "
                        "using the conversation context. Output ONLY the rewritten query — no explanation, "
                        "no quotes, no extra text. Keep it concise and specific."
                    )
                },
                {
                    "role": "user",
                    "content": f"Conversation:\n{context}\n\nFollow-up question: {query}\n\nRewritten query:"
                }
            ],
            temperature=0.1,
            max_tokens=80,
        )
        rewritten = response.choices[0].message.content.strip()
        print(f"Query rewrite: '{query}' → '{rewritten}'")
        return rewritten if rewritten else query
    except Exception as e:
        print(f"Query rewrite failed: {e}")
        return query