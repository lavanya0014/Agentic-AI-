"""Load the FAISS index and expose simple retrieval helpers.

The Compliance agent is the main consumer (it retrieves the rules relevant to a
piece of copy). The Copywriter optionally retrieves brand-voice guidance.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS

from src.llm import get_embeddings

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
INDEX_DIR = ROOT / os.getenv("RAG_INDEX_DIR", "rag_index")


@lru_cache(maxsize=1)
def _load_store() -> FAISS:
    if not INDEX_DIR.exists():
        raise FileNotFoundError(
            f"RAG index not found at {INDEX_DIR}. "
            "Build it first:  python -m src.rag.build_index"
        )
    return FAISS.load_local(
        str(INDEX_DIR),
        get_embeddings(),
        allow_dangerous_deserialization=True,  # our own local index
    )


def retrieve(query: str, k: int = 5, corpus: str | None = None) -> list[dict]:
    """Return the top-k chunks for a query.

    Each result: {"text", "source", "corpus"}. Optionally filter by corpus
    ("compliance" or "brand").
    """
    store = _load_store()
    fetch_k = k * 4 if corpus else k
    hits = store.similarity_search(query, k=fetch_k)
    results = []
    for doc in hits:
        if corpus and doc.metadata.get("corpus") != corpus:
            continue
        results.append(
            {
                "text": doc.page_content,
                "source": doc.metadata.get("source", "unknown"),
                "corpus": doc.metadata.get("corpus", "unknown"),
            }
        )
        if len(results) >= k:
            break
    return results


def retrieve_rules(query: str, k: int = 5) -> str:
    """Retrieve compliance rules and format them as a citable block."""
    hits = retrieve(query, k=k, corpus="compliance")
    if not hits:
        return "No matching rules found."
    blocks = []
    for h in hits:
        blocks.append(f"[source: {h['source']}]\n{h['text']}")
    return "\n\n---\n\n".join(blocks)


def retrieve_brand_voice(query: str = "brand voice tone dos donts", k: int = 3) -> str:
    hits = retrieve(query, k=k, corpus="brand")
    return "\n\n".join(h["text"] for h in hits) if hits else ""
