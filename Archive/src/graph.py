"""Assemble the Launch War Room as a single LangGraph StateGraph.

Topology (Supervisor pattern):

    START -> supervisor -> {recon, trend, copywriter, compliance, packager, FINISH}
    every specialist -> back to supervisor
    packager -> END

The compliance -> supervisor -> copywriter edge is the revision loop.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from src.agents.compliance import compliance_node
from src.agents.copywriter import copywriter_node
from src.agents.packager import packager_node
from src.agents.recon import recon_node
from src.agents.trend import trend_node
from src.state import WarRoomState
from src.supervisor import route, supervisor_node


def build_graph():
    g = StateGraph(WarRoomState)

    g.add_node("supervisor", supervisor_node)
    g.add_node("recon", recon_node)
    g.add_node("trend", trend_node)
    g.add_node("copywriter", copywriter_node)
    g.add_node("compliance", compliance_node)
    g.add_node("packager", packager_node)

    g.add_edge(START, "supervisor")
    g.add_conditional_edges(
        "supervisor",
        route,
        {
            "recon": "recon",
            "trend": "trend",
            "copywriter": "copywriter",
            "compliance": "compliance",
            "packager": "packager",
            "FINISH": END,
        },
    )

    # Every specialist reports back to the Supervisor...
    for worker in ["recon", "trend", "copywriter", "compliance"]:
        g.add_edge(worker, "supervisor")
    # ...except the Packager, which ends the run.
    g.add_edge("packager", END)

    return g.compile()
