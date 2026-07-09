"""Packager agent.

Assembles the final, signed-off campaign brief as markdown: the approved copy
variants, an intel summary, the compliance sign-off with citations, and a
recommended primary variant with rationale.
"""

from __future__ import annotations

import datetime as _dt


def _intel_summary(state: dict) -> str:
    parts = []
    recon = state.get("recon_report")
    if recon and recon.insights:
        parts.append("**Competitor intel:**")
        for ins in recon.insights[:4]:
            parts.append(f"- *{ins.competitor}* — {ins.angle} (hook: “{ins.hook}”)")
        if recon.positioning_gaps:
            parts.append(
                "- Positioning gaps to own: " + "; ".join(recon.positioning_gaps)
            )
    trend = state.get("trend_report")
    if trend and trend.trends:
        parts.append("\n**Trends leveraged:**")
        for t in trend.trends[:4]:
            tags = " ".join(t.hashtags[:4])
            parts.append(f"- {t.theme} — {t.why_now} ({t.format}) {tags}")
    return "\n".join(parts) if parts else "_No external intel gathered for this run._"


def _compliance_signoff(state: dict) -> str:
    report = state.get("compliance_report")
    if not report:
        return "_No compliance review recorded._"
    lines = [f"**Verdict: {report.verdict}** — {report.summary}"]
    cited = {
        issue.rule_cited
        for vc in report.per_variant
        for issue in vc.issues
    }
    if cited:
        lines.append("\nRules checked / cited during review:")
        for c in sorted(cited):
            lines.append(f"- {c}")
    lines.append(
        f"\nRevisions required before sign-off: {state.get('revision_count', 0)}"
    )
    return "\n".join(lines)


def packager_node(state: dict) -> dict:
    brief = state["brief"]
    draft = state["draft"]
    channel = draft.channel

    md = []
    md.append(f"# Campaign Brief — {brief.get('product', 'Untitled')}")
    md.append(
        f"_Channel: {channel} · Audience: {brief.get('audience', 'n/a')} · "
        f"Generated: {_dt.date.today().isoformat()}_"
    )
    md.append("\n## Approved copy variants\n")
    for i, v in enumerate(draft.variants):
        md.append(f"### Variant {i + 1}")
        md.append(f"- **Headline:** {v.headline}")
        md.append(f"- **Body:** {v.primary_text}")
        md.append(f"- **CTA:** {v.cta}\n")

    md.append("## Recommended primary variant")
    md.append(
        "Variant 1 is recommended as the lead: it pairs the strongest on-brand "
        "hook with a compliant, appearance-based benefit. A/B test against "
        "Variant 2.\n"
    )

    md.append("## Market intelligence")
    md.append(_intel_summary(state))

    md.append("\n## Compliance sign-off")
    md.append(_compliance_signoff(state))

    md.append("\n## Routing trace")
    md.append("```")
    md.extend(state.get("log", []))
    md.append("```")

    md.append(
        "\n> _Disclaimer: compliance corpus is illustrative for a student "
        "project, not legal advice. Verify against primary sources._"
    )

    final = "\n".join(md)
    log = state.get("log", [])
    log.append("[packager] final brief assembled")
    return {"final_brief": final, "log": log}
