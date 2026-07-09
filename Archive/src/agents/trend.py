"""Trend Scout agent.

Surfaces current, category-relevant trends (themes, ingredients, formats,
hashtags) for the launch, returning a structured TrendReport.
"""

from __future__ import annotations

import datetime as _dt

from src.llm import structured
from src.state import TrendReport
from src.tools.mcp_client import search

_PROMPT = """You are the Trend Scout for a beauty-brand launch war room.

Today's date: {today}
Product brief:
{brief}

Raw web search results about current trends in this category:
---
{evidence}
---

Identify 3-5 CURRENT trends relevant to this product and audience. For each:
theme, why it matters now, the best content format (e.g. Reel, carousel,
UGC/GRWM), and 3-6 relevant hashtags.

Prefer trends that are clearly current given today's date. Set "dated" true
if your trends reflect recent/seasonal relevance.
"""


def trend_node(state: dict) -> dict:
    brief = state["brief"]
    category = brief.get("category", "")
    audience = brief.get("audience", "")
    today = _dt.date.today().isoformat()

    queries = [
        f"{category} skincare trends {today[:4]} India Instagram",
        f"trending {category} ingredients hashtags {audience}",
        f"Instagram beauty content formats trending now",
    ]
    evidence = "\n\n".join(search(q, max_results=4) for q in queries)

    report = structured(
        _PROMPT.format(today=today, brief=brief, evidence=evidence),
        TrendReport,
    )

    log = state.get("log", [])
    log.append(f"[trend] {len(report.trends)} trends surfaced")
    return {"trend_report": report, "log": log}
