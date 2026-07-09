# Build & run on a Mac (M3 / Apple Silicon) — step by step

This guide takes you from a clean Mac to a working multi-agent system. The
chat/reasoning runs on **Groq's hosted API** (very fast, generous free tier),
and the RAG **embeddings run locally** on your M3 (Groq has no embeddings
endpoint) using a small HuggingFace model — no embedding key needed.

You'll need: a Groq API key (free) and an internet connection.

Estimated time: ~10–15 min.

---

## Step 0 — Open Terminal & know where you are

Open **Terminal** (Cmd-Space → "Terminal"). Put the project somewhere easy:

```bash
cd ~/Documents
# copy/unzip the launch-war-room folder here, then:
cd launch-war-room
pwd     # should print .../Documents/launch-war-room
```

Confirm you're on Apple Silicon (should say `arm64`):

```bash
uname -m        # -> arm64
```

---

## Step 1 — Get a Groq API key (free)

1. Go to **https://console.groq.com** and sign up / log in.
2. Open **API Keys** → **Create API Key**: https://console.groq.com/keys
3. Copy the key (it starts with `gsk_...`). You'll paste it into `.env` in Step 5.

> Groq's free developer tier is enough for this project. Keep the key secret —
> it's already covered by `.gitignore` so it won't be committed.

---

## Step 2 — Install Homebrew (if you don't have it)

Homebrew is the macOS package manager. Check first:

```bash
brew --version
```

If that errors, install it, then follow the on-screen "Next steps" to add brew
to your PATH:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

> On Apple Silicon, Homebrew lives at `/opt/homebrew`. If `brew` isn't found
> after install, run:
> `echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile && source ~/.zprofile`

---

## Step 3 — Install Python 3.11+ (via Homebrew)

Check your version (need 3.10+):

```bash
python3 --version
```

If it's missing or older:

```bash
brew install python@3.11
```

---

## Step 4 — Create a virtual environment & install dependencies

A venv keeps this project's packages isolated from the rest of your system.

```bash
cd ~/Documents/launch-war-room
python3 -m venv .venv
source .venv/bin/activate        # your prompt now shows (.venv)
pip install --upgrade pip
pip install -r requirements.txt
```

This installs LangGraph, LangChain, the Groq integration, the MCP libraries,
FAISS, the local-embeddings stack (sentence-transformers), and the search
client. All ship prebuilt wheels for Apple Silicon — nothing compiles from
source.

> **Re-opening later?** Every new terminal session, re-activate the venv:
> `cd ~/Documents/launch-war-room && source .venv/bin/activate`

---

## Step 5 — Configure the environment (paste your Groq key)

Copy the example config, then add your key:

```bash
cp .env.example .env
```

Open `.env` in any editor (e.g. `nano .env` or `open -e .env`) and set:

```
GROQ_API_KEY=gsk_...your key from Step 1...
```

Leave the rest as-is. Defaults:
- `GROQ_MODEL=llama-3.3-70b-versatile` — best structured-output reliability.
  Prefer speed / free-tier headroom? Set `GROQ_MODEL=llama-3.1-8b-instant`.
- `EMBED_PROVIDER=huggingface` with `all-MiniLM-L6-v2` — local embeddings.

---

## Step 6 — Build the RAG index (once)

This embeds the compliance + brand-voice corpus into a local FAISS index. The
first run downloads the small embedding model (~90 MB) and caches it, so it's
fast afterwards. No Groq call happens here — embeddings are fully local.

```bash
python -m src.rag.build_index
```

You should see `Loaded N chunks ...` then `Saved FAISS index to rag_index`.
Re-run this any time you edit files under `data/`.

---

## Step 7 — Prove the compliance gate works (fast check)

Test the gate in isolation on a deliberately non-compliant caption. This is the
quickest way to confirm your Groq key + RAG are wired correctly.

```bash
python -m scripts.check_gate
```

Expected: **VERDICT: FAIL**, with `"cure acne"` and `"antibacterial"` flagged as
`PROHIBITED`, ending in `OK — gate correctly rejected the non-compliant caption.`

---

## Step 8 — Run the full War Room

```bash
python app.py
```

This runs the sample brief (`examples/sample_brief.json`) end to end. You'll see
the **routing trace** (supervisor → recon → trend → copywriter → compliance →
… → packager) and the final campaign brief. Groq is fast, so a full run
(including a revision loop) typically finishes in seconds.

Save the output, or run your own brief:

```bash
python app.py --save examples/sample_output.md
python app.py my_brief.json          # your own JSON (see keys in examples/sample_brief.json)
```

---

## Step 9 — (Optional) Streamlit UI

For a clickable demo — nice for the submission video / Instagram feature:

```bash
streamlit run streamlit_app.py
```

It opens in your browser. Fill in the brief in the sidebar, hit **Run war room**,
and watch the verdict + trace update.

---

## Step 10 — Ship it (GitHub submission)

The capstone wants a GitHub repo with a clear README (already included).

```bash
git init
git add .
git commit -m "Launch War Room — multi-agent compliance-gated campaign builder"
# create an empty repo on github.com, then:
git remote add origin https://github.com/<you>/launch-war-room.git
git push -u origin main
```

`.gitignore` already excludes `.venv/`, `.env` (your key!), and `rag_index/`.
Note in your README that graders must add their own `GROQ_API_KEY` and run
`python -m src.rag.build_index` after cloning.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `GROQ_API_KEY is not set` | Add your key to `.env` (Step 5). Get one at https://console.groq.com/keys |
| `401 / invalid api key` | The key is wrong or has extra spaces/quotes. Re-copy it; no quotes needed in `.env`. |
| `model ... decommissioned` / 404 model | Groq rotates models. Set `GROQ_MODEL` to a current one from https://console.groq.com/docs/models (e.g. `llama-3.1-8b-instant`). |
| `429 rate limit` | Free-tier limit hit. Wait a minute, or switch to the smaller `llama-3.1-8b-instant`, or lower `num_variants`. |
| `RAG index not found at rag_index` | Run `python -m src.rag.build_index` (Step 6). |
| First index build is slow | It's downloading the embedding model once (~90 MB). Subsequent runs use the cache. |
| `ModuleNotFoundError` | Activate the venv: `source .venv/bin/activate`, then `pip install -r requirements.txt`. |
| Structured-output / JSON parse warnings | Rare; the built-in JSON-repair fallback recovers. `llama-3.3-70b-versatile` is the most reliable. |
| DuckDuckGo `[search unavailable ...]` | Rate-limited or offline; the run still completes with less intel. Retry later. |
| `[mcp] ... fell back to direct call` | The MCP subprocess couldn't start; the system auto-falls back. Check `python mcp_server/server.py` runs without import errors. |

---

## What "done" looks like

You've satisfied every part of the brief when:

- `python -m scripts.check_gate` prints **FAIL** on the planted violation, and
- `python app.py` shows a trace with a **FAIL → revise → PASS** compliance loop and prints a final brief.

That single traced run — a prohibited claim caught, sent back, and fixed — is
your demo hero moment and your strongest shot at the top-3 Instagram feature.
