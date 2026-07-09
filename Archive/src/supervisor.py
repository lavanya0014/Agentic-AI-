"""Supervisor node — the router that owns the orchestration.

Each turn it inspects the shared state and decides which specialist runs next
(or finishes). The routing is deterministic (rule-based) so the gate/revision
loop behaves predictably — but it makes a genuine decision every turn,
including the compliance veto that sends copy back for revision.

Routing rules:
  1. final_brief present                      -> FINISH
  2. no draft yet:
        needs_intel & no recon_report         -> recon
        needs_intel & no trend_report         -> trend
        else                                  -> copywriter
  3. draft present:
        no compliance_report (fresh draft)    -> compliance
        verdict PASS                          -> packager
        verdict FAIL & revisions < max        -> copywriter (revise) [+1 revision]
        verdict FAIL & revisions exhausted    -> packager (ship with warning)

A "just make this compliant" brief can set needs_intel=false to skip recon/trend
and go straight to the gate — a real dynamic routing decision, not a fixed line.
"""

from __future__ import annotations

from src.state import WarRoomState


def supervisor_node(state: WarRoomState) -> dict:
    brief = state.get("brief", {})
    needs_intel = brief.get("needs_intel", True)
    draft = state.get("draft")
    report = state.get("compliance_report")
    rc = state.get("revision_count", 0)
    max_r = state.get("max_revisions", 3)
    log = state.get("log", [])

    update: dict = {}

    if state.get("final_brief"):
        nxt, why = "FINISH", "final brief assembled; done."
    elif draft is None:
        if needs_intel and state.get("recon_report") is None:
            nxt, why = "recon", "no draft and competitor intel missing."
        elif needs_intel and state.get("trend_report") is None:
            nxt, why = "trend", "have recon; still need trend intel."
        else:
            nxt, why = "copywriter", "intel ready (or skipped); need a draft."
    else:
        if report is None:
            nxt, why = "compliance", "fresh draft present; must pass the gate."
        elif report.verdict == "PASS":
            nxt, why = "packager", "compliance PASSED; package the brief."
        elif rc < max_r:
            nxt = "copywriter"
            why = f"compliance FAILED; revise (revision {rc + 1}/{max_r})."
            update["revision_count"] = rc + 1
        else:
            nxt = "packager"
            why = f"compliance still FAILING after {max_r} revisions; ship with warning."

    log = log + [f"[supervisor] -> {nxt}: {why}"]
    update["next"] = nxt
    update["log"] = log
    return update


def route(state: WarRoomState) -> str:
    """Conditional-edge function: read the Supervisor's decision."""
    return state["next"]
