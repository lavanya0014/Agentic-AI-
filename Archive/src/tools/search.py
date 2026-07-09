"""Free web search (DuckDuckGo, no API key).

Degrades gracefully: if the network is unavailable, returns an empty-but-valid
result string so the graph keeps running (agents will just have less intel).
"""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

MAX_RESULTS = int(os.getenv("SEARCH_MAX_RESULTS", "5"))


def web_search(query: str, max_results: int | None = None) -> str:
    """Return formatted search results for ``query`` as a single string."""
    n = max_results or MAX_RESULTS
    try:
        # Package renamed duckduckgo_search -> ddgs; support both.
        try:
            from ddgs import DDGS
        except ImportError:  # older installs
            from duckduckgo_search import DDGS  # type: ignore

        rows = []
        with DDGS() as ddgs:
            for i, r in enumerate(ddgs.text(query, max_results=n), start=1):
                title = r.get("title", "")
                body = r.get("body", "")
                href = r.get("href", "")
                rows.append(f"{i}. {title}\n   {body}\n   URL: {href}")
        if not rows:
            return f"No results for: {query}"
        return f"Search results for '{query}':\n\n" + "\n\n".join(rows)
    except Exception as exc:  # network down, rate limited, etc.
        return (
            f"[search unavailable for '{query}': {exc}] "
            "Proceed using general knowledge and clearly mark assumptions."
        )
