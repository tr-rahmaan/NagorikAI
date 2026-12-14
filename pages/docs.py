"""
NagorikAI /docs Module — Single Source of Truth
Accessible at /docs (e.g., https://nagorikai.streamlit.app/docs).
Combines an editable executive Pitch Deck, transparent Technical Documentation
(architecture & data-flow diagrams, APIs, stack), Live System Dashboard,
Team Showcase, and an Admin Panel with ON/OFF + scheduled visibility control.
"""

import html
import os
import sys
from datetime import datetime, time
from zoneinfo import ZoneInfo

import streamlit as st

_PAGES_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_PAGES_DIR)
if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)

from src.docs_manager import DocsManager, DHAKA_TZ
from src.mcp_client import MCPClientBridge
from src.telemetry import TelemetryTracker, collect_live_system_snapshot

LOGO_PATH = os.path.join(_BASE_DIR, "assets", "nagorik_logo.png")
DATA_DIR = os.path.join(_BASE_DIR, "data")
HISTORY_PATH = os.path.join(_BASE_DIR, "scratch", "chat_history.json")
TELEMETRY_PATH = os.path.join(_BASE_DIR, "scratch", "telemetry.json")
DOCS_CONFIG_PATH = os.path.join(_BASE_DIR, "config", "docs_config.json")

st.set_page_config(
    page_title="NagorikAI /docs | Documentation, Technical Docs & Live Telemetry",
    page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else "🏛️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
try:
    if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
        GEMINI_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass

docs_mgr = DocsManager(DOCS_CONFIG_PATH)
tracker = TelemetryTracker(TELEMETRY_PATH)

if "docs_admin_unlocked" not in st.session_state:
    st.session_state.docs_admin_unlocked = False
if "docs_active_tab" not in st.session_state:
    st.session_state.docs_active_tab = "Documentation"
if "docs_viewed_logged" not in st.session_state:
    tracker.record_event("docs_viewed", module="docs")
    st.session_state.docs_viewed_logged = True


def _esc(val: object) -> str:
    return html.escape(str(val or ""), quote=True)


# ==============================================================================
# FORMAL INSTITUTIONAL STYLING (Desktop & Mobile Responsive)
# ==============================================================================
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Bengali:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
    :root {
        --gov-green: #006a4e;
        --gov-green-dark: #00553e;
        --navy: #0f172a;
        --slate: #334155;
        --muted: #64748b;
        --border: #e2e8f0;
        --surface: #f8fafc;
        --font-formal: 'Inter', 'Noto Sans Bengali', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }

    html, body, .stApp, [data-testid="stAppViewContainer"],
    [data-testid="stMarkdownContainer"], button, input, textarea, select, label {
        font-family: var(--font-formal) !important;
        -webkit-font-smoothing: antialiased;
    }
    [data-testid="stIconMaterial"], .material-symbols-rounded, .material-icons {
        font-family: 'Material Symbols Rounded', 'Material Icons' !important;
    }
    code, pre {
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace !important;
    }

    .stApp, .main, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background-color: #ffffff !important;
        color: #0f172a;
    }
    footer, [data-testid="stDeployButton"], [data-testid="stAppDeployButton"], .stDeployButton {
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background: rgba(255, 255, 255, 0.94) !important;
        border-bottom: 1px solid #f1f5f9;
        height: 3rem !important;
    }
    .block-container {
        max-width: 1120px !important;
        padding-top: 3.4rem !important;
        padding-bottom: 3rem !important;
    }

    /* Top Header */
    .docs-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        padding: 14px 18px;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        margin-bottom: 16px;
    }
    .docs-brand-title {
        font-size: 1.28rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.3;
    }
    .docs-brand-sub {
        font-size: 0.84rem;
        color: #475569;
        margin-top: 2px;
    }
    .docs-pill-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
    }
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.02em;
    }
    .badge-live {
        background: #ecfdf5;
        border: 1px solid #a7f3d0;
        color: #065f46;
    }
    .badge-sched {
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        color: #1e40af;
    }
    .badge-off {
        background: #fef2f2;
        border: 1px solid #fecaca;
        color: #991b1b;
    }
    .dot-green {
        width: 7px; height: 7px; border-radius: 50%; background: #006a4e; display: inline-block;
    }

    /* Horizontal Navigation Radio styled as crisp tabs */
    div[role="radiogroup"] {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        background: #f8fafc;
        padding: 6px;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        margin-bottom: 20px;
    }
    div[role="radiogroup"] > label {
        background: transparent !important;
        border: 1px solid transparent !important;
        border-radius: 7px !important;
        padding: 6px 14px !important;
        margin: 0 !important;
        cursor: pointer;
    }
    div[role="radiogroup"] > label:has(input:checked) {
        background: #006a4e !important;
        color: #ffffff !important;
        border-color: #006a4e !important;
    }
    div[role="radiogroup"] > label:has(input:checked) p {
        color: #ffffff !important;
        font-weight: 600 !important;
    }
    div[role="radiogroup"] > label > div:first-child {
        display: none !important;
    }

    /* Hero Card */
    .pitch-hero {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #e2e8f0;
        border-left: 5px solid #006a4e;
        border-radius: 12px;
        padding: 26px 28px;
        margin-bottom: 20px;
    }
    .pitch-kicker {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #006a4e;
        margin-bottom: 6px;
    }
    .pitch-title {
        font-size: 2rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0 0 6px 0;
        line-height: 1.22;
    }
    .pitch-tagline {
        font-size: 1.06rem;
        font-weight: 600;
        color: #334155;
        margin-bottom: 12px;
    }
    .pitch-lead {
        font-size: 0.98rem;
        color: #334155;
        line-height: 1.72;
        max-width: 860px;
        margin-bottom: 16px;
    }
    .pitch-links {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
    }
    .pitch-link-btn {
        display: inline-block;
        padding: 6px 14px;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        text-decoration: none;
        border: 1px solid #cbd5e1;
        color: #0f172a !important;
        background: #ffffff;
    }
    .pitch-link-btn.primary {
        background: #006a4e;
        border-color: #006a4e;
        color: #ffffff !important;
    }

    /* Pitch Deck Section Cards */
    .sec-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 20px 22px;
        margin-bottom: 14px;
        height: 100%;
    }
    .sec-num {
        font-size: 0.78rem;
        font-weight: 700;
        color: #006a4e;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        margin-bottom: 4px;
    }
    .sec-title {
        font-size: 1.14rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 4px;
    }
    .sec-sub {
        font-size: 0.88rem;
        font-weight: 600;
        color: #475569;
        margin-bottom: 10px;
    }
    .sec-body {
        font-size: 0.93rem;
        color: #334155;
        line-height: 1.65;
        margin-bottom: 10px;
    }
    .sec-bullets {
        margin: 0 0 12px 0;
        padding-left: 18px;
        color: #334155;
        font-size: 0.9rem;
        line-height: 1.65;
    }
    .sec-bullets li {
        margin-bottom: 5px;
    }
    .sec-metric {
        display: inline-block;
        background: #ecfdf5;
        border: 1px solid #a7f3d0;
        color: #065f46;
        font-size: 0.8rem;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 5px;
    }

    /* KPI Strip */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
        margin-bottom: 20px;
    }
    .kpi-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 9px;
        padding: 14px 16px;
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .kpi-val {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0f172a;
        margin-top: 4px;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #006a4e;
        font-weight: 600;
        margin-top: 2px;
    }

    /* Team Cards */
    .team-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 20px 18px;
        text-align: center;
        margin-bottom: 14px;
    }
    .team-avatar {
        width: 96px;
        height: 96px;
        border-radius: 50%;
        object-fit: cover;
        border: 2px solid #006a4e;
        margin: 0 auto 12px auto;
        display: block;
    }
    .team-name {
        font-size: 1.06rem;
        font-weight: 700;
        color: #0f172a;
    }
    .team-role {
        display: inline-block;
        background: #f1f5f9;
        color: #006a4e;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 999px;
        margin: 6px 0 8px 0;
    }
    .team-email {
        font-size: 0.84rem;
        color: #334155;
        margin-bottom: 8px;
        word-break: break-word;
    }
    .team-email a {
        color: #006a4e;
        text-decoration: none;
        font-weight: 500;
    }
    .team-bio {
        font-size: 0.86rem;
        color: #475569;
        line-height: 1.55;
    }

    /* Diagram Container */
    .diagram-frame {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 16px;
        overflow-x: auto;
    }
    .diagram-frame svg {
        width: 100%;
        height: auto;
        min-width: 620px;
        display: block;
    }

    /* Locked Gate Card */
    .lock-card {
        max-width: 620px;
        margin: 2rem auto 1.5rem auto;
        background: #ffffff;
        border: 1px solid #fecaca;
        border-top: 4px solid #b91c1c;
        border-radius: 10px;
        padding: 28px 26px;
        text-align: center;
    }
    .lock-title {
        font-size: 1.35rem;
        font-weight: 700;
        color: #991b1b;
        margin-bottom: 8px;
    }
    .lock-msg {
        font-size: 0.96rem;
        color: #334155;
        line-height: 1.65;
        margin-bottom: 12px;
    }
    .lock-meta {
        font-size: 0.82rem;
        color: #64748b;
    }

    @media (max-width: 768px) {
        .kpi-grid {
            grid-template-columns: repeat(2, 1fr);
        }
        .pitch-title {
            font-size: 1.5rem;
        }
        .pitch-hero {
            padding: 18px 16px;
        }
    }
