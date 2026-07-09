"""Build the FAISS vector index over the compliance + brand corpus.

Run once (or whenever ``data/`` changes):

    python -m src.rag.build_index

Embeddings run LOCALLY (HuggingFace sentence-transformers by default, since Groq
has no embeddings endpoint). The first run downloads the small model (~90MB) and
caches it. The index is written to ``RAG_INDEX_DIR`` (default: ``rag_index/``).
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter

from src.llm import get_embeddings

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
INDEX_DIR = ROOT / os.getenv("RAG_INDEX_DIR", "rag_index")


def _load_documents() -> list[Document]:
    """Read every markdown file under data/ and split on headers.

    Splitting on ## headers keeps each rule (RULE C1, A2, ...) as its own
    chunk, so retrieval returns tightly-scoped, citable rule text.
    """
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "h1"), ("##", "h2")]
    )
    docs: list[Document] = []
    for md_path in sorted(DATA_DIR.rglob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        source = str(md_path.relative_to(ROOT))
        corpus = "compliance" if "compliance" in md_path.parts else "brand"
        for chunk in splitter.split_text(text):
            chunk.metadata["source"] = source
            chunk.metadata["corpus"] = corpus
            docs.append(chunk)
    return docs


def build() -> None:
    docs = _load_documents()
    if not docs:
        raise SystemExit(f"No markdown found under {DATA_DIR}")
    print(f"Loaded {len(docs)} chunks from {DATA_DIR}")

    embeddings = get_embeddings()
    print("Embedding chunks locally (first run downloads the model)...")
    store = FAISS.from_documents(docs, embeddings)

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    store.save_local(str(INDEX_DIR))
    print(f"Saved FAISS index to {INDEX_DIR}")


if __name__ == "__main__":
    build()
