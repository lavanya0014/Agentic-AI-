"""Bridge between the LangGraph agents and the local MCP server.

The graph nodes are synchronous, but MCP tools are async. This module hides
that: it exposes two plain sync callables — ``search(query)`` and
``rules(query)`` — that the agents import and use exactly like functions.

Behaviour is controlled by the ``USE_MCP`` env var:
  - USE_MCP=1 : the calls are routed through the MCP server (mcp_server/server.py),
                loaded via langchain-mcp-adapters. This is the "real MCP" path.
  - USE_MCP=0 : the calls go straight to the underlying Python functions.

If MCP loading fails for any reason, we fall back to the direct functions so a
demo never hard-crashes on infrastructure.
"""

from __future__ import annotations

import asyncio
import os
import sys
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from src.rag.retriever import retrieve_rules as _rules_direct
from src.tools.search import web_search as _search_direct

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
SERVER_PATH = ROOT / "mcp_server" / "server.py"
USE_MCP = os.getenv("USE_MCP", "1") == "1"


def _run(coro):
    """Run an async coroutine from sync code, creating a loop if needed."""
    try:
        return asyncio.run(coro)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()


@lru_cache(maxsize=1)
def _load_mcp_tools() -> dict:
    """Launch the MCP server over stdio and return {tool_name: tool}."""
    from langchain_mcp_adapters.client import MultiServerMCPClient

    client = MultiServerMCPClient(
        {
            "warroom": {
                "command": sys.executable,
                "args": [str(SERVER_PATH)],
                "transport": "stdio",
            }
        }
    )
    tools = _run(client.get_tools())
    return {t.name: t for t in tools}


def _mcp_call(tool_name: str, **kwargs) -> str:
    tool = _load_mcp_tools()[tool_name]
    result = _run(tool.ainvoke(kwargs))
    return result if isinstance(result, str) else str(result)


def search(query: str, max_results: int = 5) -> str:
    """Web search — via MCP when enabled, else direct."""
    if USE_MCP:
        try:
            return _mcp_call("web_search", query=query, max_results=max_results)
        except Exception as exc:
            print(f"[mcp] web_search fell back to direct call: {exc}")
    return _search_direct(query, max_results=max_results)


def rules(query: str, k: int = 5) -> str:
    """Compliance-rule retrieval — via MCP when enabled, else direct."""
    if USE_MCP:
        try:
            return _mcp_call("rules_retriever", query=query, k=k)
        except Exception as exc:
            print(f"[mcp] rules_retriever fell back to direct call: {exc}")
    return _rules_direct(query, k=k)


def mcp_status() -> str:
    """Human-readable one-liner for logs/README trace."""
    return f"MCP {'ON' if USE_MCP else 'OFF'} (server: {SERVER_PATH.name})"