</style>
""", unsafe_allow_html=True)


# ==============================================================================
# DIAGRAMS (Responsive Inline SVGs — Guaranteed Instant Load)
# ==============================================================================
ARCH_SVG = """
<svg viewBox="0 0 920 380" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="NagorikAI System Architecture Diagram">
  <rect x="0" y="0" width="920" height="380" rx="10" fill="#ffffff"/>
  <!-- Layer 1: Presentation -->
  <rect x="20" y="24" width="880" height="82" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="36" y="46" font-size="11" font-weight="700" fill="#006a4e">PRESENTATION LAYER (STREAMLIT MULTI-PAGE PORTAL)</text>
  <rect x="36" y="56" width="200" height="38" rx="6" fill="#ffffff" stroke="#006a4e" stroke-width="1.5"/>
  <text x="136" y="79" text-anchor="middle" font-size="12" font-weight="600" fill="#0f172a">app.py • Civic Assistant</text>
  <rect x="254" y="56" width="200" height="38" rx="6" fill="#ffffff" stroke="#006a4e" stroke-width="1.5"/>
  <text x="354" y="79" text-anchor="middle" font-size="12" font-weight="600" fill="#0f172a">Statutory Fee &amp; Checklists</text>
  <rect x="472" y="56" width="200" height="38" rx="6" fill="#ffffff" stroke="#006a4e" stroke-width="1.5"/>
  <text x="572" y="79" text-anchor="middle" font-size="12" font-weight="600" fill="#0f172a">Vision Pre-Audit UI</text>
  <rect x="690" y="56" width="194" height="38" rx="6" fill="#ecfdf5" stroke="#006a4e" stroke-width="1.5"/>
  <text x="787" y="79" text-anchor="middle" font-size="12" font-weight="700" fill="#065f46">pages/docs.py (/docs Hub)</text>

  <!-- Arrows Layer 1 -> Layer 2 -->
  <line x1="136" y1="106" x2="136" y2="136" stroke="#64748b" stroke-width="1.5"/>
  <line x1="354" y1="106" x2="354" y2="136" stroke="#64748b" stroke-width="1.5"/>
  <line x1="572" y1="106" x2="572" y2="136" stroke="#64748b" stroke-width="1.5"/>
  <line x1="787" y1="106" x2="787" y2="136" stroke="#64748b" stroke-width="1.5"/>

  <!-- Layer 2: Guardrails & Core Engines -->
  <rect x="20" y="136" width="880" height="100" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="36" y="158" font-size="11" font-weight="700" fill="#0f172a">CORE ORCHESTRATION &amp; ANTI-CORRUPTION GUARDRAILS</text>
  <rect x="36" y="170" width="195" height="52" rx="6" fill="#fef2f2" stroke="#b91c1c" stroke-width="1.5"/>
  <text x="133" y="193" text-anchor="middle" font-size="12" font-weight="700" fill="#991b1b">DalalDetector</text>
  <text x="133" y="210" text-anchor="middle" font-size="10" fill="#7f1d1d">Bribe Scan &amp; ACC 106</text>

  <rect x="249" y="170" width="215" height="52" rx="6" fill="#ffffff" stroke="#0f172a" stroke-width="1.5"/>
  <text x="356" y="193" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">RAGEngine</text>
  <text x="356" y="210" text-anchor="middle" font-size="10" fill="#475569">Gemini 3.5s + Offline Fallback</text>

  <rect x="482" y="170" width="200" height="52" rx="6" fill="#ffffff" stroke="#0f172a" stroke-width="1.5"/>
  <text x="582" y="193" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">DocumentVisionChecker</text>
  <text x="582" y="210" text-anchor="middle" font-size="10" fill="#475569">Gemini Vision + Heuristic Audit</text>

  <rect x="700" y="170" width="184" height="52" rx="6" fill="#ffffff" stroke="#0f172a" stroke-width="1.5"/>
  <text x="792" y="193" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Docs &amp; Telemetry</text>
  <text x="792" y="210" text-anchor="middle" font-size="10" fill="#475569">Schedule Gate + Live Snapshot</text>

  <!-- Arrows Layer 2 -> Layer 3 -->
  <line x1="240" y1="236" x2="240" y2="268" stroke="#64748b" stroke-width="1.5"/>
  <line x1="480" y1="236" x2="480" y2="268" stroke="#64748b" stroke-width="1.5"/>
  <line x1="760" y1="236" x2="760" y2="268" stroke="#64748b" stroke-width="1.5"/>

  <!-- Layer 3: Knowledge, Persistence & External APIs -->
  <rect x="20" y="268" width="880" height="90" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="36" y="290" font-size="11" font-weight="700" fill="#006a4e">KNOWLEDGE BASE, PERSISTENCE &amp; EXTERNAL AI SERVICES</text>
  <rect x="36" y="302" width="270" height="42" rx="6" fill="#ecfdf5" stroke="#006a4e" stroke-width="1.5"/>
  <text x="171" y="321" text-anchor="middle" font-size="12" font-weight="700" fill="#065f46">HybridVectorStore (BM25)</text>
  <text x="171" y="336" text-anchor="middle" font-size="10" fill="#047857">data/*.json Official Gazettes</text>

  <rect x="324" y="302" width="270" height="42" rx="6" fill="#ffffff" stroke="#64748b" stroke-width="1.5"/>
  <text x="459" y="321" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">State &amp; Config Persistence</text>
  <text x="459" y="336" text-anchor="middle" font-size="10" fill="#475569">chat_history.json • telemetry.json • docs_config.json</text>

  <rect x="612" y="302" width="272" height="42" rx="6" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.5"/>
  <text x="748" y="321" text-anchor="middle" font-size="12" font-weight="700" fill="#1e3a8a">Google Gemini API &amp; gTTS</text>
  <text x="748" y="336" text-anchor="middle" font-size="10" fill="#1e40af">google-genai Multimodal + Bangla Speech</text>
</svg>
"""

DATA_FLOW_SVG = """
<svg viewBox="0 0 920 270" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="NagorikAI Request Data-Flow Diagram">
  <rect x="0" y="0" width="920" height="270" rx="10" fill="#ffffff"/>
  <!-- Step 1 -->
  <rect x="20" y="88" width="145" height="72" rx="8" fill="#f8fafc" stroke="#0f172a" stroke-width="1.5"/>
  <text x="92" y="117" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">1. Citizen Input</text>
  <text x="92" y="135" text-anchor="middle" font-size="10" fill="#475569">Bangla / Banglish</text>
  <text x="92" y="149" text-anchor="middle" font-size="10" fill="#475569">or Document Photo</text>

  <line x1="165" y1="124" x2="195" y2="124" stroke="#006a4e" stroke-width="2"/>
  <polygon points="195,119 205,124 195,129" fill="#006a4e"/>

  <!-- Step 2 -->
  <rect x="205" y="40" width="175" height="66" rx="8" fill="#fef2f2" stroke="#b91c1c" stroke-width="1.5"/>
  <text x="292" y="66" text-anchor="middle" font-size="12" font-weight="700" fill="#991b1b">2A. Dalal Scan</text>
  <text x="292" y="83" text-anchor="middle" font-size="10" fill="#7f1d1d">Detect broker terms &amp;</text>
  <text x="292" y="96" text-anchor="middle" font-size="10" fill="#7f1d1d">calculate BDT savings</text>

  <rect x="205" y="142" width="175" height="66" rx="8" fill="#ecfdf5" stroke="#006a4e" stroke-width="1.5"/>
  <text x="292" y="168" text-anchor="middle" font-size="12" font-weight="700" fill="#065f46">2B. BM25 Retrieval</text>
  <text x="292" y="185" text-anchor="middle" font-size="10" fill="#047857">Banglish map + Stemmer</text>
  <text x="292" y="198" text-anchor="middle" font-size="10" fill="#047857">Top-K Gazette Chunks</text>

  <line x1="380" y1="73" x2="425" y2="112" stroke="#64748b" stroke-width="1.8"/>
  <line x1="380" y1="175" x2="425" y2="136" stroke="#64748b" stroke-width="1.8"/>
  <polygon points="421,119 432,124 421,129" fill="#0f172a"/>

  <!-- Step 3 -->
  <rect x="432" y="76" width="205" height="96" rx="8" fill="#f8fafc" stroke="#0f172a" stroke-width="1.5"/>
  <text x="534" y="102" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">3. Grounded Synthesis</text>
  <text x="534" y="121" text-anchor="middle" font-size="10" fill="#334155">Primary: Gemini LLM (3.5s)</text>
  <text x="534" y="138" text-anchor="middle" font-size="10" fill="#006a4e" font-weight="600">Fallback: Deterministic Rules</text>
  <text x="534" y="155" text-anchor="middle" font-size="10" fill="#475569">Strict Context-Only Grounding</text>

  <line x1="637" y1="124" x2="672" y2="124" stroke="#006a4e" stroke-width="2"/>
  <polygon points="672,119 682,124 672,129" fill="#006a4e"/>

  <!-- Step 4 -->
  <rect x="682" y="54" width="218" height="140" rx="8" fill="#ffffff" stroke="#006a4e" stroke-width="1.8"/>
  <text x="791" y="80" text-anchor="middle" font-size="12" font-weight="700" fill="#006a4e">4. Citizen Delivery &amp; Logs</text>
  <text x="791" y="102" text-anchor="middle" font-size="10.5" fill="#0f172a">• Cited Formal Bangla Answer</text>
  <text x="791" y="121" text-anchor="middle" font-size="10.5" fill="#991b1b">• Red ACC 106 Alert (if flagged)</text>
  <text x="791" y="140" text-anchor="middle" font-size="10.5" fill="#0f172a">• Optional gTTS Audio MP3</text>
  <text x="791" y="159" text-anchor="middle" font-size="10.5" fill="#0f172a">• Chat History + Live /docs</text>
  <text x="791" y="177" text-anchor="middle" font-size="10" fill="#64748b">Zero-PII Telemetry Update</text>
</svg>
"""


# ==============================================================================
# HELPER RENDERERS
# ==============================================================================
def _render_topbar(access: dict, snapshot: dict):
    mode = access["mode"]
    if not access["allowed"]:
        badge_cls, badge_txt = "badge-off", f"RESTRICTED ({mode})"
    elif mode == "SCHEDULED":
        badge_cls, badge_txt = "badge-sched", "SCHEDULED WINDOW ACTIVE"
    else:
        badge_cls, badge_txt = "badge-live", "PUBLIC • LIVE DATA"

    c1, c2 = st.columns([0.78, 0.22], vertical_alignment="center")
    with c1:
        st.markdown(f"""
        <div class="docs-topbar">
            <div>
                <div class="docs-brand-title">NagorikAI <code>/docs</code> — Single Source of Truth</div>
                <div class="docs-brand-sub">
                    Documentation &bull; Technical Architecture &bull; Live Telemetry &bull; Updated {_esc(snapshot['captured_at'])}
                </div>
            </div>
            <div class="docs-pill-row">
                <span class="status-badge {badge_cls}"><span class="dot-green"></span>{_esc(badge_txt)}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        try:
            st.page_link("app.py", label="← Open NagorikAI App", use_container_width=True)
        except Exception:
            st.markdown(
                '<a class="pitch-link-btn" href="/" target="_self" style="width:100%;text-align:center;">← Open NagorikAI App</a>',
                unsafe_allow_html=True,
            )


def _render_locked_screen(access: dict):
    st.markdown(f"""
    <div class="lock-card">
        <div class="lock-title">{_esc(access['title'])}</div>
        <div class="lock-msg">{_esc(access['reason'])}</div>
        <div class="lock-meta">
            Access Mode: <strong>{_esc(access['mode'])}</strong> &bull;
            Window: <strong>{_esc(access['window_label'])}</strong> &bull;
            Server Time: {_esc(access['now_str'])}
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("Administrator Access (Unlock /docs Settings)"):
        pwd = st.text_input("Admin Passcode", type="password", key="locked_admin_pwd")
        if st.button("Unlock Admin Panel", type="primary", key="btn_locked_unlock"):
            expected = DocsManager.get_admin_password(getattr(st, "secrets", None))
            if pwd == expected:
                st.session_state.docs_admin_unlocked = True
                st.session_state.docs_active_tab = "Admin Panel"
                st.rerun()
            else:
                st.error("Invalid administrator passcode.")


def _render_pitch_deck(cfg: dict, snapshot: dict):
    pitch = cfg.get("pitch_deck", {})
    hero = pitch.get("hero", {})
    sections = pitch.get("sections", [])
    kpis = snapshot["kpis"]

    st.markdown(f"""
    <div class="pitch-hero">
        <div class="pitch-kicker">{_esc(hero.get('event_badge', ''))} &bull; {_esc(hero.get('track', ''))}</div>
        <h1 class="pitch-title">{_esc(hero.get('project_name', 'NagorikAI'))}</h1>
        <div class="pitch-tagline">{_esc(hero.get('tagline', ''))}</div>
        <div class="pitch-lead">{_esc(hero.get('elevator_pitch', ''))}</div>
        <div class="pitch-links">
            <a class="pitch-link-btn primary" href="{_esc(hero.get('live_url', 'https://nagorikai.streamlit.app'))}" target="_blank">Launch Live App ↗</a>
            <a class="pitch-link-btn" href="{_esc(hero.get('repo_url', 'https://github.com/tr-rahmaan/NagorikAI'))}" target="_blank">GitHub Repository ↗</a>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Live KPI Strip (Strictly Live Data — Zero Static Numbers)
    st.markdown(f"""
    <div class="kpi-grid">
        <div class="kpi-box">
            <div class="kpi-label">Verified Services</div>
            <div class="kpi-val">{kpis['services_covered']}</div>
            <div class="kpi-sub">{kpis['indexed_chunks']} indexed RAG chunks</div>
        </div>
        <div class="kpi-box">
            <div class="kpi-label">Citizen Queries</div>
            <div class="kpi-val">{kpis['queries']}</div>
            <div class="kpi-sub">{kpis['sessions']} sessions recorded</div>
        </div>
        <div class="kpi-box">
            <div class="kpi-label">Dalal Alerts &amp; Savings</div>
            <div class="kpi-val">{kpis['savings_bdt']:,} ৳</div>
            <div class="kpi-sub">{kpis['dalal_alerts']} extortion alerts caught</div>
        </div>
        <div class="kpi-box">
            <div class="kpi-label">Verified Test Suite</div>
            <div class="kpi-val">{kpis['test_count']} Tests</div>
            <div class="kpi-sub">{kpis['vision_audits']} vision audits run</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Documentation Sections (2-column responsive grid)
    st.subheader("Documentation")
    for idx in range(0, len(sections), 2):
        cols = st.columns(2, gap="medium")
        for offset in range(2):
            if idx + offset >= len(sections):
                continue
            sec = sections[idx + offset]
            bullets_html = "".join(
                f"<li>{_esc(b)}</li>" for b in sec.get("bullets", []) if str(b).strip()
            )
            metric_badge = (
                f'<span class="sec-metric">{_esc(sec["highlight_metric"])}</span>'
                if sec.get("highlight_metric")
                else ""
            )
            with cols[offset]:
                st.markdown(f"""
                <div class="sec-card">
                    <div class="sec-num">Section {_esc(sec.get('number', ''))}</div>
                    <div class="sec-title">{_esc(sec.get('title', ''))}</div>
                    <div class="sec-sub">{_esc(sec.get('subtitle', ''))}</div>
                    <div class="sec-body">{_esc(sec.get('summary', ''))}</div>
                    <ul class="sec-bullets">{bullets_html}</ul>
                    {metric_badge}
                </div>
                """, unsafe_allow_html=True)

    # Live Grounded Official Service Matrix from data/*.json
    st.subheader("Live Grounded Government Service Coverage")
    kb_services = snapshot["knowledge_base"]["services"]
    if kb_services:
        rows = [
            {
                "Service (EN)": s["name_en"],
                "Service (BN)": s["name_bn"],
                "Authority": s["authority"],
                "Official Portal": s["official_url"],
                "Hotline": s["hotline"],
                "Indexed Chunks": s["chunks"],
            }
            for s in kb_services
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)


def _render_tech_docs(cfg: dict, snapshot: dict):
    tech_cfg = cfg.get("tech_docs", {})
    st.subheader("1. System Architecture Diagram")
    st.caption(tech_cfg.get("architecture_notes", ""))
    st.markdown(f'<div class="diagram-frame">{ARCH_SVG}</div>', unsafe_allow_html=True)

    with st.expander("View Mermaid Architecture Source"):
        st.code(
            """flowchart TD
    UI["Streamlit Portal (app.py + pages/docs.py)"] --> Dalal["DalalDetector (ACC 106 Guardrail)"]
    UI --> RAG["RAGEngine (Gemini 3.5s + Deterministic Fallback)"]
    UI --> Vision["DocumentVisionChecker (Gemini Vision + Heuristics)"]
    UI --> DocsMgr["DocsManager + TelemetryTracker (/docs Hub)"]
    RAG --> Vector["HybridVectorStore (BM25 + Banglish Stemmer)"]
    Vector --> Gazettes["data/*.json Official Gazettes"]
    DocsMgr --> Config["config/docs_config.json"]
    UI --> History["scratch/chat_history.json & telemetry.json"]""",
            language="mermaid",
        )

    st.subheader("2. End-to-End Request & Anti-Corruption Data-Flow")
    st.markdown(f'<div class="diagram-frame">{DATA_FLOW_SVG}</div>', unsafe_allow_html=True)

    c_api, c_stack = st.columns([1.15, 0.85], gap="large")
    with c_api:
        st.subheader("3. APIs & Internal Service Interfaces")
        st.dataframe(snapshot["apis"], use_container_width=True, hide_index=True)

        st.markdown("**Core Endpoint Contracts:**")
        st.code(
            """# 1. Grounded Civic Query
RAGEngine.query(user_query: str, top_k: int = 3)
  -> {answer: str, dalal_alert: dict|None, sources: list[str], mode: str}

# 2. Anti-Corruption Fee & Broker Scanner
DalalDetector.scan_query(query: str)
  -> {flagged: bool, difference_amount: int, service: str, emergency_hotline: str} | None

# 3. Multimodal Document Pre-Flight Audit
DocumentVisionChecker.inspect_document(image_path: str, doc_type: str, expected_name: str|None)
  -> {status: str, mode: str, report_bn: str, resolution: str, is_low_res: bool}

# 4. /docs Access Gate & Live Snapshot
DocsManager.evaluate_access(now: datetime|None) -> {allowed: bool, mode: str, window_label: str}
collect_live_system_snapshot(...) -> {kpis, knowledge_base, features, apis, tech_stack, events}""",
            language="python",
        )

    with c_stack:
        st.subheader("4. Verified Tech Stack (Live Runtime)")
        st.dataframe(snapshot["tech_stack"], use_container_width=True, hide_index=True)

        st.subheader("5. Security & Automated Tests")
        st.info(tech_cfg.get("security_notes", ""))
        test_info = snapshot["tests"]
        st.markdown(
            f"**Automated Suite:** `{test_info['test_file']}` — **{test_info['test_count']} test cases** detected."
        )
        if test_info["test_names"]:
            st.code("\n".join(test_info["test_names"]), language="text")

    st.divider()
    st.subheader("6. Model Context Protocol (MCP) Server & Client Inventory")
    mcp_inv = snapshot.get("mcp_inventory", {})
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    m_col1.metric("MCP Server", mcp_inv.get("server_name", "nagorik-ai"))
    m_col2.metric("MCP Tools", mcp_inv.get("tools_count", 0))
    m_col3.metric(
        "Resources + Templates",
        mcp_inv.get("resources_count", 0) + mcp_inv.get("resource_templates_count", 0),
    )
    m_col4.metric("MCP Prompts", mcp_inv.get("prompts_count", 0))

    mcp_table = [
        {
            "Component": "NagorikAI MCP Server",
            "Module": mcp_inv.get("entrypoint", "src/mcp_server.py"),
            "Transports": ", ".join(mcp_inv.get("transports", [])),
            "Endpoints": f"{mcp_inv.get('tools_count', 0)} tools, {mcp_inv.get('resources_count', 0)} resources, {mcp_inv.get('resource_templates_count', 0)} template, {mcp_inv.get('prompts_count', 0)} prompts",
            "Reuse": "Drop-in .mcp.json for Claude, Cursor, Antigravity & external agents",
        },
        {
            "Component": "NagorikAI MCP Client Bridge",
            "Module": mcp_inv.get("client_bridge", "src/mcp_client.py"),
            "Transports": "stdio (JSON-RPC 2.0)",
            "Endpoints": "initialize, list_tools, call_tool, read_resource",
            "Reuse": "Reusable Python ClientSession wrapper for automated verification",
        },
    ]
    st.dataframe(mcp_table, use_container_width=True, hide_index=True)

    c_mcp1, c_mcp2 = st.columns(2, gap="medium")
    with c_mcp1:
        st.markdown("**Exposed MCP Endpoints:**")
        st.code(
            "Tools: " + ", ".join(mcp_inv.get("tools", [])) + "\n"
            + "Resources: " + ", ".join(mcp_inv.get("resources", [])) + "\n"
            + "Templates: " + ", ".join(mcp_inv.get("resource_templates", [])) + "\n"
            + "Prompts: " + ", ".join(mcp_inv.get("prompts", [])),
            language="text",
        )
    with c_mcp2:
        st.markdown("**Client Config (`.mcp.json`):**")
        st.code(
            '{\n  "mcpServers": {\n    "nagorik-ai": {\n      "command": "python3",\n      "args": ["src/mcp_server.py", "--transport", "stdio"]\n    }\n  }\n}',
            language="json",
        )

    if st.button("Run Live MCP Handshake & Tool Probe (stdio)", type="primary", key="btn_mcp_probe"):
        with st.spinner("Running live JSON-RPC 2.0 MCP handshake & tool call..."):
            try:
                bridge = MCPClientBridge()
                handshake = bridge.inspect_server_sync()
                tool_res = bridge.call_tool_sync(
                    "scan_dalal_extortion",
                    {"query": "পাসপোর্টের জন্য দালাল ৮০০০ টাকা চাচ্ছে"},
                )
                st.success(
                    f"MCP Connected ({handshake['protocol_version']}) via {handshake['transport']} in {handshake['latency_ms']} ms — {handshake['total_endpoints']} endpoints verified."
                )
                st.json({"handshake": handshake, "sample_tool_call": tool_res})
            except Exception as exc:
                st.error(f"MCP probe failed: {exc}")


def _render_live_dashboard(snapshot: dict):
    top_c1, top_c2 = st.columns([0.8, 0.2], vertical_alignment="center")
    with top_c1:
        st.subheader("Live System Dashboard (Real-Time App Telemetry)")
        st.caption(f"Directly reflects live activity across app.py, data/*.json, and /docs • Captured {snapshot['captured_at']}")
    with top_c2:
        if st.button("↻ Refresh Live Data", use_container_width=True, key="btn_refresh_live"):
            st.rerun()

    k = snapshot["kpis"]
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Sessions", k["sessions"])
    m2.metric("Queries", k["queries"])
    m3.metric("Dalal Alerts", k["dalal_alerts"])
    m4.metric("Savings Protected", f"{k['savings_bdt']:,} ৳")
    m5.metric("Vision Audits", k["vision_audits"])

    st.markdown("#### Live Feature Adoption & Registry")
    st.dataframe(snapshot["features"], use_container_width=True, hide_index=True)

    col_kb, col_api = st.columns(2, gap="large")
    with col_kb:
        st.markdown("#### Live Knowledge Base Files (`data/*.json`)")
        kb_rows = [
            {
                "File": s["file"],
                "Service": s["name_en"],
                "Doc Groups": s["doc_groups"],
                "Steps": s["steps_count"],
                "Chunks": s["chunks"],
                "Modified": s["updated_at"],
            }
            for s in snapshot["knowledge_base"]["services"]
        ]
        st.dataframe(kb_rows, use_container_width=True, hide_index=True)

    with col_api:
        st.markdown("#### Response Engine Modes & API Health")
        modes = snapshot["history_stats"].get("modes", {})
        if modes:
            mode_rows = [{"Engine Mode": m, "Responses": cnt} for m, cnt in modes.items()]
            st.dataframe(mode_rows, use_container_width=True, hide_index=True)
        else:
            st.info("No saved chat responses recorded yet. Submit a query in NagorikAI to see live mode breakdown.")

    st.markdown("#### Recent Live Event Stream (Zero-PII)")
    events = snapshot["events"]
    if events:
        event_rows = [
            {
                "Timestamp": e.get("timestamp", ""),
                "Event": e.get("event_type", ""),
                "Module": e.get("module", ""),
                "Details": ", ".join(f"{mk}={mv}" for mk, mv in (e.get("metadata") or {}).items()) or "—",
            }
            for e in events[:25]
        ]
        st.dataframe(event_rows, use_container_width=True, hide_index=True)
    else:
        st.info("No runtime events logged yet. Interact with the main app or admin panel to stream live events here.")


def _render_team_section(cfg: dict):
    st.subheader("Project Team")
    st.caption("Consistent, auto-resized member profiles managed from the /docs Admin Panel.")
    team = cfg.get("team", [])
    if not team:
        st.info("No team members listed yet. Add team members via Admin Panel.")
        return

    for idx in range(0, len(team), 3):
        cols = st.columns(3, gap="medium")
        for offset in range(3):
            if idx + offset >= len(team):
                continue
            m = team[idx + offset]
            avatar_uri = m.get("avatar_uri", "")
            img_tag = f'<img src="{avatar_uri}" class="team-avatar" alt="{_esc(m.get("name", ""))}"/>' if avatar_uri else ""
            email = m.get("email", "")
            email_html = f'<a href="mailto:{_esc(email)}">{_esc(email)}</a>' if email else "—"
            with cols[offset]:
                st.markdown(f"""
                <div class="team-card">
                    {img_tag}
                    <div class="team-name">{_esc(m.get('name', ''))}</div>
                    <div class="team-role">{_esc(m.get('role', ''))}</div>
                    <div class="team-email">{email_html}</div>
                    <div class="team-bio">{_esc(m.get('bio', ''))}</div>
                </div>
                """, unsafe_allow_html=True)


def _render_admin_panel(cfg: dict):
    st.subheader("/docs Admin Control Panel")

    if not st.session_state.docs_admin_unlocked:
        st.info("Enter the administrator passcode to edit Documentation sections or change /docs visibility & scheduling.")
        with st.form("admin_login_form"):
            pwd = st.text_input("Administrator Passcode", type="password")
            submitted = st.form_submit_button("Sign In to Admin Panel", type="primary")
            if submitted:
                expected = DocsManager.get_admin_password(getattr(st, "secrets", None))
                if pwd == expected:
                    st.session_state.docs_admin_unlocked = True
                    st.rerun()
                else:
                    st.error("Incorrect administrator passcode.")
        return

    a_hdr1, a_hdr2 = st.columns([0.8, 0.2], vertical_alignment="center")
    with a_hdr1:
        st.success("Administrator mode active. All saved changes reflect immediately across /docs.")
    with a_hdr2:
        if st.button("Lock Admin", use_container_width=True, key="btn_admin_logout"):
            st.session_state.docs_admin_unlocked = False
            st.rerun()

    tab_vis, tab_pitch, tab_tech = st.tabs([
        "Visibility & Scheduling",
        "Edit Documentation",
        "Tech Docs Notes",
    ])

    # 1. Visibility & Scheduling
    with tab_vis:
        ac = cfg.get("access_control", {})
        current_mode = ac.get("mode", "ON")
        mode_options = ["ON", "OFF", "SCHEDULED"]
        mode_idx = mode_options.index(current_mode) if current_mode in mode_options else 0

        selected_mode = st.radio(
            "Documentation Access Mode",
            mode_options,
            index=mode_idx,
            horizontal=True,
            help="ON = publicly accessible | OFF = inaccessible to public | SCHEDULED = accessible only inside Asia/Dhaka date/time window.",
        )

        start_dt = DocsManager._parse_dt(ac.get("start_at", "")) or datetime.now(DHAKA_TZ)
        end_dt = DocsManager._parse_dt(ac.get("end_at", "")) or datetime.now(DHAKA_TZ)

        c_d1, c_t1, c_d2, c_t2 = st.columns(4)
        s_date = c_d1.date_input("Start Date (BST)", value=start_dt.date(), key="ac_s_date")
        s_time = c_t1.time_input("Start Time (BST)", value=start_dt.time().replace(second=0, microsecond=0), key="ac_s_time")
        e_date = c_d2.date_input("End Date (BST)", value=end_dt.date(), key="ac_e_date")
        e_time = c_t2.time_input("End Time (BST)", value=end_dt.time().replace(second=0, microsecond=0), key="ac_e_time")

        r_title = st.text_input("Restricted Screen Title", value=ac.get("restricted_title", "Documentation Access Restricted"))
        r_msg = st.text_area("Restricted Screen Message", value=ac.get("restricted_message", ""), height=90)

        if st.button("Save Visibility & Schedule", type="primary", key="btn_save_access"):
            start_iso = datetime.combine(s_date, s_time).strftime("%Y-%m-%dT%H:%M")
            end_iso = datetime.combine(e_date, e_time).strftime("%Y-%m-%dT%H:%M")
            if selected_mode == "SCHEDULED" and datetime.combine(s_date, s_time) > datetime.combine(e_date, e_time):
                st.error("End date/time must be after Start date/time.")
            else:
                docs_mgr.update_access_control(selected_mode, start_iso, end_iso, r_title, r_msg)
                tracker.record_event("docs_config_updated", module="admin", metadata={"section": "access_control", "mode": selected_mode})
                st.success(f"Access control updated to {selected_mode}.")
                st.rerun()

    # 2. Edit Pitch Deck
    with tab_pitch:
        hero = cfg.get("pitch_deck", {}).get("hero", {})
        with st.form("edit_hero_form"):
            st.markdown("#### Hero & Elevator Pitch")
            h_name = st.text_input("Project Name", value=hero.get("project_name", ""))
            h_tag = st.text_input("Tagline", value=hero.get("tagline", ""))
            c_h1, c_h2 = st.columns(2)
            h_badge = c_h1.text_input("Event / Cohort Badge", value=hero.get("event_badge", ""))
            h_track = c_h2.text_input("Track", value=hero.get("track", ""))
            h_pitch = st.text_area("Elevator Pitch", value=hero.get("elevator_pitch", ""), height=95)
            c_u1, c_u2 = st.columns(2)
            h_live = c_u1.text_input("Live App URL", value=hero.get("live_url", ""))
            h_repo = c_u2.text_input("GitHub Repo URL", value=hero.get("repo_url", ""))
            if st.form_submit_button("Save Hero Section", type="primary"):
                docs_mgr.update_hero({
                    "project_name": h_name,
                    "tagline": h_tag,
                    "event_badge": h_badge,
                    "track": h_track,
                    "elevator_pitch": h_pitch,
                    "live_url": h_live,
                    "repo_url": h_repo,
                })
                tracker.record_event("docs_config_updated", module="admin", metadata={"section": "pitch_hero"})
                st.success("Hero updated.")
                st.rerun()

        st.markdown("#### Documentation Sections")
        for sec in cfg.get("pitch_deck", {}).get("sections", []):
            sid = sec["id"]
            with st.expander(f"{sec.get('number', '')} — {sec.get('title', '')}"):
                with st.form(f"edit_sec_{sid}"):
                    sc1, sc2 = st.columns([0.2, 0.8])
                    s_num = sc1.text_input("Number", value=sec.get("number", ""), key=f"num_{sid}")
                    s_title = sc2.text_input("Section Title", value=sec.get("title", ""), key=f"title_{sid}")
                    s_sub = st.text_input("Subtitle", value=sec.get("subtitle", ""), key=f"sub_{sid}")
                    s_sum = st.text_area("Summary", value=sec.get("summary", ""), height=80, key=f"sum_{sid}")
                    s_bul = st.text_area(
                        "Bullet Points (one per line)",
                        value="\n".join(sec.get("bullets", [])),
                        height=100,
                        key=f"bul_{sid}",
                    )
                    s_met = st.text_input("Highlight Metric Badge", value=sec.get("highlight_metric", ""), key=f"met_{sid}")
                    bc1, bc2 = st.columns([0.75, 0.25])
                    save_sec = bc1.form_submit_button("Save Section", type="primary")
                    del_sec = bc2.form_submit_button("Delete Section")
                    if save_sec:
                        docs_mgr.update_pitch_section(
                            sid, s_num, s_title, s_sub, s_sum, s_bul.splitlines(), s_met
                        )
                        tracker.record_event("docs_config_updated", module="admin", metadata={"section": sid})
                        st.success("Section saved.")
                        st.rerun()
                    if del_sec:
                        docs_mgr.delete_pitch_section(sid)
                        tracker.record_event("docs_config_updated", module="admin", metadata={"deleted_section": sid})
                        st.rerun()

        with st.expander("+ Add New Documentation Section"):
            with st.form("add_pitch_sec_form"):
                nt = st.text_input("New Section Title")
                ns = st.text_input("Subtitle")
                nsum = st.text_area("Summary", height=80)
                nbul = st.text_area("Bullet Points (one per line)", height=90)
                nmet = st.text_input("Highlight Metric Badge")
                if st.form_submit_button("Add Section", type="primary"):
                    if not nt.strip():
                        st.error("Title is required.")
                    else:
                        docs_mgr.add_pitch_section(nt, ns, nsum, nbul.splitlines(), nmet)
                        tracker.record_event("docs_config_updated", module="admin", metadata={"added_section": nt})
                        st.success("New Documentation section added.")
                        st.rerun()

    # 3. Tech Docs Settings
    with tab_tech:
        td = cfg.get("tech_docs", {})
        with st.form("edit_tech_form"):
            arch_n = st.text_area("Architecture Overview Note", value=td.get("architecture_notes", ""), height=90)
            sec_n = st.text_area("Security & Privacy Policy Note", value=td.get("security_notes", ""), height=90)
            if st.form_submit_button("Save Technical Notes", type="primary"):
                docs_mgr.update_tech_docs(arch_n, sec_n)
                tracker.record_event("docs_config_updated", module="admin", metadata={"section": "tech_docs"})
                st.success("Technical notes saved.")
                st.rerun()


# ==============================================================================
# MAIN PAGE ROUTING
# ==============================================================================
cfg = docs_mgr.load()
access = docs_mgr.evaluate_access()
snapshot = collect_live_system_snapshot(
    base_dir=_BASE_DIR,
    telemetry_path=TELEMETRY_PATH,
    history_path=HISTORY_PATH,
    data_dir=DATA_DIR,
    gemini_key=GEMINI_KEY,
)

_render_topbar(access, snapshot)

if not access["allowed"] and not st.session_state.docs_admin_unlocked:
    _render_locked_screen(access)
    st.stop()

if not access["allowed"] and st.session_state.docs_admin_unlocked:
    st.warning(
        f"Admin Preview Mode — Public access is currently blocked ({access['mode']}: {access['window_label']})."
    )

NAV_TABS = [
    "Documentation",
    "Technical Docs",
    "Live Dashboard",
    "Admin Panel",
]
if st.session_state.docs_active_tab not in NAV_TABS:
    st.session_state.docs_active_tab = NAV_TABS[0]

chosen_tab = st.radio(
    "Documentation Navigation",
    NAV_TABS,
    horizontal=True,
    label_visibility="collapsed",
    key="docs_active_tab",
)

if chosen_tab == "Documentation":
    _render_pitch_deck(cfg, snapshot)
elif chosen_tab == "Technical Docs":
    _render_tech_docs(cfg, snapshot)
elif chosen_tab == "Live Dashboard":
    _render_live_dashboard(snapshot)
else:
    _render_admin_panel(cfg)
