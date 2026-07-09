"""Copywriter agent.

Drafts K on-brand ad copy variants from the brief + intel, and — crucially —
REVISES them when the Compliance gate sends feedback back through the
Supervisor. Pulls brand-voice guidance from the RAG store.
"""

from __future__ import annotations

from src.llm import structured
from src.rag.retriever import retrieve_brand_voice
from src.state import CopyDraft

_DRAFT_PROMPT = """You are the Copywriter for a beauty brand launch.

Brief:
{brief}

Competitor intel:
{recon}

Current trends:
{trends}

Brand voice guidance (follow this closely):
{brand_voice}

Write {k} distinct ad copy variants for {channel}. Each variant needs a
headline, primary_text (2-4 punchy sentences), and a CTA.

Make them persuasive and on-brand. IMPORTANT: stay within cosmetic advertising
norms — describe appearance-based benefits, do NOT claim to treat/cure/prevent
any condition, and avoid unsubstantiated absolutes ("chemical-free", "clinically
proven") unless the brief provides evidence.
"""

_REVISE_PROMPT = """You are the Copywriter revising ad copy that FAILED a
compliance review. You MUST fix every issue while keeping the copy persuasive
and on-brand.

Brief:
{brief}

Brand voice guidance:
{brand_voice}

Your previous variants:
{previous}

Compliance issues to fix (each has the offending span, the rule, and a
suggested compliant fix):
{feedback}

Rewrite all {k} variants for {channel} so that every PROHIBITED and RISKY issue
is resolved. Prefer appearance-based, cosmetic-safe phrasing. Do not reintroduce
any flagged claim.
"""


def _format_feedback(state: dict) -> str:
    report = state.get("compliance_report")
    if not report:
        return ""
    lines = []
    for vc in report.per_variant:
        for issue in vc.issues:
            lines.append(
                f"- variant {vc.variant_index}: \"{issue.span}\" "
                f"[{issue.severity}] violates {issue.rule_cited}. "
                f"Fix: {issue.suggested_fix}"
            )
    return "\n".join(lines) if lines else report.summary


def copywriter_node(state: dict) -> dict:
    brief = state["brief"]
    channel = brief.get("channel", "Instagram")
    k = int(brief.get("num_variants", 3))
    brand_voice = retrieve_brand_voice()

    is_revision = state.get("draft") is not None and state.get("compliance_report")

    if is_revision:
        previous = "\n\n".join(
            f"Variant {i}:\n  Headline: {v.headline}\n  Body: {v.primary_text}\n  CTA: {v.cta}"
            for i, v in enumerate(state["draft"].variants)
        )
        prompt = _REVISE_PROMPT.format(
            brief=brief,
            brand_voice=brand_voice,
            previous=previous,
            feedback=_format_feedback(state),
            k=k,
            channel=channel,
        )
    else:
        recon = state.get("recon_report")
        trends = state.get("trend_report")
        prompt = _DRAFT_PROMPT.format(
            brief=brief,
            recon=recon.model_dump() if recon else "None gathered.",
            trends=trends.model_dump() if trends else "None gathered.",
            brand_voice=brand_voice,
            k=k,
            channel=channel,
        )

    draft = structured(prompt, CopyDraft, temperature=0.6)
    draft.channel = channel

    log = state.get("log", [])
    tag = "revise" if is_revision else "draft"
    log.append(f"[copywriter:{tag}] {len(draft.variants)} variants")
    # Clear the stale review so the Supervisor re-routes the new draft through
    # the compliance gate.
    return {"draft": draft, "compliance_report": None, "log": log}
