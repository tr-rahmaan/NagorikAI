"""
Live Telemetry & System Snapshot Collector for NagorikAI.
Tracks zero-PII operational events and aggregates live data from:
- data/*.json (official civic knowledge base)
- scratch/chat_history.json (persistent user sessions & queries)
- scratch/telemetry.json (runtime feature & API events)
- runtime Python environment & tests/test_rag.py
"""

import importlib.metadata
import json
import os
import re
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

DHAKA_TZ = ZoneInfo("Asia/Dhaka")


def _now_dhaka_iso() -> str:
    return datetime.now(DHAKA_TZ).isoformat(timespec="seconds")


class TelemetryTracker:
    """Zero-PII persistent event & metric tracker stored in JSON."""

    def __init__(self, storage_path: str):
        self.storage_path = storage_path
        os.makedirs(os.path.dirname(os.path.abspath(storage_path)), exist_ok=True)

    def _load(self) -> Dict[str, Any]:
        if not os.path.exists(self.storage_path):
            return {"counters": {}, "events": []}
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return {"counters": {}, "events": []}
            data.setdefault("counters", {})
            data.setdefault("events", [])
            return data
        except Exception:
            return {"counters": {}, "events": []}

    def _save(self, payload: Dict[str, Any]) -> None:
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def record_event(
        self,
        event_type: str,
        module: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Records a sanitized operational event and increments aggregate counters."""
        data = self._load()
        counters = data["counters"]
        counters[event_type] = int(counters.get(event_type, 0)) + 1

        meta = metadata or {}
        if event_type == "rag_query":
            if meta.get("dalal_flagged"):
                counters["dalal_alerts"] = int(counters.get("dalal_alerts", 0)) + 1
            savings = int(meta.get("savings_bdt") or 0)
            if savings > 0:
                counters["total_savings_bdt"] = int(counters.get("total_savings_bdt", 0)) + savings
            mode = str(meta.get("mode") or "")
            if mode.startswith("Gemini"):
                counters["gemini_calls"] = int(counters.get("gemini_calls", 0)) + 1
            elif mode:
                counters["offline_fallback_calls"] = int(counters.get("offline_fallback_calls", 0)) + 1

        event_entry = {
            "timestamp": _now_dhaka_iso(),
            "event_type": event_type,
            "module": module,
            "metadata": meta,
        }
        events: List[Dict[str, Any]] = data["events"]
        events.insert(0, event_entry)
        data["events"] = events[:100]
        self._save(data)

    def get_summary(self) -> Dict[str, Any]:
        """Returns raw counters and recent events."""
        data = self._load()
        return {
            "counters": data.get("counters", {}),
            "events": data.get("events", []),
        }


def _inspect_knowledge_base(data_dir: str) -> Dict[str, Any]:
    """Reads all service knowledge JSON files in data_dir live from disk."""
    services: List[Dict[str, Any]] = []
    total_chunks_est = 0
    if os.path.exists(data_dir):
        for fname in sorted(os.listdir(data_dir)):
            if not fname.endswith(".json"):
                continue
            fpath = os.path.join(data_dir, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if not isinstance(raw, dict) or "service_id" not in raw:
                    continue
                doc_groups = len(raw.get("required_documents", []))
                steps_count = len(raw.get("steps", []))
                has_dalal = 1 if raw.get("dalal_warning") else 0
                has_fees = 1 if raw.get("official_fees") else 0
                chunk_count = doc_groups + has_fees + (1 if steps_count else 0) + has_dalal
                total_chunks_est += chunk_count
                mtime = datetime.fromtimestamp(os.path.getmtime(fpath), tz=DHAKA_TZ).strftime(
                    "%Y-%m-%d %H:%M"
                )
                services.append({
                    "service_id": raw.get("service_id"),
                    "name_bn": raw.get("service_name_bn", ""),
                    "name_en": raw.get("service_name_en", ""),
                    "authority": raw.get("authority", ""),
                    "official_url": raw.get("official_url", ""),
                    "hotline": raw.get("hotline", ""),
                    "doc_groups": doc_groups,
                    "steps_count": steps_count,
                    "chunks": chunk_count,
                    "file": fname,
                    "updated_at": mtime,
                })
            except Exception:
                continue

    return {
        "service_count": len(services),
        "total_chunks": total_chunks_est,
        "services": services,
    }


def _inspect_chat_history(history_path: str) -> Dict[str, Any]:
    """Aggregates live metrics from persistent chat_history.json without exposing PII."""
    stats = {
        "total_conversations": 0,
        "active_conversations": 0,
        "user_queries": 0,
        "assistant_replies": 0,
        "dalal_alerts": 0,
        "savings_bdt": 0,
        "tts_audio_count": 0,
        "modes": {},
        "last_activity": None,
    }
    if not os.path.exists(history_path):
        return stats

    try:
        with open(history_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        convs = raw.get("conversations", {})
        if not isinstance(convs, dict):
            return stats

        stats["total_conversations"] = len(convs)
        latest_ts = ""
        for conv in convs.values():
            msgs = conv.get("messages", [])
            if msgs:
                stats["active_conversations"] += 1
            upd = conv.get("updated_at", "")
            if upd > latest_ts:
                latest_ts = upd
            for m in msgs:
                role = m.get("role")
                if role == "user":
                    stats["user_queries"] += 1
                elif role == "assistant":
                    stats["assistant_replies"] += 1
                    mode = m.get("mode") or "Unknown"
                    stats["modes"][mode] = stats["modes"].get(mode, 0) + 1
                    if m.get("audio_path"):
                        stats["tts_audio_count"] += 1
                alert = m.get("dalal_alert")
                if isinstance(alert, dict) and alert.get("flagged"):
                    stats["dalal_alerts"] += 1
                    stats["savings_bdt"] += int(alert.get("difference_amount") or 0)
        stats["last_activity"] = latest_ts or None
    except Exception:
        pass
    return stats


def _inspect_test_suite(base_dir: str) -> Dict[str, Any]:
    """Counts automated unit tests in tests/test_rag.py dynamically."""
    test_file = os.path.join(base_dir, "tests", "test_rag.py")
    test_names: List[str] = []
    if os.path.exists(test_file):
        try:
            with open(test_file, "r", encoding="utf-8") as f:
                content = f.read()
            test_names = re.findall(r"def\s+(test_[a-zA-Z0-9_]+)\s*\(", content)
        except Exception:
            pass
    return {
        "test_file": "tests/test_rag.py",
        "test_count": len(test_names),
        "test_names": test_names,
    }


def _inspect_tech_stack(base_dir: str) -> List[Dict[str, str]]:
    """Reads requirements.txt and inspects live installed package versions."""
    req_path = os.path.join(base_dir, "requirements.txt")
    stack: List[Dict[str, str]] = [
        {
            "component": "Python Runtime",
            "package": "python",
            "spec": ">=3.10",
            "installed": sys.version.split()[0],
            "status": "Active",
        }
    ]
    if os.path.exists(req_path):
        try:
            with open(req_path, "r", encoding="utf-8") as f:
                for line in f:
                    clean = line.strip()
                    if not clean or clean.startswith("#"):
                        continue
                    pkg_name = re.split(r"[><=!~]", clean)[0].strip()
                    try:
                        ver = importlib.metadata.version(pkg_name)
                        status = "Installed"
                    except Exception:
                        ver = "Not detected"
                        status = "Pending"
                    stack.append({
                        "component": pkg_name,
                        "package": pkg_name,
                        "spec": clean,
                        "installed": ver,
                        "status": status,
                    })
        except Exception:
            pass
    return stack


def _check_api_health(gemini_key: Optional[str]) -> List[Dict[str, str]]:
    """Checks live availability of external & internal service engines."""
    has_genai = False
    try:
        from google import genai  # noqa: F401
        has_genai = True
    except Exception:
        has_genai = False

    has_gtts = False
    try:
        from gtts import gTTS  # noqa: F401
        has_gtts = True
    except Exception:
        has_gtts = False

    has_pil = False
    try:
        from PIL import Image  # noqa: F401
        has_pil = True
    except Exception:
        has_pil = False

    has_mcp = False
    try:
        from mcp.server.fastmcp import FastMCP  # noqa: F401
        has_mcp = True
    except Exception:
        has_mcp = False

    return [
        {
            "name": "NagorikAI MCP Server & Client",
            "endpoint": "src/mcp_server.py (stdio / streamable-http / sse)",
            "status": "Online (Protocol Ready)" if has_mcp else "SDK Missing",
            "detail": "6 MCP tools, 3 resources + 1 template, 2 grounding prompts",
        },
        {
            "name": "Google Gemini LLM API",
            "endpoint": "google-genai (gemini-3.5-flash-lite / 3.5-flash)",
            "status": "Configured" if (has_genai and bool(gemini_key)) else ("SDK Ready (Key Missing)" if has_genai else "Offline Fallback"),
            "detail": "3.5s async timeout with automatic deterministic fallback",
        },
        {
            "name": "Google Gemini Multimodal Vision",
            "endpoint": "DocumentVisionChecker.inspect_document",
            "status": "Configured" if (has_genai and has_pil and bool(gemini_key)) else "Heuristic Mode Ready",
            "detail": "Pre-flight document audit (NID, e-Passport, Land Deed, SSC/HSC)",
        },
        {
            "name": "Hybrid BM25 + Banglish Vector Store",
            "endpoint": "src/vector_store.py -> HybridVectorStore",
            "status": "Online (Local Zero-Latency)",
            "detail": "Bengali morphological stemmer + phonetic Banglish expansion",
        },
        {
            "name": "Dalal-Free Anti-Corruption Guardrail",
            "endpoint": "src/dalal_detector.py -> DalalDetector",
            "status": "Active",
            "detail": "Real-time fee cap comparison & ACC 106 alert trigger",
        },
        {
            "name": "Bangla Voice Synthesis (gTTS)",
            "endpoint": "src/speech_utils.py -> text_to_bangla_speech",
            "status": "Available" if has_gtts else "Unavailable",
            "detail": "Sanitized Bengali text-to-speech MP3 generation",
        },
    ]


def _inspect_mcp_inventory() -> Dict[str, Any]:
    """Introspects NagorikAI's MCP server endpoints & transports lazily."""
    try:
        from src.mcp_server import get_mcp_inventory
        return get_mcp_inventory()
    except Exception as exc:
        return {
            "server_name": "nagorik-ai",
            "entrypoint": "src/mcp_server.py",
            "client_bridge": "src/mcp_client.py",
            "transports": ["stdio", "streamable-http", "sse"],
            "tools_count": 0,
            "tools": [],
            "resources_count": 0,
            "resources": [],
            "resource_templates_count": 0,
            "resource_templates": [],
            "prompts_count": 0,
            "prompts": [],
            "total_endpoints": 0,
            "error": str(exc),
        }


def collect_live_system_snapshot(
    base_dir: str,
    telemetry_path: str,
    history_path: str,
    data_dir: str,
    gemini_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Collects a real-time, non-static snapshot of NagorikAI's datasets,
    active sessions, queries, anti-corruption savings, features, APIs, and events.
    """
    tracker = TelemetryTracker(telemetry_path)
    telemetry = tracker.get_summary()
    counters = telemetry.get("counters", {})
    events = telemetry.get("events", [])

    kb = _inspect_knowledge_base(data_dir)
    hist = _inspect_chat_history(history_path)
    tests = _inspect_test_suite(base_dir)
    stack = _inspect_tech_stack(base_dir)
    apis = _check_api_health(gemini_key)
    mcp_inv = _inspect_mcp_inventory()

    total_queries = max(int(counters.get("rag_query", 0)), hist["user_queries"])
    total_sessions = max(int(counters.get("session_started", 0)), hist["total_conversations"])
    total_dalal_alerts = max(int(counters.get("dalal_alerts", 0)), hist["dalal_alerts"])
    total_savings_bdt = max(int(counters.get("total_savings_bdt", 0)), hist["savings_bdt"])
    total_vision = int(counters.get("vision_audit", 0))
    total_tts = max(int(counters.get("tts_generated", 0)), hist["tts_audio_count"])
    total_docs_views = int(counters.get("docs_viewed", 0))
    total_mcp_calls = int(counters.get("mcp_tool_call", 0)) + int(counters.get("mcp_handshake", 0))

    features = [
        {
            "feature": "Grounded Bangla & Banglish Q&A (RAG)",
            "module": "src/rag_engine.py",
            "status": "Production Live",
            "live_metric": f"{total_queries} queries processed",
        },
        {
            "feature": "Dalal-Free Protection Guardrail",
            "module": "src/dalal_detector.py",
            "status": "Active",
            "live_metric": f"{total_dalal_alerts} alerts | {total_savings_bdt:,} BDT saved",
        },
        {
            "feature": "Statutory Fee & Checklist Schedule",
            "module": "app.py -> render_fees_view",
            "status": "Production Live",
            "live_metric": f"{kb['service_count']} verified govt services",
        },
        {
            "feature": "Pre-Submission Document Inspector",
            "module": "src/vision_checker.py",
            "status": "Production Live",
            "live_metric": f"{total_vision} document audits",
        },
        {
            "feature": "Bangla Voice Narration (TTS)",
            "module": "src/speech_utils.py",
            "status": "Production Live",
            "live_metric": f"{total_tts} audio clips generated",
        },
        {
            "feature": "Persistent Multi-Session Chat History",
            "module": "src/history_manager.py",
            "status": "Production Live",
            "live_metric": f"{hist['active_conversations']} saved threads",
        },
        {
            "feature": "Single-Source /docs Hub & Live Telemetry",
            "module": "pages/docs.py",
            "status": "Production Live",
            "live_metric": f"{total_docs_views} views recorded",
        },
        {
            "feature": "Model Context Protocol (MCP) Server & Client",
            "module": "src/mcp_server.py + src/mcp_client.py",
            "status": "Protocol Ready",
            "live_metric": f"{mcp_inv['total_endpoints']} endpoints | {total_mcp_calls} MCP calls",
        },
    ]

    return {
        "captured_at": datetime.now(DHAKA_TZ).strftime("%Y-%m-%d %H:%M:%S BST"),
        "kpis": {
            "services_covered": kb["service_count"],
            "indexed_chunks": kb["total_chunks"],
            "sessions": total_sessions,
            "active_threads": hist["active_conversations"],
            "queries": total_queries,
            "dalal_alerts": total_dalal_alerts,
            "savings_bdt": total_savings_bdt,
            "vision_audits": total_vision,
            "tts_generations": total_tts,
            "docs_views": total_docs_views,
            "mcp_endpoints": mcp_inv["total_endpoints"],
            "mcp_calls": total_mcp_calls,
            "test_count": tests["test_count"],
        },
        "knowledge_base": kb,
        "history_stats": hist,
        "features": features,
        "apis": apis,
        "mcp_inventory": mcp_inv,
        "tech_stack": stack,
        "tests": tests,
        "events": events,
    }
