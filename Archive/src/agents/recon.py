"""Competitor Recon agent.

Searches the web / ad copy for how rival brands position a similar product,
then returns a structured ReconReport. Consumes the shared search capability
(MCP-backed when USE_MCP=1).
"""

from __future__ import annotations

from src.llm import structured
from src.state import ReconReport
from src.tools.mcp_client import search

_PROMPT = """You are the Competitor Recon agent for a beauty-brand launch war room.

Product brief:
{brief}

Here are raw web search results about competitors and this product category:
---
{evidence}
---

From the evidence, extract how competitors are marketing similar products.
Return AT LEAST 3 distinct, sourced insights. For each: the competitor, their
core angle, a representative hook, any offer, the claims they repeat, and the
source URL (use the URLs present in the evidence).

Then list 2-4 positioning gaps: angles competitors are NOT using that this
brand could own.

Be concrete and grounded in the evidence. Do not invent source URLs.
"""


def recon_node(state: dict) -> dict:
    brief = state["brief"]
    product = brief.get("product", "")
    category = brief.get("category", "")
    market = brief.get("market", "India")

    queries = [
        f"{product} {category} advertising claims {market}",
        f"best {category} brands marketing angles {market}",
        f"{category} Instagram ad copy examples",
    ]
    evidence = "\n\n".join(search(q, max_results=4) for q in queries)

    report = structured(
        _PROMPT.format(brief=brief, evidence=evidence),
        ReconReport,
    )

    log = state.get("log", [])
    log.append(
        f"[recon] {len(report.insights)} insights, "
        f"{len(report.positioning_gaps)} gaps"
    )
    return {"recon_report": report, "log": log}
