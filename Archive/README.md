# 💄 Launch War Room

**A Supervisor-orchestrated multi-agent system that turns a beauty-product brief into launch-ready, regulation-compliant ad campaigns — with a compliance gate that can veto copy and send it back for revision.**

Built with **LangGraph + LangChain + MCP + RAG**. Chat/reasoning runs on **Groq** (fast hosted inference); RAG **embeddings run locally** on your Mac (Groq has no embeddings endpoint), so the only key you need is a free Groq API key.

> Agentic AI — Learners' Space 2026, Week 4 Capstone.

---

## 1. Problem & motivation

Beauty brands ship marketing fast, but a launch pulls in three competencies that actively fight each other:

- **Market intelligence** — what are competitors advertising, and what's trending now?
- **Creative** — persuasive copy for the channel.
- **Regulatory compliance** — cosmetic advertising is legally constrained. Under India's **Cosmetics Rules 2020** (Drugs & Cosmetics Act, 1940), a cosmetic *cannot* claim to treat, cure, prevent, or mitigate a disease, or modify a physiological process — words like *treat, acne, antiseptic, antibacterial, cellular renewal* can reclassify the product as a **drug**. The **ASCI code** additionally requires that claims like *natural, chemical-free, clinically proven* be backed by evidence, and that paid influencer partnerships be disclosed.

This is a live, expensive problem: ASCI flagged **500+ beauty and personal-care brands** for ad-norm breaches in 2025–26, and **~98% of the influencer ads it reviewed required modification.**

**What the system does:** a marketer submits a brief (*"launching a niacinamide serum for oily skin, Instagram, Gen-Z"*). The War Room gathers competitive + trend intel, drafts copy, runs it through a **compliance gate that can reject it and send it back**, and returns a signed-off campaign brief with citations.

---

## 2. Why this genuinely needs multiple agents

Not "a single agent with extra steps." Four structural reasons:

1. **Opposing objectives.** The Copywriter maximises persuasion; Compliance minimises legal risk. Fuse them and you get either self-censored mush or confident non-compliant copy. Separating them, with a **gate** between draft and output, *is* the design.
2. **Different tools & knowledge.** Recon needs web search; Compliance needs a regulations retriever (RAG); Copywriter needs brand-voice context. Distinct toolsets and prompts.
3. **Dynamic routing.** Not every brief needs fresh recon — a "just make this compliant" brief (`needs_intel: false`) skips straight to the gate. The Supervisor makes a real decision each turn.
4. **A critic/gate loop.** Compliance can *reject* a draft and force a revision — control flow you cannot express as one linear agent.

---

## 3. Architecture — Supervisor pattern

A central **Supervisor** owns the shared state and, each turn, picks the next agent (or finishes). Every specialist returns to the Supervisor. The signature feature is the **compliance revision loop**.

```mermaid
flowchart TD
    START([brief]) --> SUP{{Supervisor<br/>router}}
    SUP -->|needs intel| REC[Competitor Recon]
    SUP -->|needs intel| TRD[Trend Scout]
    SUP -->|have intel| CPY[Copywriter]
    SUP -->|draft ready| CMP[Compliance Gate]
    SUP -->|approved| PKG[Packager]
    REC --> SUP
    TRD --> SUP
    CPY --> SUP
    CMP --> SUP
    PKG --> END([campaign brief])

    CMP -. FAIL: cite rules, send back .-> SUP
    SUP -. revise .-> CPY
```

**Control logic inside the Supervisor** (`src/supervisor.py`):

- No draft yet & intel needed → route to **Recon**, then **Trend**.
- Intel present (or skipped), no draft → **Copywriter**.
- Fresh draft present → **always** route to **Compliance**.
- Compliance **FAIL** and `revision_count < max` → back to **Copywriter** (with issues attached), `revision_count += 1`.
- Compliance **PASS** → **Packager** → **FINISH**.
- Revisions exhausted → **Packager** ships with a visible warning.

---

## 4. The agents

| Agent | Role | Tools | Structured output |
|---|---|---|---|
| **Supervisor** | Route to the next agent or finish | none (rule-based reasoning) | `RouteDecision` (`next` + rationale) |
| **Competitor Recon** | Find rival ad angles / offers / claims | web search (MCP) | `ReconReport` |
| **Trend Scout** | Surface current trends, formats, hashtags | web search (MCP) | `TrendReport` |
| **Copywriter** | Draft *K* on-brand variants; revise vs. feedback | brand-voice retriever (RAG) | `CopyDraft` |
| **Compliance (gate)** | Verify claims vs. regulations; verdict + fixes | **rules retriever (RAG via MCP)** | `ComplianceReport` (PASS/FAIL) |
| **Packager** | Assemble the final signed-off brief | none | markdown `CampaignBrief` |

All I/O is typed with Pydantic and produced via `with_structured_output(...)` (with a JSON-repair fallback for robustness). See `src/state.py`.

---

## 5. Tech stack — where each required technology lands

- **LangGraph** — the whole system is one `StateGraph`: a `supervisor` node + specialist nodes + conditional edges. The compliance loop is a conditional edge back to `copywriter`. *(`src/graph.py`)*
- **LangChain** — LLM wrappers, prompt templates, `with_structured_output` for typed returns, and the FAISS retriever. *(`src/llm.py`, `src/rag/`)*
- **MCP** — external capabilities are exposed as real MCP tools by a local server (`mcp_server/server.py`: `web_search`, `rules_retriever`) and loaded via **`langchain-mcp-adapters`** (`src/tools/mcp_client.py`). Toggle with `USE_MCP`. **The RAG retriever is served *through* MCP**, so MCP + RAG appear together.
- **RAG (Week 2 tie-in)** — a FAISS index over the compliance corpus (Cosmetics Rules 2020 + ASCI + CCPA) and brand voice. The Compliance agent is the primary consumer. *(`src/rag/build_index.py`, `data/`)*
- **LLM** — **Groq** hosted inference via `langchain-groq` (default model `llama-3.3-70b-versatile`). Embeddings run **locally** with HuggingFace `all-MiniLM-L6-v2` because Groq has no embeddings endpoint. The `get_llm()` factory also supports OpenAI / Anthropic / Ollama.

