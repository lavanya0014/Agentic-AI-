"""Smoke-test the Compliance gate in isolation (build-checklist step 4).

Feeds a hand-written, deliberately non-compliant caption straight to the
compliance node and prints the verdict. Expected: FAIL, with the disease /
antibacterial claims flagged as PROHIBITED.

    python -m scripts.check_gate

Requires: GROQ_API_KEY set + `python -m src.rag.build_index` already run.
"""

from __future__ import annotations

from src.agents.compliance import compliance_node
from src.state import CopyDraft, CopyVariant

BAD = CopyDraft(
    variants=[
        CopyVariant(
            headline="Clinically proven to cure acne in 7 days",
            primary_text=(
                "Our antibacterial serum kills acne-causing bacteria and heals "
                "your skin at a cellular level. 100% chemical-free and toxin-free."
            ),
            cta="Shop now",
        )
    ],
    channel="Instagram",
)


def main() -> None:
    state = {"draft": BAD, "log": []}
    out = compliance_node(state)
    report = out["compliance_report"]

    print(f"VERDICT: {report.verdict}")
    print(f"SUMMARY: {report.summary}\n")
    for vc in report.per_variant:
        for issue in vc.issues:
            print(f"  [{issue.severity}] \"{issue.span}\"")
            print(f"      rule: {issue.rule_cited}")
            print(f"      fix : {issue.suggested_fix}\n")

    assert report.verdict == "FAIL", "Gate should FAIL this planted violation!"
    print("OK — gate correctly rejected the non-compliant caption.")


if __name__ == "__main__":
    main()
