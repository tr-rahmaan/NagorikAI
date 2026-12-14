"""
NagorikAI (নাগরিক সেবা ও তথ্য সহায়িকা)
Production-ready, formal Public Service AI Assistant grounded exclusively in
verified Government of Bangladesh portals (NID, e-Passport, Land Mutation).
"""

import base64
import os
import sys
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.history_manager import ChatHistoryManager, DEFAULT_CHAT_TITLE
from src.rag_engine import RAGEngine
from src.speech_utils import text_to_bangla_speech
from src.telemetry import TelemetryTracker
from src.vision_checker import DocumentVisionChecker

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(_BASE_DIR, "assets", "nagorik_logo.png")
MAIN_LOGO_PATH = os.path.join(_BASE_DIR, "assets", "nagorik_main_logo.png")
DATA_DIR = os.path.join(_BASE_DIR, "data")
HISTORY_PATH = os.path.join(_BASE_DIR, "scratch", "chat_history.json")
TELEMETRY_PATH = os.path.join(_BASE_DIR, "scratch", "telemetry.json")

st.set_page_config(
    page_title="NagorikAI | নাগরিক সেবা ও তথ্য সহায়িকা",
    page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else "🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _get_image_data_uri(path: str) -> str:
    """Returns base64 data URI for an asset image if present."""
    if os.path.exists(path):
        try:
            with open(path, "rb") as f:
                encoded = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image/png;base64,{encoded}"
        except Exception:
            pass
    return ""


LOGO_URI = _get_image_data_uri(LOGO_PATH)
MAIN_LOGO_URI = _get_image_data_uri(MAIN_LOGO_PATH)

st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Bengali:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Bengali:wght@400;500;600;700&display=swap');

    :root {
        --font-bangla-formal: 'Noto Sans Bengali', 'Kohinoor Bangla', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }

    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stSidebar"],
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] h4,
    [data-testid="stChatMessage"],
    [data-testid="stChatInput"] textarea,
    [data-testid="stMetricValue"],
    [data-testid="stMetricLabel"],
    button, input, textarea, select, label, p, h1, h2, h3, h4,
    .front-shell, .how-panel, .scope-strip, .formal-topbar,
    .chat-empty-state, .formal-alert-card, .citation-row,
    .legal-footnote, .sb-brand, .active-hist-pill {
        font-family: var(--font-bangla-formal) !important;
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
        text-rendering: optimizeLegibility;
    }

    /* Preserve Material icon fonts for Streamlit UI controls */
    [data-testid="stIconMaterial"],
    .material-symbols-rounded,
    .material-icons {
        font-family: 'Material Symbols Rounded', 'Material Icons' !important;
    }

    /* Preserve monospace font strictly for code/IDs/hotlines */
    code, pre, kbd {
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace !important;
    }

    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li {
        line-height: 1.75 !important;
        font-size: 0.96rem;
    }

    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] h4 {
        line-height: 1.35 !important;
        letter-spacing: -0.01em;
    }

    .stApp, .main, section.main, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background-color: #ffffff !important;
        color: #0f172a;
    }

    .block-container {
        padding-top: 3.6rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 980px !important;
    }

    /* Hide non-essential Streamlit chrome */
    footer, [data-testid="stDeployButton"], [data-testid="stAppDeployButton"], .stDeployButton {
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background: rgba(255, 255, 255, 0.94) !important;
        backdrop-filter: blur(8px);
        border-bottom: 1px solid #f1f5f9;
        height: 3rem !important;
    }

    /* Sidebar — ChatGPT / Gemini style formal navigation */
    [data-testid="stSidebar"], [data-testid="stSidebarContent"] {
        background-color: #f8fafc !important;
        border-right: 1px solid #e2e8f0 !important;
    }
    [data-testid="stSidebar"] .block-container,
    [data-testid="stSidebarUserContent"] {
        padding-top: 1.2rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
    }

    .sb-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 4px 4px 12px 4px;
        border-bottom: 1px solid #e2e8f0;
        margin-bottom: 14px;
    }
    .sb-brand img {
        width: 36px;
        height: 36px;
        border-radius: 6px;
        object-fit: contain;
    }
    .sb-brand-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.2;
    }
    .sb-brand-sub {
        font-size: 0.82rem;
        color: #475569;
        font-weight: 500;
        line-height: 1.4;
    }

    .sb-section-label {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748b;
        margin: 14px 4px 6px 4px;
        line-height: 1.4;
    }

    .sb-date-group {
        font-size: 0.8rem;
        font-weight: 600;
        color: #64748b;
        margin: 10px 4px 4px 4px;
        line-height: 1.4;
    }

    [data-testid="stSidebar"] .stButton > button {
        border-radius: 7px !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
        line-height: 1.5 !important;
        padding: 0.48rem 0.75rem !important;
        text-align: left !important;
        justify-content: flex-start !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        transition: background-color 0.15s ease !important;
        box-shadow: none !important;
    }
    [data-testid="stSidebar"] .stButton > button p {
        font-size: 0.9rem !important;
        line-height: 1.5 !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }
    [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
        background-color: transparent !important;
        border: 1px solid transparent !important;
        color: #1e293b !important;
    }
    [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
        background-color: #e2e8f0 !important;
        color: #0f172a !important;
    }
    [data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background-color: #006a4e !important;
        border: 1px solid #006a4e !important;
        color: #ffffff !important;
        font-weight: 600 !important;
    }
    [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
        background-color: #00553e !important;
    }
    [data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {
        border-radius: 7px !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        padding: 0.48rem 0.75rem !important;
        color: #006a4e !important;
        background-color: #ecfdf5 !important;
        border: 1px solid #a7f3d0 !important;
        margin-top: 4px !important;
    }
    [data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover {
        background-color: #d1fae5 !important;
    }

    .active-hist-pill {
        background: #ecfdf5;
        border: 1px solid #a7f3d0;
        border-left: 3px solid #006a4e;
        border-radius: 7px;
        padding: 7px 10px;
        font-size: 0.88rem;
        font-weight: 600;
        color: #064e3b;
        line-height: 1.5;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        margin-bottom: 2px;
    }

    /* Simple, Minimal, Very Formal Front Page */
    .front-shell {
        max-width: 760px;
        margin: 0.75rem auto 0 auto;
        text-align: center;
    }
    .front-logo {
        width: 330px;
        max-width: 85%;
        height: auto;
        object-fit: contain;
        display: block;
        margin: 4px auto 18px auto;
    }
    .front-kicker {
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: #006a4e;
        margin-bottom: 8px;
        line-height: 1.5;
    }
    .front-title {
        font-size: 2.35rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0 0 12px 0;
        letter-spacing: -0.02em;
        line-height: 1.25;
    }
    .front-lead {
        font-size: 1.06rem;
        color: #334155;
        line-height: 1.75;
        max-width: 660px;
        margin: 0 auto 28px auto;
    }

    .how-panel {
        max-width: 800px;
        margin: 0 auto 22px auto;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        background: #ffffff;
        overflow: hidden;
    }
    .how-panel-head {
        background: #f8fafc;
        border-bottom: 1px solid #e2e8f0;
        padding: 12px 22px;
        font-size: 0.88rem;
        font-weight: 700;
        color: #334155;
        text-align: left;
        line-height: 1.5;
    }
    .how-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
    }
    .how-col {
        padding: 20px 20px 22px 20px;
        text-align: left;
        border-right: 1px solid #e2e8f0;
    }
    .how-col:last-child {
        border-right: none;
    }
    .how-num {
        font-size: 0.85rem;
        font-weight: 700;
        color: #006a4e;
        margin-bottom: 6px;
        line-height: 1.5;
    }
    .how-title {
        font-size: 1.04rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 6px;
        line-height: 1.45;
    }
    .how-desc {
        font-size: 0.92rem;
        color: #475569;
        line-height: 1.7;
    }
    @media (max-width: 768px) {
        .how-grid {
            grid-template-columns: 1fr;
        }
        .how-col {
            border-right: none;
            border-bottom: 1px solid #e2e8f0;
        }
        .how-col:last-child {
            border-bottom: none;
        }
    }

    .scope-strip {
        max-width: 800px;
        margin: 0 auto 26px auto;
        padding: 13px 20px;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        font-size: 0.92rem;
        color: #334155;
        text-align: center;
        line-height: 1.7;
    }
    .scope-strip strong {
        color: #0f172a;
    }

    /* Slim Workspace Top Bar */
    .formal-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        padding: 12px 4px 14px 4px;
        background: #ffffff;
        border-bottom: 1px solid #e2e8f0;
        margin-bottom: 22px;
    }
    .formal-topbar-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.45;
    }
    .formal-topbar-sub {
        font-size: 0.84rem;
        color: #64748b;
        line-height: 1.45;
    }
    .formal-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        background: #f8fafc;
        border: 1px solid #cbd5e1;
        color: #0f172a;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.84rem;
        font-weight: 600;
        line-height: 1.4;
    }
    .status-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #006a4e;
        display: inline-block;
    }

    /* Empty Chat State */
    .chat-empty-state {
        text-align: center;
        padding: 24px 16px 22px 16px;
        max-width: 680px;
        margin: 0 auto;
    }
    .chat-empty-title {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0f172a;
        margin-top: 12px;
        margin-bottom: 8px;
        line-height: 1.4;
    }
    .chat-empty-sub {
        font-size: 1rem;
        color: #475569;
        line-height: 1.75;
    }

    /* Formal Middlemen / Fraud Warning Alert */
    .formal-alert-card {
        background: #fef2f2;
        border: 1px solid #fecaca;
        border-left: 4px solid #b91c1c;
        padding: 15px 18px;
        border-radius: 8px;
        margin: 6px 0 14px 0;
    }
    .formal-alert-title {
        color: #991b1b;
        font-size: 0.96rem;
        font-weight: 700;
        margin-bottom: 5px;
        line-height: 1.5;
    }
    .formal-alert-body {
        font-size: 0.94rem;
        color: #334155;
        line-height: 1.7;
        margin-bottom: 10px;
    }
    .formal-alert-footer {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
        border-top: 1px dashed #fca5a5;
        padding-top: 8px;
        font-size: 0.86rem;
        line-height: 1.5;
    }
    .savings-pill {
        background: #ecfdf5;
        border: 1px solid #a7f3d0;
        color: #065f46;
        padding: 3px 10px;
        border-radius: 4px;
        font-weight: 700;
    }
    .hotline-pill {
        color: #991b1b;
        font-weight: 700;
    }

    /* Citations Bar */
    .citation-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-top: 12px;
        padding-top: 10px;
        border-top: 1px solid #f1f5f9;
        font-size: 0.85rem;
        color: #64748b;
        line-height: 1.5;
    }
    .source-chip {
        background: #f8fafc;
        border: 1px solid #cbd5e1;
        color: #0f172a !important;
        padding: 3px 10px;
        border-radius: 4px;
        text-decoration: none;
        font-weight: 500;
    }
    .source-chip:hover {
        border-color: #006a4e;
        color: #006a4e !important;
    }

    /* Main Area Buttons ONLY (does not affect Sidebar) */
    [data-testid="stMain"] .stButton > button[kind="primary"] {
        background-color: #006a4e !important;
        border: 1px solid #006a4e !important;
        color: #ffffff !important;
        border-radius: 8px !important;
        font-size: 0.98rem !important;
        font-weight: 600 !important;
        line-height: 1.5 !important;
        padding: 0.65rem 1.3rem !important;
    }
    [data-testid="stMain"] .stButton > button[kind="primary"]:hover {
        background-color: #00553e !important;
    }
    [data-testid="stMain"] .stButton > button[kind="secondary"] {
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        color: #1e293b !important;
        border-radius: 8px !important;
        font-size: 0.94rem !important;
        font-weight: 500 !important;
        line-height: 1.55 !important;
        padding: 0.65rem 1rem !important;
        text-align: left !important;
    }
    [data-testid="stMain"] .stButton > button[kind="secondary"]:hover {
        border-color: #006a4e !important;
        background-color: #f8fafc !important;
    }
    [data-testid="stMain"] .stButton > button p {
        font-size: 0.94rem !important;
        line-height: 1.55 !important;
    }

    [data-testid="stChatMessage"] {
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 12px;
        background-color: #ffffff;
    }

    [data-testid="stChatInput"] textarea {
        font-size: 0.98rem !important;
        line-height: 1.6 !important;
    }

    .legal-footnote {
        text-align: center;
        color: #64748b;
        font-size: 0.85rem;
        margin-top: 18px;
        line-height: 1.65;
    }