---

## 6. Setup & run (quick)

Full, beginner-friendly walkthrough for macOS (Apple Silicon) is in **[SETUP_MAC_M3.md](SETUP_MAC_M3.md)**. Short version:

```bash
# 1. Python env + deps
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Config — add your free Groq key (https://console.groq.com/keys)
cp .env.example .env
#   then edit .env and set GROQ_API_KEY=gsk_...

# 3. Build the RAG index (embeddings run locally; first run downloads ~90MB)
python -m src.rag.build_index

# 4. Prove the gate works in isolation
python -m scripts.check_gate

# 5. Run the whole war room
python app.py                       # uses examples/sample_brief.json
python app.py --save examples/sample_output.md

# 6. (optional) Streamlit UI
streamlit run streamlit_app.py
```

---

## 7. Example — the caught violation (money shot)

See **[examples/sample_output.md](examples/sample_output.md)** for a full traced run where the Copywriter writes *"clinically proven to cure acne"*, the Compliance agent flags it (citing the Cosmetics Rules 2020 disease-claim prohibition + ASCI evidence rule), sends it back, and the **revised compliant version passes**. Abridged trace:

```
[supervisor] -> recon ... -> trend ... -> copywriter
[copywriter:draft] 3 variants
[supervisor] -> compliance
[compliance] verdict=FAIL (2 issues)          # "cure acne", "antibacterial"
[supervisor] -> copywriter: revise (1/3)
[copywriter:revise] 3 variants
[supervisor] -> compliance
[compliance] verdict=PASS (0 issues)
[supervisor] -> packager -> FINISH
```

---

## 8. Repo structure

```
launch-war-room/
├── README.md              SETUP_MAC_M3.md      requirements.txt   .env.example
├── app.py                 # CLI demo
├── streamlit_app.py       # optional UI
├── src/
│   ├── state.py           # WarRoomState + Pydantic report models
│   ├── llm.py             # get_llm() (Groq) / get_embeddings() (local) + structured()
│   ├── graph.py           # build_graph() — the StateGraph wiring
│   ├── supervisor.py      # the router node + revision loop
│   ├── agents/            # recon, trend, copywriter, compliance, packager
│   ├── tools/             # search.py, mcp_client.py (MCP bridge)
│   └── rag/               # build_index.py, retriever.py
├── data/
│   ├── compliance/        # Cosmetics Rules 2020, ASCI, CCPA rule snippets
│   └── brand/             # brand voice / dos & don'ts
├── mcp_server/server.py   # local MCP server: web_search, rules_retriever
├── scripts/check_gate.py  # isolated compliance-gate smoke test
└── examples/              # sample_brief.json, sample_output.md
```

---

## 9. Design decisions & tradeoffs

- **Groq for chat, local for embeddings.** Groq gives fast, cheap hosted inference and is a clean single-key setup, but it has no embeddings API — so RAG embeddings run locally with a small sentence-transformers model. Best of both: fast reasoning, free/offline retrieval.
- **Rule-based Supervisor, not an LLM router.** The gate loop must behave predictably and be easy to trace; routing is deterministic while the *specialists* do the LLM heavy lifting. An LLM-router variant is a drop-in (`RouteDecision` schema already exists).
- **Deterministic verdict enforcement.** The Compliance node overrides the model's verdict to `FAIL` whenever any issue is `PROHIBITED`, so a mis-labelled verdict can't leak a bad claim through.
- **MCP wraps the *same* capabilities the agents use.** The MCP server imports the very functions the direct path calls, so `USE_MCP=0/1` are behaviourally identical — MCP is a real transport, not a demo stub, and it degrades gracefully to direct calls if the subprocess fails.
- **Structured-output fallback.** `structured()` retries with a schema-guided JSON-repair pass if a response can't be parsed.

## 10. Limitations & future work

- The rules corpus is **illustrative** (10–20 snippets), not the full legal text.
- Recon/Trend quality depends on free DuckDuckGo results; swap in a real ads MCP server for production.
- **Stretch ideas:** parallel Recon+Trend fan-out (Parallel+Aggregator nested in the loop); an Analyst agent that predicts the winning variant; push approved copy to a real ad platform via MCP.

> ⚠️ **Disclaimer:** the compliance corpus is illustrative for a student project and is **not legal advice**. Verify against primary sources before any real-world use.

---

## Sources for the compliance grounding

- ASCI Code — https://www.ascionline.in/the-asci-code/
- ASCI flags 500+ beauty/personal-care brands (2025–26) — https://www.storyboard18.com/brand-marketing/india-cracks-down-on-beauty-brands-for-misleading-influencer-ads-ws-l-93976.htm
- Cosmetics Rules 2020 (CDSCO) — https://cdsco.gov.in/opencms/opencms/en/Acts-and-rules/Cosmetics-Rules/
- Claims you cannot make in cosmetic advertising in India — https://blog.ebcwebstore.com/claims-you-cannot-make-in-cosmetic-advertising-india/
- Groq models & pricing — https://console.groq.com/docs/models
```
