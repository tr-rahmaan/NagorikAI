# NagorikAI `/docs` Module

**Live URL:** [https://nagorikai.streamlit.app/docs](https://nagorikai.streamlit.app/docs)  
**Source Route:** `pages/docs.py` (`src/docs_manager.py`, `src/telemetry.py`, `config/docs_config.json`)

---

## Why this matters

The `/docs` module is your single source of truth — a clear pitch deck for judges/investors/partners, a transparent technical document for engineers, and a live dashboard reflecting real data. It improves evaluation speed, fairness, trust, credibility, product readiness, and scalability.

---

## How it is implemented in NagorikAI

1. **`/docs` Route (`pages/docs.py`)**: Exposed natively by Streamlit multipage routing at `/docs` (`https://nagorikai.streamlit.app/docs`) and linked directly from the `app.py` sidebar.
2. **Pitch Deck Sections (`config/docs_config.json`)**: Structured Hero + 5 editable sections covering the citizen problem, dual-engine solution, Dalal-Free guardrail, UN SDG impact, and deployment roadmap.
3. **Technical Docs (`pages/docs.py`)**: Includes inline responsive SVG System Architecture and Data-Flow diagrams (plus Mermaid source), live-inspected `requirements.txt` tech stack, API & internal module contracts, dynamic automated test counts, and the **Model Context Protocol (MCP)** Server & Client Inventory with a live `stdio` handshake probe (`src/mcp_server.py` + `src/mcp_client.py` + `.mcp.json`).
4. **Live Data Connection (`src/telemetry.py`)**: Aggregates live state directly from:
   - `data/*.json` (verified govt service gazettes & `HybridVectorStore` chunk counts)
   - `scratch/chat_history.json` (active conversations, queries, Dalal alerts, potential BDT savings)
   - `scratch/telemetry.json` (real-time zero-PII events for `session_started`, `rag_query`, `vision_audit`, `tts_generated`, `docs_viewed`, and `docs_config_updated`)
5. **Admin Panel & Visibility Scheduling (`src/docs_manager.py`)**:
   - Edit Hero and all Pitch Deck sections (updates persist immediately to `config/docs_config.json`).
   - Toggle public visibility **`ON`**, **`OFF`**, or **`SCHEDULED`** (with Asia/Dhaka `BST` start & end date/time window).
   - Add, edit, or remove Team members with automatic `240x240` px center-cropped Pillow image resizing.
   - Admin passcode configurable via `DOCS_ADMIN_PASSWORD` environment variable or `st.secrets` (default: `nagorik2026`).

---

## Verification checklist

- **Access:** `OFF` → not accessible · `ON` → public · date range (`SCHEDULED`) → visible only in window.
- **Pitch deck:** all sections visible, editable in Admin Panel, changes reflect immediately.
- **Team:** add members with image (auto-resized via Pillow), name, role, email — consistent styling.
- **Tech docs:** architecture & data-flow diagrams load, APIs listed, stack clear.
- **Live data:** app changes (`app.py` queries, vision audits, TTS, `data/*.json`) reflect in `/docs` — no static content.
- **UX:** works on desktop & mobile, easy navigation, clean formal institutional layout.

---

## Final check

Anyone opening `/docs` understands NagorikAI in 2 minutes, evaluates the system in 10 minutes, trusts the live operational data, and sees a polished production product.