</style>
""", unsafe_allow_html=True)

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyDQzW0tny_EjMP-abBEYfqg445xhx-bDzw")
try:
    if hasattr(st, "secrets") and "GEMINI_API_KEY" in st.secrets:
        GEMINI_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass


@st.cache_resource
def get_rag_engine():
    """Initializes the grounded RAG engine only after the user enters the workspace."""
    return RAGEngine(data_dir=DATA_DIR, api_key=GEMINI_KEY)


@st.cache_resource
def get_history_manager():
    """Returns persistent ChatGPT/Gemini-style conversation history manager."""
    return ChatHistoryManager(HISTORY_PATH)


@st.cache_resource
def get_telemetry_tracker():
    """Returns live zero-PII telemetry tracker synced with /docs."""
    return TelemetryTracker(TELEMETRY_PATH)


history_mgr = get_history_manager()
telemetry = get_telemetry_tracker()

if "session_telemetry_logged" not in st.session_state:
    telemetry.record_event("session_started", module="app")
    st.session_state.session_telemetry_logged = True

if "app_started" not in st.session_state:
    st.session_state.app_started = False
if "active_view" not in st.session_state:
    st.session_state.active_view = "chat"
if "active_conv_id" not in st.session_state:
    existing = history_mgr.list_conversations()
    st.session_state.active_conv_id = existing[0]["id"] if existing else None
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None
if "enable_voice" not in st.session_state:
    st.session_state.enable_voice = False


def _ensure_active_conversation() -> str:
    """Ensures an active conversation ID exists in storage."""
    cid = st.session_state.active_conv_id
    if cid and history_mgr.get_conversation(cid):
        return cid
    new_conv = history_mgr.create_conversation()
    st.session_state.active_conv_id = new_conv["id"]
    return new_conv["id"]


def _start_new_chat():
    """Creates a fresh chat thread or reuses the current empty thread."""
    current = history_mgr.get_conversation(st.session_state.active_conv_id)
    if current and not current.get("messages"):
        st.session_state.app_started = True
        st.session_state.active_view = "chat"
        st.session_state.pending_prompt = None
        return

    new_conv = history_mgr.create_conversation()
    st.session_state.active_conv_id = new_conv["id"]
    st.session_state.app_started = True
    st.session_state.active_view = "chat"
    st.session_state.pending_prompt = None


# ==============================================================================
# SIDEBAR: ChatGPT & Gemini Style History + Institutional Navigation
# ==============================================================================
with st.sidebar:
    logo_img_tag = f'<img src="{LOGO_URI}" alt="NagorikAI"/>' if LOGO_URI else ""
    st.markdown(f"""
    <div class="sb-brand">
        {logo_img_tag}
        <div>
            <div class="sb-brand-title">NagorikAI</div>
            <div class="sb-brand-sub">জাতীয় নাগরিক সেবা সহায়িকা</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("+ নতুন কথোপকথন", type="primary", use_container_width=True, key="btn_new_chat"):
        _start_new_chat()
        st.rerun()

    st.markdown('<div class="sb-section-label">কথোপকথনের ইতিহাস (History)</div>', unsafe_allow_html=True)
    grouped_convs = history_mgr.get_grouped_conversations(include_empty=False)

    if not grouped_convs:
        st.caption("এখনো কোনো কথোপকথন সংরক্ষিত নেই।")
    else:
        for group_label, items in grouped_convs:
            st.markdown(f'<div class="sb-date-group">{group_label}</div>', unsafe_allow_html=True)
            for conv in items[:15]:
                cid = conv["id"]
                title = conv.get("title") or DEFAULT_CHAT_TITLE
                is_active = (
                    st.session_state.app_started
                    and st.session_state.active_view == "chat"
                    and st.session_state.active_conv_id == cid
                )
                c_title, c_del = st.columns([0.82, 0.18], gap="small")
                with c_title:
                    if is_active:
                        st.markdown(f'<div class="active-hist-pill" title="{title}">{title}</div>', unsafe_allow_html=True)
                    else:
                        if st.button(title, key=f"hist_{cid}", use_container_width=True):
                            st.session_state.active_conv_id = cid
                            st.session_state.app_started = True
                            st.session_state.active_view = "chat"
                            st.session_state.pending_prompt = None
                            st.rerun()
                with c_del:
                    if st.button("×", key=f"del_{cid}", help="কথোপকথন মুছুন", use_container_width=True):
                        history_mgr.delete_conversation(cid)
                        if st.session_state.active_conv_id == cid:
                            remaining = history_mgr.list_conversations()
                            st.session_state.active_conv_id = remaining[0]["id"] if remaining else None
                        st.rerun()

    st.markdown("---")
    st.markdown('<div class="sb-section-label">সেবা মডিউল (Modules)</div>', unsafe_allow_html=True)

    nav_items = [
        ("chat", "সরকারি তথ্য সহায়িকা"),
        ("fees", "সরকারি ফি ও নথিপত্র"),
        ("vision", "নথি প্রাক-যাচাইকরণ"),
        ("directory", "পোর্টাল ও হটলাইন"),
    ]
    for view_key, view_label in nav_items:
        is_selected = st.session_state.app_started and st.session_state.active_view == view_key
        if st.button(
            view_label,
            key=f"nav_{view_key}",
            type="primary" if is_selected else "secondary",
            use_container_width=True,
        ):
            st.session_state.app_started = True
            st.session_state.active_view = view_key
            st.rerun()

    if st.button(
        "কার্যপদ্ধতি নির্দেশিকা",
        key="nav_how_it_works",
        type="primary" if not st.session_state.app_started else "secondary",
        use_container_width=True,
    ):
        st.session_state.app_started = False
        st.rerun()

    st.page_link(
        "pages/docs.py",
        label="ডকুমেন্টেশন ও পিচ ডেক (/docs)",
        use_container_width=True,
    )

    st.markdown("---")
    st.session_state.enable_voice = st.checkbox(
        "বাংলা অডিও পাঠ (Voice TTS)",
        value=st.session_state.enable_voice,
    )

    if grouped_convs:
        if st.button("সকল ইতিহাস মুছুন", use_container_width=True, key="btn_clear_all"):
            history_mgr.clear_all()
            st.session_state.active_conv_id = None
            st.session_state.pending_prompt = None
            st.rerun()

    st.markdown("""
    <div style="margin-top:10px; padding:10px 12px; background:#ffffff; border:1px solid #e2e8f0; border-radius:6px; font-size:0.82rem; color:#475569; line-height:1.65;">
        <strong style="color:#0f172a;">জরুরি সরকারি হটলাইন</strong><br/>
        NID: <code>১০৫</code> &bull; পাসপোর্ট: <code>১৬৪৪৫</code><br/>
        ভূমি: <code>১৬১২২</code> &bull; দুদক: <code>১০৬</code>
    </div>
    """, unsafe_allow_html=True)


