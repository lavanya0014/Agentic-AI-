"""Local MCP server exposing the War Room's external capabilities.

Two tools:
  - web_search(query, max_results): free DuckDuckGo search.
  - rules_retriever(query, k): RAG retrieval over the compliance corpus.

Run standalone for a quick check:

    python mcp_server/server.py           # starts on stdio

Normally you don't run it by hand — `src/tools/mcp_client.py` launches it as a
stdio subprocess via langchain-mcp-adapters. This is where the project's "use
MCP" requirement is satisfied: the same capabilities the agents use are exposed
as real MCP tools, and RAG is served *through* MCP (MCP + RAG together).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make the project importable when launched as a subprocess.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mcp.server.fastmcp import FastMCP  # noqa: E402

from src.rag.retriever import retrieve_rules  # noqa: E402
from src.tools.search import web_search as _web_search  # noqa: E402

mcp = FastMCP("launch-war-room-tools")


@mcp.tool()
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web (DuckDuckGo) and return formatted results."""
    return _web_search(query, max_results=max_results)


@mcp.tool()
def rules_retriever(query: str, k: int = 5) -> str:
    """Retrieve the most relevant advertising-compliance rules for a query.

    Returns citable rule text drawn from the Cosmetics Rules 2020, the ASCI
    Code, and the Consumer Protection Act / CCPA corpus.
    """
    return retrieve_rules(query, k=k)


if __name__ == "__main__":
    mcp.run(transport="stdio")
