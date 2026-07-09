"""Optional Streamlit UI for the Launch War Room.

    streamlit run streamlit_app.py
"""

from __future__ import annotations

import streamlit as st

from app import initial_state
from src.graph import build_graph
from src.tools.mcp_client import mcp_status

st.set_page_config(page_title="Launch War Room", page_icon="💄", layout="wide")
st.title("💄 Launch War Room")
st.caption(
    "Supervisor-orchestrated multi-agent system: intel → copy → compliance gate → brief. "
    "Powered by Groq. " + mcp_status()
)

with st.sidebar:
    st.header("Brief")
    product = st.text_input("Product", "Niacinamide 10% face serum")
    category = st.text_input("Category", "niacinamide serum")
    audience = st.text_input("Audience", "Gen-Z, oily/acne-prone skin")
    channel = st.selectbox("Channel", ["Instagram", "Facebook", "YouTube Shorts"])
    num_variants = st.slider("Copy variants", 1, 5, 3)
    needs_intel = st.checkbox("Gather competitor + trend intel", value=True)
    max_revisions = st.slider("Max compliance revisions", 1, 5, 3)
    run = st.button("Run war room", type="primary")

if run:
    brief = {
        "product": product,
        "category": category,
        "audience": audience,
        "channel": channel,
        "market": "India",
        "num_variants": num_variants,
        "needs_intel": needs_intel,
        "max_revisions": max_revisions,
    }
    with st.spinner("Agents coordinating via Groq..."):
        graph = build_graph()
        final_state = graph.invoke(
            initial_state(brief), config={"recursion_limit": 50}
        )

    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("Final campaign brief")
        st.markdown(final_state.get("final_brief") or "_No brief produced._")
    with col2:
        st.subheader("Routing trace")
        st.code("\n".join(final_state.get("log", [])), language="text")
        report = final_state.get("compliance_report")
        if report:
            color = "🟢" if report.verdict == "PASS" else "🔴"
            st.metric("Compliance verdict", f"{color} {report.verdict}")
            st.metric("Revisions needed", final_state.get("revision_count", 0))
