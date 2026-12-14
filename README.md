# 🇧🇩 NagorikAI (নাগরিক AI)
### GovCopilot & Dalal-Free Citizen Assistant for Bangladesh Public Services
**Official Entry for the International AI Builders Congress 2026**

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://nagorikai.streamlit.app)
[![Docs Portal](https://img.shields.io/badge/Docs%20%26%20Live%20Telemetry-%2Fdocs-006a4e.svg)](https://nagorikai.streamlit.app/docs)
[![MCP Server](https://img.shields.io/badge/MCP-12%20Endpoints%20(stdio%20%7C%20HTTP%20%7C%20SSE)-1e3a8a.svg)](.mcp.json)
[![Tests Passing](https://img.shields.io/badge/pytest-12%20passed%20(100%25)-brightgreen.svg)](tests/test_rag.py)
[![Model](https://img.shields.io/badge/LLM-Gemini%203.5%2F3.8%20Flash-blue.svg)](https://ai.google.dev)
[![Hotline](https://img.shields.io/badge/ACC%20Hotline-106%20(দুদক)-red.svg)](https://acc.org.bd)
[![SDG Alignment](https://img.shields.io/badge/UN%20SDGs-16%20%7C%2010%20%7C%209-orange.svg)](#-6-social-impact--un-sdg-alignment)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> *"We are not just building an AI chatbot. We are building a bridge between citizens and the public services they deserve."*

---

## 📌 1. The Citizen Problem & Economic Exploitation

Every year, millions of citizens across Bangladesh require frontline public administrative services:

| Public Service | Statutory Official Portal | Official Helpline | Statutory Legal Fee Cap |
| :--- | :--- | :--- | :--- |
| **জাতীয় পরিচয়পত্র (NID) সংশোধন ও রি-ইস্যু** | [`services.nidw.gov.bd`](https://services.nidw.gov.bd) | `105` (Toll-Free) | **৳২৩০ – ৳৫৭৫** |
| **ই-পাসপোর্ট আবেদন ও নবায়ন** | [`epassport.gov.bd`](https://epassport.gov.bd) | `16445` / `333` | **৳৪,০২৫** *(48P, 5Y Regular)* |
| **ই-নামজারি ও জমাভাগ (Land Mutation)** | [`mutation.land.gov.bd`](https://mutation.land.gov.bd) | `16122` | **৳১,১৭০** *(Statutory Cap)* |

### The Systemic Gap:
* **The Dalal Syndicate Extortion:** Due to confusing procedural circulars and fear of administrative rejection, an informal parallel economy of unauthorized middlemen (**দালাল / Dalals**) charges citizens **৳৫,০০০ to ৳৩০,০০০**—an extortionate markup of up to **2,500%**.
* **Procedural Anxiety & Travel Waste:** Rural citizens frequently travel hours to district offices, only to be turned away because of simple document discrepancies (e.g., spelling mismatches, missing seals, or incorrect court fee stamps).
* **The Literacy Divide:** Official gazettes are published in complex bureaucratic legal Bangla, leaving rural and lower-literacy citizens dependent on predatory intermediaries.

---

## 💡 2. How NagorikAI Works: Dual-Engine Civic & MCP Architecture

**NagorikAI** guides citizens through a formal institutional workflow—starting with a **How It Works** onboarding screen before launching the AI assistant, maintaining ChatGPT/Gemini-style persistent conversation history in the sidebar, exposing a live **`/docs`** portal, and serving its capabilities over the **Model Context Protocol (MCP)**.

```mermaid
flowchart TD
    Citizen["Citizen (Web / Mobile / Voice)"] --> HowScreen["Formal 'How It Works' Onboarding (app.py)"]
    HowScreen --> Workspace["Civic AI Workspace + Sidebar History (ChatHistoryManager)"]
    Workspace --> Router{"Service & Guardrail Pipeline"}

    Router -->|"Retrieval"| BM25["HybridVectorStore (BM25 + Banglish Stemmer)\ndata/*.json Official Gazettes"]
    Router -->|"Fee / Broker Scan"| DalalEngine["DalalDetector (ACC 106 & Savings Calculator)"]
    Router -->|"Document Photo"| Vision["DocumentVisionChecker (Gemini Vision + Heuristics)"]

    BM25 --> GeminiLLM["Gemini Multimodal LLM (3.5s Timeout)"]
    GeminiLLM --> FallbackCheck{"API Available?"}
    FallbackCheck -->|"Online"| Synthesizer["Cited Bangla Response + Optional gTTS Audio"]
    FallbackCheck -->|"Offline / Timeout"| Deterministic["Deterministic Offline Gazette Engine"]
    Deterministic --> Synthesizer
    DalalEngine -->|"Extortion Detected"| AlertBanner["ACC Hotline 106 Alert + Savings Pill"]
    AlertBanner --> Synthesizer

    Synthesizer --> Telemetry["Zero-PII TelemetryTracker (scratch/telemetry.json)"]
    Telemetry --> DocsPortal["/docs Portal (pages/docs.py)\nDocumentation • Tech Docs • Live Dashboard • Admin"]

    MCPServer["MCP Server: nagorik-ai (src/mcp_server.py)\n6 Tools • 4 Resources • 2 Prompts"] <-->|"stdio / streamable-http / sse"| MCPClient["MCPClientBridge (src/mcp_client.py)\n& External Agents (.mcp.json)"]
    MCPServer --> BM25
    MCPServer --> DalalEngine
    MCPServer --> Vision
    MCPServer --> Telemetry
```

### 1. GovCopilot (The Verified Public Assistant)
* **Formal Onboarding & History:** Opens with an institutional *How It Works* guide (`app.py`) and tracks multi-turn sessions grouped by date (`Today`, `Yesterday`, `Previous 7 Days`, `Older`) via `src/history_manager.py`.
* **Zero-Hallucination Grounding:** Answers are generated strictly from chunked, verified government gazettes and fee circulars (`data/*.json`).
* **Morphological Query Expansion:** Understands formal Bengali, colloquial Bengali, and phonetic Banglish (e.g., *"passporter fee koto"* $\rightarrow$ *"পাসপোর্টের সরকারি ফি কত"*).
* **Deterministic Offline Engine:** If cloud APIs experience downtime, NagorikAI seamlessly falls back to local deterministic rule-trees with 100% service continuity.

### 2. Dalal-Free Guardrail (Active Anti-Corruption Shield)
* **Real-Time Extortion Detection:** Scans queries for broker mentions, bribery phrases, and inflated fees (e.g., *"৮ হাজার টাকা চাচ্ছে"*).
* **Savings Metric:** Instantly calculates the mathematical difference between the claimed rate and the gazetted fee (e.g., *"সম্ভাব্য নাগরিক সাশ্রয়: ৩,৯৭৫ টাকা"*).
* **Direct Escalation Channels:** Surfaces direct helpline references to the Anti-Corruption Commission (**দুদক ১০৬**), Land (**১৬১২২**), e-Passport (**১৬৪৪৫**), NID (**১০৫**), and Police (**৯৯৯**).

### 3. Live `/docs` Single-Source Hub (`https://nagorikai.streamlit.app/docs`)
* **Documentation View:** Editable product overview, problem/solution summary, live KPI strip, and live service coverage table read directly from `data/*.json`.
* **Technical Docs:** Responsive inline SVG System Architecture & Data-Flow diagrams, live `requirements.txt` stack inspection, API contracts, and a live **MCP Handshake & Tool Probe**.
* **Live Dashboard:** Real-time telemetry (sessions, queries, Dalal alerts, BDT savings protected, vision audits, TTS clips, and zero-PII event stream) synced from `app.py` via `src/telemetry.py`.
* **Admin Panel:** Passcode-protected control panel (`DOCS_ADMIN_PASSWORD`, default `nagorik2026`) to edit documentation sections and toggle `/docs` visibility between **`ON`**, **`OFF`**, or **`SCHEDULED`** (Asia/Dhaka BST date/time window).

---

## 🔌 3. Model Context Protocol (MCP) Usage

NagorikAI implements both an **MCP Server** (`src/mcp_server.py`) and an **MCP Client Bridge** (`src/mcp_client.py`) using the official `mcp` Python SDK (`FastMCP` + `ClientSession`), discoverable via [`.mcp.json`](.mcp.json).

| Component | File | Transports | Endpoint Counts & Capabilities |
| :--- | :--- | :--- | :--- |
| **MCP Server (`nagorik-ai`)** | [`src/mcp_server.py`](src/mcp_server.py) | `stdio` (default), `streamable-http`, `sse` | **12 Endpoints Total:** **6 Tools**, **3 Static Resources + 1 Resource Template**, **2 Prompts** |
| **MCP Client Bridge (`MCPClientBridge`)** | [`src/mcp_client.py`](src/mcp_client.py) | `stdio` (JSON-RPC 2.0) | `initialize`, `list_tools`, `list_resources`, `list_resource_templates`, `list_prompts`, `call_tool`, `read_resource` |
| **Cross-Project Config** | [`.mcp.json`](.mcp.json) | `stdio` | Drop-in config for Claude Desktop, Cursor, Antigravity, and external MCP hosts |

### Exposed MCP Endpoints:
* **Tools (6):** `search_civic_gazette`, `ask_nagorik_rag`, `scan_dalal_extortion`, `get_statutory_fees`, `inspect_citizen_document`, `get_live_telemetry`
* **Resources (3 + 1 Template):** `nagorik://services/catalog`, `nagorik://hotlines`, `nagorik://telemetry/snapshot`, `nagorik://service/{service_id}`
* **Prompts (2):** `civic_grounding_prompt`, `dalal_audit_prompt`

---

## 🚀 4. Key Feature Matrix

| Feature | Technical Implementation | Practical Citizen / Evaluator Benefit | Status |
| :--- | :--- | :--- | :--- |
| **Strictly Grounded Bangla Q&A** | BM25 rank fusion + Banglish expansion + Gemini / deterministic fallback | Eliminates misinformation and fabricated rules | ✅ **Production Live** |
| **Dalal-Free Protection Alert** | Pattern matching & statutory fee cap comparison (`DalalDetector`) | Warns citizens against predatory rates in real time | ✅ **Production Live** |
| **Statutory Fee & Checklist Module** | Dynamic gazette breakdown (Base Fee + 15% VAT + Delivery) | Transparent cost breakdown before applying | ✅ **Production Live** |
| **Document Vision Inspector** | Multimodal Gemini Vision document auditor + resolution/heuristic checks | Pre-flight check for blur, missing seals, and legibility | ✅ **Production Live** |
| **Bangla Voice Output (TTS)** | Bengali audio synthesis via `gTTS` with markdown/URL sanitization | Accessibility for rural & non-literate citizens | ✅ **Production Live** |
| **Persistent Chat History** | Multi-session JSON persistence with date grouping (`ChatHistoryManager`) | ChatGPT/Gemini-style sidebar history & resume | ✅ **Production Live** |
| **`/docs` Live Portal & Admin** | Streamlit `/docs` route + `DocsManager` + `TelemetryTracker` | Single source of truth with `ON`/`OFF`/`SCHEDULED` control | ✅ **Production Live** |
| **MCP Server & Client Bridge** | `FastMCP` server (`12` endpoints) + `ClientSession` `stdio` probe | Standardized protocol reuse for external AI agents | ✅ **Production Live** |

---

## 🛠️ 5. Technical Architecture & Tech Stack

* **Frontend Framework:** Python 3.10+, Streamlit (`app.py` + `pages/docs.py`) with institutional styling (`#006A4E` Government Green, `#0F172A` Deep Navy, `#FFFFFF` Pure White).
* **Retrieval-Augmented Generation (RAG):** Custom `HybridVectorStore` with Bengali morphological suffix stemming, Banglish phonetic mapping, and service-intent boosting.
* **LLM Orchestration:** Google Gemini (`google-genai` SDK) with 3.5s `ThreadPoolExecutor` timeout and local deterministic fallback.
* **Protocol Layer:** Official `mcp` Python SDK (`FastMCP` server + `ClientSession` `stdio` bridge).
* **Voice & Vision:** `gTTS` (`lang='bn'`) and `Pillow` + Gemini Multimodal Vision.
* **State & Telemetry:** `ChatHistoryManager` (`scratch/chat_history.json`), `DocsManager` (`config/docs_config.json`), and zero-PII `TelemetryTracker` (`scratch/telemetry.json`).

---

## 🌍 6. Social Impact & UN SDG Alignment

| UN Sustainable Development Goal | How NagorikAI Drives Real Impact |
| :--- | :--- |
| **SDG 16: Peace, Justice & Strong Institutions** | Actively reduces administrative corruption, promotes transparency in public expenditures, and connects citizens directly to statutory complaint helplines (**দুদক ১০৬**). |
| **SDG 10: Reduced Inequalities** | Democratizes legal information for rural and marginalized populations through Banglish phonetic input and native Bangla voice narration. |
| **SDG 9: Industry, Innovation & Infrastructure** | Provides resilient, zero-downtime digital public infrastructure capable of functioning offline and interoperating via MCP. |

---

## 🧪 7. Automated Testing & Verification

NagorikAI is verified with an automated test suite covering vector retrieval, Dalal detection, chat history persistence, `/docs` access scheduling & telemetry, MCP `stdio` round-trip, and multimodal vision:

```bash
# Run the automated test suite
python3 -m pytest tests/test_rag.py -v
```

### Verified Test Results:
```text
tests/test_rag.py::TestNagorikAI::test_chat_history_manager PASSED       [  8%]
tests/test_rag.py::TestNagorikAI::test_dalal_detector_clean_query PASSED [ 16%]
tests/test_rag.py::TestNagorikAI::test_dalal_detector_flagged_bribe PASSED [ 25%]
tests/test_rag.py::TestNagorikAI::test_docs_access_toggle_and_schedule PASSED [ 33%]
tests/test_rag.py::TestNagorikAI::test_docs_pitch_and_team_auto_resize PASSED [ 41%]
tests/test_rag.py::TestNagorikAI::test_live_telemetry_reflects_in_snapshot PASSED [ 50%]
tests/test_rag.py::TestNagorikAI::test_mcp_server_inventory_and_stdio_roundtrip PASSED [ 58%]
tests/test_rag.py::TestNagorikAI::test_rag_query_response PASSED         [ 66%]
tests/test_rag.py::TestNagorikAI::test_search_land_mutation PASSED       [ 75%]
tests/test_rag.py::TestNagorikAI::test_search_nid_fee PASSED             [ 83%]
tests/test_rag.py::TestNagorikAI::test_vector_store_initialization PASSED [ 91%]
tests/test_rag.py::TestNagorikAI::test_vision_checker_synthetic_doc PASSED [100%]

============================== 12 passed in 2.48s ==============================
```

---

## 💻 8. Local Setup & Execution Guide

### Prerequisites
* Python 3.10, 3.11, 3.12, or 3.13
* Active Google Gemini API Key (optional for offline deterministic mode)

### Installation & Running

1. **Clone the repository:**
   ```bash
   git clone https://github.com/tr-rahmaan/NagorikAI.git
   cd NagorikAI
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set environment variables (optional):**
   ```bash
   export GEMINI_API_KEY="your-gemini-api-key"
   export DOCS_ADMIN_PASSWORD="your-admin-passcode"   # defaults to nagorik2026
   ```

4. **Launch the Streamlit portal (`/` and `/docs`):**
   ```bash
   streamlit run app.py
   ```
   *Main app opens at `http://localhost:8501` and the documentation/telemetry portal is at `http://localhost:8501/docs`.*

5. **Run the standalone MCP Server (optional for external MCP clients):**
   ```bash
   python3 src/mcp_server.py --transport stdio
   # Or over HTTP / SSE:
   python3 src/mcp_server.py --transport streamable-http
   ```

---

## 🌐 9. Official Submission & Repository Links

* **Live App:** [https://nagorikai.streamlit.app](https://nagorikai.streamlit.app)
* **Live `/docs` Portal:** [https://nagorikai.streamlit.app/docs](https://nagorikai.streamlit.app/docs)
* **GitHub Repository:** [https://github.com/tr-rahmaan/NagorikAI](https://github.com/tr-rahmaan/NagorikAI)
* **Project Track:** GovTech / AI for Good / Public Administrative Transparency / Citizen First

---

## 📄 10. License & Citations

This project is licensed under the **MIT License** — free and open for public civic deployment.  
All administrative fee data and procedure rules are sourced directly from verified official gazettes published by:
- Ministry of Home Affairs, Government of Bangladesh (`epassport.gov.bd`)
- Bangladesh Election Commission (`services.nidw.gov.bd`)
- Ministry of Land, Government of Bangladesh (`mutation.land.gov.bd`)
