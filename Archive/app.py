"""CLI demo for the Launch War Room.

Usage:
    python app.py                         # runs examples/sample_brief.json
    python app.py path/to/brief.json      # runs your own brief
    python app.py --save out.md           # also write the final brief to a file

The brief JSON keys:
    product, category, audience, channel, market,
    num_variants (int), needs_intel (bool), max_revisions (int)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.graph import build_graph
from src.tools.mcp_client import mcp_status

ROOT = Path(__file__).resolve().parent
DEFAULT_BRIEF = ROOT / "examples" / "sample_brief.json"


def load_brief(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("channel", "Instagram")
    data.setdefault("market", "India")
    data.setdefault("num_variants", 3)
    data.setdefault("needs_intel", True)
    return data


def initial_state(brief: dict) -> dict:
    return {
        "brief": brief,
        "recon_report": None,
        "trend_report": None,
        "draft": None,
        "compliance_report": None,
        "revision_count": 0,
        "max_revisions": int(brief.get("max_revisions", 3)),
        "log": [],
        "next": None,
        "final_brief": None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch War Room — multi-agent demo")
    parser.add_argument(
        "brief", nargs="?", default=str(DEFAULT_BRIEF), help="Path to a brief JSON"
    )
    parser.add_argument("--save", help="Write the final brief to this markdown file")
    args = parser.parse_args()

    brief_path = Path(args.brief)
    if not brief_path.exists():
        sys.exit(f"Brief not found: {brief_path}")

    brief = load_brief(brief_path)
    print("=" * 70)
    print("LAUNCH WAR ROOM")
    print(f"Product : {brief.get('product')}")
    print(f"Channel : {brief.get('channel')}  |  Audience: {brief.get('audience')}")
    print(mcp_status())
    print("=" * 70)

    graph = build_graph()
    # recursion_limit must comfortably exceed max turns (supervisor + workers +
    # revision loops). Each revision adds ~3 super-visits.
    config = {"recursion_limit": 50}
    final_state = graph.invoke(initial_state(brief), config=config)

    print("\n--- ROUTING TRACE ---")
    for line in final_state.get("log", []):
        print(" ", line)

    print("\n--- FINAL CAMPAIGN BRIEF ---\n")
    brief_md = final_state.get("final_brief") or "(no brief produced)"
    print(brief_md)

    if args.save:
        out = Path(args.save)
        out.write_text(brief_md, encoding="utf-8")
        print(f"\nSaved final brief to {out}")


if __name__ == "__main__":
    main()
