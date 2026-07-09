"""Compliance agent — the gate.

For each copy variant it retrieves the relevant advertising rules from the RAG
store (via the MCP-backed retriever), labels each claim OK / RISKY / PROHIBITED
with a cited rule and a compliant rewrite, and issues a PASS/FAIL verdict.

Verdict is PASS only if there are ZERO PROHIBITED claims. This is the veto that
can send the draft back to the Copywriter — the heart of the orchestration.
"""

from __future__ import annotations

from src.llm import structured
from src.state import ComplianceReport
from src.tools.mcp_client import rules

_PROMPT = """You are the Compliance Officer for beauty advertising in India.
You are strict. Your job is to protect the brand from regulatory action.

Relevant rules retrieved for this copy (cite these by their RULE id and source):
---
{rules_context}
---

Ad copy variants to review (0-indexed):
{variants}

For EACH variant, inspect every claim. For any phrase that is a problem, add an
issue with:
  - span: the exact offending phrase
  - rule_cited: the RULE id + source file it violates (e.g. "RULE C1, cosmetics_rules_2020.md")
  - severity: "PROHIBITED" (disease/therapeutic/structure-function claims, or
    banned absolutes) or "RISKY" (needs evidence, e.g. 'clinically proven',
    'natural', missing #ad disclosure)
  - suggested_fix: a compliant appearance-based rewrite of the span

Guidance:
  - Disease/therapeutic words (cure, treat, heal, acne, antibacterial,
    antiseptic, anti-fungal), and structure/function/cellular claims are
    PROHIBITED for a cosmetic.
  - "clinically proven", "dermatologically tested", "chemical-free",
    "toxin-free", "100% natural", unqualified superlatives are RISKY.

Set verdict to "FAIL" if ANY variant has a PROHIBITED issue; otherwise "PASS".
Give a one-line summary.
"""


def _format_variants(draft) -> str:
    out = []
    for i, v in enumerate(draft.variants):
        out.append(
            f"[{i}] headline: {v.headline}\n"
            f"    primary_text: {v.primary_text}\n"
            f"    cta: {v.cta}"
        )
    return "\n".join(out)


def compliance_node(state: dict) -> dict:
    draft = state["draft"]

    # Build a retrieval query from the actual copy so we pull the most
    # relevant rules (RAG through MCP).
    copy_text = " ".join(
        f"{v.headline} {v.primary_text} {v.cta}" for v in draft.variants
    )
    query = (
        "cosmetic advertising claims compliance: "
        + copy_text[:400]
        + " disease claim clinically proven natural influencer disclosure"
    )
    rules_context = rules(query, k=6)

    report = structured(
        _PROMPT.format(
            rules_context=rules_context,
            variants=_format_variants(draft),
        ),
        ComplianceReport,
        temperature=0.0,
    )

    # Enforce the invariant deterministically, regardless of what the model set:
    has_prohibited = any(
        issue.severity.upper() == "PROHIBITED"
        for vc in report.per_variant
        for issue in vc.issues
    )
    report.verdict = "FAIL" if has_prohibited else "PASS"

    log = state.get("log", [])
    n_issues = sum(len(vc.issues) for vc in report.per_variant)
    log.append(f"[compliance] verdict={report.verdict} ({n_issues} issues)")
    return {"compliance_report": report, "log": log}