# ==============================================================================
# FRONT PAGE: SIMPLE, FORMAL "HOW IT WORKS" SCREEN BEFORE STARTING THE LLM
# ==============================================================================
def render_how_it_works_screen():
    if MAIN_LOGO_URI:
        brand_block = f'<img src="{MAIN_LOGO_URI}" class="front-logo" alt="NagorikAI - Citizen information assistant"/>'
    elif LOGO_URI:
        brand_block = f'<img src="{LOGO_URI}" style="width:56px;height:56px;object-fit:contain;margin-bottom:12px;" alt="NagorikAI"/><h1 class="front-title">NagorikAI</h1>'
    else:
        brand_block = '<h1 class="front-title">NagorikAI</h1>'

    st.markdown(f"""
    <div class="front-shell">
        <div class="front-kicker">গণপ্রজাতন্ত্রী বাংলাদেশ &bull; নাগরিক সেবা তথ্য প্ল্যাটফর্ম</div>
        {brand_block}
        <p class="front-lead">
            জাতীয় পরিচয়পত্র (NID), ই-পাসপোর্ট এবং ভূমির ই-নামজারির নির্ভুল সরকারি ফি, প্রয়োজনীয় কাগজপত্র এবং দালাল-মুক্ত আবেদন নির্দেশিকা।
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="how-panel">
        <div class="how-panel-head">কার্যপদ্ধতি &mdash; How It Works</div>
        <div class="how-grid">
            <div class="how-col">
                <div class="how-num">০১ &mdash; প্রশ্ন করুন</div>
                <div class="how-title">সেবা বা প্রশ্ন নির্বাচন</div>
                <div class="how-desc">বাংলা অথবা বাংলিশে NID, ই-পাসপোর্ট বা ই-নামজারি সংক্রান্ত প্রশ্ন লিখুন।</div>
            </div>
            <div class="how-col">
                <div class="how-num">০২ &mdash; সরকারি যাচাই</div>
                <div class="how-title">অফিসিয়াল সোর্স ভিত্তিক উত্তর</div>
                <div class="how-desc">শুধুমাত্র অনুমোদিত সরকারি পোর্টাল থেকে নির্ধারিত ফি ও নথির তালিকা সংগ্রহ করা হয়।</div>
            </div>
            <div class="how-col">
                <div class="how-num">০৩ &mdash; সুরক্ষা ও যাচাই</div>
                <div class="how-title">অতিরিক্ত ফি সতর্কতা ও অডিট</div>
                <div class="how-desc">অননুমোদিত ফি শনাক্ত হলে দুদক (১০৬) সতর্কতা এবং নথি প্রাক-যাচাইয়ের সুবিধা পাবেন।</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="scope-strip">
        <strong>আওতাভুক্ত সরকারি সেবা:</strong>
        জাতীয় পরিচয়পত্র (<code>services.nidw.gov.bd</code> &bull; ১০৫) &nbsp;|&nbsp;
        ই-পাসপোর্ট (<code>epassport.gov.bd</code> &bull; ১৬৪৪৫) &nbsp;|&nbsp;
        ই-নামজারি (<code>mutation.land.gov.bd</code> &bull; ১৬১২২)
    </div>
    """, unsafe_allow_html=True)

    _, cta_col, _ = st.columns([1.2, 1.6, 1.2])
    with cta_col:
        if st.button(
            "সহায়িকা চালু করুন (Start NagorikAI) →",
            type="primary",
            use_container_width=True,
            key="btn_start_llm",
        ):
            _ensure_active_conversation()
            st.session_state.app_started = True
            st.session_state.active_view = "chat"
            st.rerun()

    st.markdown("""
    <div class="legal-footnote">
        সকল তথ্য সরকারি ওয়েব পোর্টাল থেকে সংগৃহীত ও উদ্ধৃত। অনুমানভিত্তিক কোনো তথ্য প্রদান করা হয় না।
    </div>
    """, unsafe_allow_html=True)


