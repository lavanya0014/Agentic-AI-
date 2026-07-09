"""LLM + embeddings factory.

Chat/reasoning runs on **Groq** (fast, hosted) via ``langchain-groq``. Groq does
NOT offer an embeddings endpoint, so RAG embeddings run **locally** with a small
HuggingFace sentence-transformers model — free, no key, and quick on Apple
Silicon. Switch the chat provider with ``LLM_PROVIDER`` (groq | openai |
anthropic | ollama).

Also exposes ``structured``: a wrapper around ``with_structured_output`` with a
JSON-repair fallback, so an occasional malformed response never crashes the graph.
"""

from __future__ import annotations

import json
import os
import re
from typing import Type, TypeVar

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

T = TypeVar("T", bound=BaseModel)

_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))


def get_llm(temperature: float | None = None):
    """Return a chat model for the configured provider."""
    temp = _TEMPERATURE if temperature is None else temperature

    if _PROVIDER == "groq":
        from langchain_groq import ChatGroq

        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your .env "
                "(get a free key at https://console.groq.com/keys)."
            )
        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=temp,
            api_key=api_key,
        )

    if _PROVIDER == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), temperature=temp
        )

    if _PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
            temperature=temp,
        )

    if _PROVIDER == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "llama3.1"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            temperature=temp,
        )

    raise ValueError(f"Unknown LLM_PROVIDER: {_PROVIDER!r}")


def get_embeddings():
    """Return an embeddings model.

    Defaults to a LOCAL HuggingFace sentence-transformers model because Groq has
    no embeddings API. This keeps RAG fully local and free regardless of which
    chat provider you use. Set EMBED_PROVIDER=openai to use OpenAI embeddings.
    """
    provider = os.getenv("EMBED_PROVIDER", "huggingface").lower()

    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(model="text-embedding-3-small")

    if provider == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(
            model=os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        )

    # Default: local HuggingFace embeddings (downloads once, then cached).
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name=os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    )


def _extract_json(text: str) -> dict:
    """Best-effort pull of a JSON object out of a messy model response."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else text
    start, end = candidate.find("{"), candidate.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = candidate[start : end + 1]
    return json.loads(candidate)


def structured(prompt: str, schema: Type[T], temperature: float | None = None) -> T:
    """Invoke the LLM and coerce the response into ``schema``.

    Tries native structured output first; if parsing fails, falls back to
    prompting for raw JSON and repairing it.
    """
    llm = get_llm(temperature=temperature)

    try:
        return llm.with_structured_output(schema).invoke(prompt)
    except Exception:
        pass  # fall through to the manual JSON path

    schema_json = json.dumps(schema.model_json_schema(), indent=2)
    repair_prompt = (
        f"{prompt}\n\n"
        "Respond with ONLY a single JSON object, no prose, no code fences, "
        "matching this JSON schema:\n"
        f"{schema_json}"
    )
    raw = llm.invoke(repair_prompt)
    content = raw.content if hasattr(raw, "content") else str(raw)
    data = _extract_json(content)
    return schema.model_validate(data)