# ==============================================================================
# VIEW 1: FORMAL LLM CHAT WORKSPACE
# ==============================================================================
def render_chat_workspace():
    rag_engine = get_rag_engine()
    conv_id = _ensure_active_conversation()
    active_conv = history_mgr.get_conversation(conv_id) or {"id": conv_id, "title": DEFAULT_CHAT_TITLE, "messages": []}
    messages = active_conv.get("messages", [])

    st.markdown(f"""
    <div class="formal-topbar">
        <div>
            <div class="formal-topbar-title">{active_conv.get("title", DEFAULT_CHAT_TITLE)}</div>
            <div class="formal-topbar-sub">NagorikAI &bull; Official Grounded Public Service Assistant</div>
        </div>
        <div class="formal-status-pill">
            <span class="status-dot"></span>
            যাচাইকৃত সরকারি তথ্যভাণ্ডার
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not messages:
        logo_html = f'<img src="{LOGO_URI}" style="width:48px;height:48px;object-fit:contain;" alt="NagorikAI"/>' if LOGO_URI else ""
        st.markdown(f"""
        <div class="chat-empty-state">
            {logo_html}
            <div class="chat-empty-title">কীভাবে সহায়তা করতে পারি?</div>
            <div class="chat-empty-sub">
                জাতীয় পরিচয়পত্র (NID), ই-পাসপোর্ট বা জমির ই-নামজারি সংক্রান্ত আপনার প্রশ্ন নিচে লিখুন অথবা একটি নমুনা প্রশ্ন নির্বাচন করুন।
            </div>
        </div>
        """, unsafe_allow_html=True)

        r1c1, r1c2 = st.columns(2, gap="medium")
        r2c1, r2c2 = st.columns(2, gap="medium")

        if r1c1.button("পাসপোর্টে অতিরিক্ত ফি দাবি করলে করণীয় কী?", use_container_width=True, key="qq_passport_fee"):
            st.session_state.pending_prompt = "পাসপোর্টে অতিরিক্ত ফি আদায় করলে করণীয় কি? সরকারি ফি কত এবং অতিরিক্ত ফি দাবি করলে কোথায় অভিযোগ করব?"
            st.rerun()

        if r1c2.button("NID নাম সংশোধনে কী কী নথি ও ফি লাগে?", use_container_width=True, key="qq_nid_name"):
            st.session_state.pending_prompt = "জাতীয় পরিচয়পত্রে নাম সংশোধনে কী কী কাগজপত্র লাগে ও সরকারি ফি কত?"
            st.rerun()

        if r2c1.button("জমির ই-নামজারির মোট সরকারি ফি কত?", use_container_width=True, key="qq_land_fee"):
            st.session_state.pending_prompt = "জমির ই-নামজারি খারিজ করতে মোট কত টাকা সরকারি ফি লাগে?"
            st.rerun()

        if r2c2.button("পাসপোর্ট হারিয়ে গেলে করণীয় কী?", use_container_width=True, key="qq_passport_lost"):
            st.session_state.pending_prompt = "আমার পাসপোর্ট হারিয়ে গেছে, নতুন পাসপোর্ট পেতে করণীয় কি?"
            st.rerun()

    assistant_avatar = LOGO_PATH if os.path.exists(LOGO_PATH) else None
    for msg in messages:
        role = msg.get("role", "assistant")
        with st.chat_message(role, avatar=assistant_avatar if role == "assistant" else None):
            if msg.get("dalal_alert"):
                alert = msg["dalal_alert"]
                diff_amt = alert.get("difference_amount", 0)
                savings_html = (
                    f'<span class="savings-pill">সম্ভাব্য নাগরিক সাশ্রয়: {diff_amt:,} টাকা</span>'
                    if diff_amt
                    else '<span class="savings-pill">দালাল-মুক্ত সরকারি নির্দেশনা</span>'
                )
                st.markdown(f"""
                <div class="formal-alert-card">
                    <div class="formal-alert-title">{alert.get('alert_banner_bn', 'সরকারি সতর্কতা')}</div>
                    <div class="formal-alert-body">{alert.get('advice_bn', '')}</div>
                    <div class="formal-alert-footer">
                        {savings_html}
                        <span class="hotline-pill">অভিযোগ নম্বর: {alert.get('emergency_hotline', '১০৬ (দুদক) | ৯৯৯ (পুলিশ)')}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown(msg.get("content", ""))

            sources = msg.get("sources") or []
            mode = msg.get("mode")
            if role == "assistant" and (sources or mode):
                chips = "".join([f'<a class="source-chip" href="{url}" target="_blank">{url}</a>' for url in sources])
                mode_label = f'<span style="margin-left:auto;">{mode}</span>' if mode else ""
                st.markdown(f"""
                <div class="citation-row">
                    <span><strong>অফিশিয়াল সূত্র:</strong></span>
                    {chips}
                    {mode_label}
                </div>
                """, unsafe_allow_html=True)

            if msg.get("audio_path") and os.path.exists(msg["audio_path"]):
                st.caption("বাংলা অডিও বিবরণ:")
                with open(msg["audio_path"], "rb") as _af:
                    st.audio(_af.read(), format="audio/mp3")

    user_input = st.chat_input("আপনার প্রশ্নটি বাংলায় লিখুন (যেমন: পাসপোর্টের সরকারি ফি কত?)")
    active_prompt = st.session_state.pending_prompt or user_input

    if active_prompt:
        st.session_state.pending_prompt = None
        with st.spinner("সরকারি তথ্যভাণ্ডার যাচাই করা হচ্ছে..."):
            response_data = rag_engine.query(active_prompt)
            answer_text = response_data["answer"]
            dalal_alert = response_data.get("dalal_alert")
            sources = response_data.get("sources", [])
            mode = response_data.get("mode")

            audio_path = None
            if st.session_state.enable_voice:
                try:
                    audio_path = text_to_bangla_speech(answer_text)
                    if audio_path:
                        telemetry.record_event("tts_generated", module="voice")
                except Exception:
                    audio_path = None

        telemetry.record_event(
            "rag_query",
            module="chat",
            metadata={
                "mode": mode,
                "dalal_flagged": bool(dalal_alert),
                "savings_bdt": dalal_alert.get("difference_amount", 0) if dalal_alert else 0,
                "service": (dalal_alert or {}).get("service", "general"),
                "sources_count": len(sources),
            },
        )

        history_mgr.add_message(conv_id, "user", active_prompt)
        history_mgr.add_message(
            conv_id,
            "assistant",
            answer_text,
            dalal_alert=dalal_alert,
            sources=sources,
            mode=mode,
            audio_path=audio_path,
        )
        st.rerun()

    st.markdown("""
    <div class="legal-footnote">
        বিধিবদ্ধ দ্রষ্টব্য: সরকারি ফি ও নিয়মাবলী সময়ে সময়ে পরিবর্তিত হতে পারে। চূড়ান্ত আবেদনের পূর্বে সংশ্লিষ্ট অফিসিয়াল পোর্টাল যাচাই করুন।
    </div>
    """, unsafe_allow_html=True)


# ==============================================================================
# VIEW 2: STATUTORY FEES & DOCUMENT CHECKLIST
# ==============================================================================
def render_fees_view():
    st.markdown("""
    <div class="formal-topbar">
        <div>
            <div class="formal-topbar-title">সরকারি ফি ও প্রয়োজনীয় নথিপত্র নির্দেশিকা</div>
            <div class="formal-topbar-sub">Statutory Fee Schedule &amp; Document Checklist</div>
        </div>
        <div class="formal-status-pill"><span class="status-dot"></span>ভ্যাটসহ নির্ধারিত সরকারি হার</div>
    </div>
    """, unsafe_allow_html=True)

    service_select = st.selectbox(
        "নাগরিক সেবা নির্বাচন করুন:",
        [
            "ই-পাসপোর্ট: ৪৮ পৃষ্ঠা, ৫ বছর (নিয়মিত)",
            "ই-পাসপোর্ট: ৪৮ পৃষ্ঠা, ৫ বছর (জরুরি)",
            "ই-পাসপোর্ট: ৪৮ পৃষ্ঠা, ১০ বছর (নিয়মিত)",
            "ই-পাসপোর্ট: ৪৮ পৃষ্ঠা, ১০ বছর (জরুরি)",
            "জাতীয় পরিচয়পত্র: তথ্য সংশোধন (১ম বার)",
            "জাতীয় পরিচয়পত্র: তথ্য সংশোধন (২য় বার)",
            "জাতীয় পরিচয়পত্র: হারানো NID রি-ইস্যু",
            "ই-নামজারি (জমি খারিজ ও রেকর্ড সংশোধন)",
        ],
    )

    fee_details = {
        "ই-পাসপোর্ট: ৪৮ পৃষ্ঠা, ৫ বছর (নিয়মিত)": {
            "official": 4025,
            "dalal_avg": 9000,
            "breakdown": "মূল ফি ৩,৫০০ টাকা + ১৫% সরকারি ভ্যাট ৫২৫ টাকা = সর্বমোট ৪,০২৫ টাকা (ডেলিভারি: ১৫-২১ কার্যদিবস)",
            "docs": ["মূল NID অথবা অনলাইন জন্মনিবন্ধন সনদ", "অনলাইন আবেদন সামারি প্রিন্ট কপি", "পেমেন্ট স্লিপ / এ-চালান"],
            "url": "https://www.epassport.gov.bd/",
        },
        "ই-পাসপোর্ট: ৪৮ পৃষ্ঠা, ৫ বছর (জরুরি)": {
            "official": 6325,
            "dalal_avg": 13000,
            "breakdown": "মূল ফি ৫,৫০০ টাকা + ১৫% সরকারি ভ্যাট ৮২৫ টাকা = সর্বমোট ৬,৩২৫ টাকা (ডেলিভারি: ৭-১০ কার্যদিবস)",
            "docs": ["মূল NID বা অনলাইন জন্মনিবন্ধন সনদ", "আবেদন সামারি", "জরুরি পেমেন্ট চালান"],
            "url": "https://www.epassport.gov.bd/",
        },
        "ই-পাসপোর্ট: ৪৮ পৃষ্ঠা, ১০ বছর (নিয়মিত)": {
            "official": 5750,
            "dalal_avg": 12000,
            "breakdown": "মূল ফি ৫,০০০ টাকা + ১৫% সরকারি ভ্যাট ৭৫০ টাকা = সর্বমোট ৫,৭৫০ টাকা (ডেলিভারি: ১৫-২১ কার্যদিবস)",
            "docs": ["মূল NID কার্ড ও কপি", "অনলাইন আবেদন সামারি", "পেমেন্ট চালান কপি"],
            "url": "https://www.epassport.gov.bd/",
        },
        "ই-পাসপোর্ট: ৪৮ পৃষ্ঠা, ১০ বছর (জরুরি)": {
            "official": 8050,
            "dalal_avg": 16000,
            "breakdown": "মূল ফি ৭,০০০ টাকা + ১৫% সরকারি ভ্যাট ১,০৫০ টাকা = সর্বমোট ৮,০৫০ টাকা (ডেলিভারি: ৭-১০ কার্যদিবস)",
            "docs": ["মূল NID কার্ড ও ফটোকপি", "অনলাইন আবেদন সামারি", "জরুরি চালান"],
            "url": "https://www.epassport.gov.bd/",
        },
        "জাতীয় পরিচয়পত্র: তথ্য সংশোধন (১ম বার)": {
            "official": 230,
            "dalal_avg": 3000,
            "breakdown": "মূল ফি ২০০ টাকা + ১৫% ভ্যাট ৩০ টাকা = ২৩০ টাকা (বিকাশ/রকেট/নগদে সরকারি ট্রেজারিতে প্রদেয়)",
            "docs": ["SSC / HSC শিক্ষাগত সনদ", "অনলাইন জন্ম নিবন্ধন", "পিতা-মাতার NID কপি"],
            "url": "https://services.nidw.gov.bd/",
        },
        "জাতীয় পরিচয়পত্র: তথ্য সংশোধন (২য় বার)": {
            "official": 345,
            "dalal_avg": 4500,
            "breakdown": "মূল ফি ৩০০ টাকা + ১৫% ভ্যাট ৪৫ টাকা = ৩৪৫ টাকা",
            "docs": ["শিক্ষাগত সনদ", "অনলাইন জন্ম নিবন্ধন", "দালিলিক সুনির্দিষ্ট প্রমাণ"],
            "url": "https://services.nidw.gov.bd/",
        },
        "জাতীয় পরিচয়পত্র: হারানো NID রি-ইস্যু": {
            "official": 230,
            "dalal_avg": 2500,
            "breakdown": "মূল ফি ২০০ টাকা + ভ্যাট ৩০ টাকা = ২৩০ টাকা",
            "docs": ["থানার অনলাইন জিডি (GD) কপি", "অন্য কোনো জাতীয় পরিচয় প্রমাণ"],
            "url": "https://services.nidw.gov.bd/",
        },
        "ই-নামজারি (জমি খারিজ ও রেকর্ড সংশোধন)": {
            "official": 1170,
            "dalal_avg": 25000,
            "breakdown": "আবেদনে কোর্ট ফি ২০ টাকা + নোটিশ ৫০ টাকা এবং মঞ্জুরের পর খতিয়ান ফি ১,০০০ টাকা + ডিসিআর ১০০ টাকা = সর্বমোট ১,১৭০ টাকা মাত্র",
            "docs": ["মূল সাব-কবলা দলিল", "হালনাগাদ ভূমি কর (খাজনা) দাখিলা", "পূর্ববর্তী খতিয়ান (CS/SA/RS)", "আবেদনকারীর NID ও ছবি"],
            "url": "https://mutation.land.gov.bd/",
        },
    }

    selected = fee_details[service_select]
    official_fee = selected["official"]
    dalal_fee = selected["dalal_avg"]
    savings = dalal_fee - official_fee

    m1, m2, m3 = st.columns(3)
    m1.metric("সরকারি নির্ধারিত ফি", f"{official_fee:,} টাকা", delta="বিধিবদ্ধ ফি")
    m2.metric("মধ্যস্বত্বভোগীর গড় দাবি", f"{dalal_fee:,} টাকা", delta=f"+{savings:,} টাকা অতিরিক্ত", delta_color="inverse")
    m3.metric("সম্ভাব্য নাগরিক সাশ্রয়", f"{savings:,} টাকা", delta="অর্থ অপচয় রোধ")

    st.markdown(f"""
    <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:14px 18px; margin:14px 0;">
        <div><strong>ফি বিবরণ:</strong> {selected['breakdown']}</div>
        <div style="margin-top:6px;"><strong>অফিশিয়াল পোর্টাল:</strong> <a href="{selected['url']}" target="_blank">{selected['url']}</a></div>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("প্রয়োজনীয় কাগজপত্রের চেকলিস্ট")
    for doc in selected["docs"]:
        st.checkbox(doc, key=f"c_{service_select}_{doc}")


# ==============================================================================
# VIEW 3: DOCUMENT PRE-VERIFICATION
# ==============================================================================
def render_vision_view():
    st.markdown("""
    <div class="formal-topbar">
        <div>
            <div class="formal-topbar-title">আবেদন নথি প্রাক-যাচাইকরণ</div>
            <div class="formal-topbar-sub">Pre-Submission Document Verification</div>
        </div>
        <div class="formal-status-pill"><span class="status-dot"></span>প্রাথমিক মানদণ্ড পরীক্ষা</div>
    </div>
    """, unsafe_allow_html=True)

    col_v1, col_v2 = st.columns([1, 1], gap="large")
    with col_v1:
        doc_category = st.selectbox(
            "নথির ধরন নির্বাচন করুন:",
            [
                ("nid", "জাতীয় পরিচয়পত্র (NID কার্ড বা স্লিপ)"),
                ("passport_slip", "পাসপোর্ট অ্যাপ্লিকেশন সামারি স্লিপ"),
                ("land_deed", "জমির রেজিস্ট্রি দলিল / খতিয়ান"),
                ("certificate", "শিক্ষাগত সনদপত্র (SSC / HSC)"),
            ],
            format_func=lambda x: x[1],
        )
        expected_name = st.text_input("আবেদনকারীর পূর্ণ নাম (ঐচ্ছিক):", placeholder="যেমন: MD RAHIM UDDIN")
        uploaded_doc = st.file_uploader("নথির স্পষ্ট স্ক্যান বা ছবি সংযুক্ত করুন (JPG, PNG):", type=["jpg", "jpeg", "png"])

        if uploaded_doc:
            st.image(uploaded_doc, caption="সংযুক্তকৃত নথি", use_container_width=True)

    with col_v2:
        st.markdown("#### নিরীক্ষা ও যাচাই প্রতিবেদন")
        if uploaded_doc:
            if st.button("নথি নিরীক্ষা সম্পন্ন করুন", type="primary", use_container_width=True):
                temp_dir = os.path.join(_BASE_DIR, "scratch")
                os.makedirs(temp_dir, exist_ok=True)
                temp_path = os.path.join(temp_dir, uploaded_doc.name)
                with open(temp_path, "wb") as f:
                    f.write(uploaded_doc.getbuffer())

                with st.spinner("নথি নিরীক্ষা করা হচ্ছে..."):
                    result = DocumentVisionChecker.inspect_document(
                        image_path=temp_path,
                        doc_type=doc_category[0],
                        expected_name=expected_name,
                        api_key=GEMINI_KEY,
                    )

                if "error" in result:
                    st.error(result["error"])
                else:
                    telemetry.record_event(
                        "vision_audit",
                        module="vision",
                        metadata={
                            "doc_type": doc_category[0],
                            "mode": result.get("mode", "Audit"),
                        },
                    )
                    st.success(f"নিরীক্ষা সম্পন্ন হয়েছে ({result.get('mode', 'Audit')})।")
                    st.markdown(result["report_bn"])
        else:
            st.info("একটি স্ক্যান কপি সংযুক্ত করে 'নথি নিরীক্ষা সম্পন্ন করুন' বোতামে ক্লিক করুন।")


# ==============================================================================
# VIEW 4: OFFICIAL DIRECTORY & HELPLINES
# ==============================================================================
def render_directory_view():
    st.markdown("""
    <div class="formal-topbar">
        <div>
            <div class="formal-topbar-title">সরকারি পোর্টাল ও জরুরি হেল্পলাইন ডিরেক্টরি</div>
            <div class="formal-topbar-sub">Official Government Portals &amp; Toll-Free Contacts</div>
        </div>
        <div class="formal-status-pill"><span class="status-dot"></span>যাচাইকৃত সরকারি সংযোগ</div>
    </div>
    """, unsafe_allow_html=True)

    col_d1, col_d2 = st.columns(2, gap="large")
    with col_d1:
        st.markdown("""
        #### অফিশিয়াল সরকারি পোর্টালসমূহ
        1. **ই-পাসপোর্ট অনলাইন পোর্টাল** — [epassport.gov.bd](https://www.epassport.gov.bd/)
        2. **জাতীয় পরিচয়পত্র (NID) উইং** — [services.nidw.gov.bd](https://services.nidw.gov.bd/)
        3. **জাতীয় ভূমি সেবা (ই-নামজারি)** — [mutation.land.gov.bd](https://mutation.land.gov.bd/)
        4. **অনলাইন জিডি পোর্টাল** — [gd.police.gov.bd](https://gd.police.gov.bd/)
        """)

    with col_d2:
        st.markdown("""
        #### জরুরি সরকারি কল সেন্টার
        - **দুদক (দুর্নীতি দমন কমিশন):** `১০৬`
        - **জাতীয় তথ্য ও সেবা বাতায়ন:** `৩৩৩`
        - **জাতীয় জরুরি সেবা:** `৯৯৯`
        - **ই-পাসপোর্ট হেল্পডেস্ক:** `১৬৪৪৫`
        - **ভূমিসেবায় কল সেন্টার:** `১৬১২২`
        - **নির্বাচন কমিশন এনআইডি ডেস্ক:** `১০৫`
        """)

    st.divider()
    st.markdown("""
    <div style="background:#f8fafc; border:1px solid #e2e8f0; border-left:4px solid #b91c1c; border-radius:6px; padding:12px 16px; font-size:0.86rem; color:#334155; line-height:1.6;">
        <strong>বিধিবদ্ধ সতর্কবার্তা:</strong> কোনো সরকারি কর্মচারীর পক্ষ থেকে নির্ধারিত ফি ব্যতিরেকে অতিরিক্ত অর্থ দাবি করা আইনত দণ্ডনীয়। যেকোনো অনিয়ম পরিলক্ষিত হলে হটলাইন <strong>১০৬</strong> নম্বরে অবহিত করুন।
    </div>
    """, unsafe_allow_html=True)


# ==============================================================================
# ROUTER
# ==============================================================================
if not st.session_state.app_started:
    render_how_it_works_screen()
else:
    view = st.session_state.active_view
    if view == "fees":
        render_fees_view()
    elif view == "vision":
        render_vision_view()
    elif view == "directory":
        render_directory_view()
    else:
        render_chat_workspace()
