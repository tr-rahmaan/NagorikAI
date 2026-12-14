"""
NagorikAI Model Context Protocol (MCP) Server.
Exposes Bangladesh Public Service RAG, Dalal-Free anti-corruption detection,
statutory fee schedules, document pre-flight inspection, and live telemetry
as standardized MCP Tools, Resources, and Prompts.

Supported transports: stdio (default), streamable-http, sse.
Usage:
    python3 src/mcp_server.py
    python3 src/mcp_server.py --transport streamable-http
"""

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional

from mcp.server.fastmcp import FastMCP

_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
_BASE_DIR = os.path.dirname(_SRC_DIR)
if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)

from src.dalal_detector import DalalDetector
from src.rag_engine import RAGEngine
from src.telemetry import TelemetryTracker, collect_live_system_snapshot
from src.vector_store import HybridVectorStore
from src.vision_checker import DocumentVisionChecker

DATA_DIR = os.path.join(_BASE_DIR, "data")
HISTORY_PATH = os.path.join(_BASE_DIR, "scratch", "chat_history.json")
TELEMETRY_PATH = os.path.join(_BASE_DIR, "scratch", "telemetry.json")

mcp = FastMCP(
    "nagorik-ai",
    instructions=(
        "Official grounded Bangladesh public service MCP server (NID, e-Passport, "
        "Land Mutation). Always cite verified official portals and trigger ACC 106 "
        "warnings when unauthorized broker fees are detected."
    ),
)

_vector_store: Optional[HybridVectorStore] = None
_rag_engine: Optional[RAGEngine] = None


def _get_vector_store() -> HybridVectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = HybridVectorStore(DATA_DIR)
    return _vector_store


def _get_rag_engine() -> RAGEngine:
    global _rag_engine
    if _rag_engine is None:
        _rag_engine = RAGEngine(
            data_dir=DATA_DIR,
            api_key=os.getenv("GEMINI_API_KEY"),
        )
    return _rag_engine


def _load_service_json(service_id: str) -> Optional[Dict[str, Any]]:
    if not os.path.exists(DATA_DIR):
        return None
    for fname in sorted(os.listdir(DATA_DIR)):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(DATA_DIR, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict) and raw.get("service_id") == service_id:
                return raw
        except Exception:
            continue
    return None


# ==============================================================================
# MCP TOOLS (6 Standardized Endpoints)
# ==============================================================================
@mcp.tool()
def search_civic_gazette(
    query: str,
    top_k: int = 3,
    service_filter: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Search verified Bangladesh government gazette chunks (NID, e-Passport, Land Mutation)
    using BM25 retrieval with Banglish phonetic mapping and Bengali morphological stemming.
    """
    store = _get_vector_store()
    results = store.search(query=query, top_k=max(1, min(top_k, 10)), service_filter=service_filter)
    return [
        {
            "chunk_id": chunk.chunk_id,
            "service": chunk.service,
            "title": chunk.title,
            "content": chunk.content,
            "source_url": chunk.source_url,
            "score": round(float(score), 4),
        }
        for chunk, score in results
    ]


@mcp.tool()
def ask_nagorik_rag(query: str, top_k: int = 3) -> Dict[str, Any]:
    """
    Answer a citizen query in formal Bangla using NagorikAI's strictly grounded RAG
    engine, including Dalal-Free extortion alerts and verified portal citations.
    """
    engine = _get_rag_engine()
    res = engine.query(query, top_k=max(1, min(top_k, 6)))
    return {
        "answer": res.get("answer", ""),
        "dalal_alert": res.get("dalal_alert"),
        "sources": res.get("sources", []),
        "mode": res.get("mode", ""),
    }


@mcp.tool()
def scan_dalal_extortion(query: str) -> Dict[str, Any]:
    """
    Scan a citizen query for unauthorized middleman (dalal) claims, bribery keywords,
    or inflated fees and compare against Bangladesh statutory fee caps.
    """
    alert = DalalDetector.scan_query(query or "")
    if not alert:
        return {
            "flagged": False,
            "message": "No middleman or unofficial fee demand detected.",
        }
    return alert


@mcp.tool()
def get_statutory_fees(service_id: str) -> Dict[str, Any]:
    """
    Retrieve verified official fee breakdown, required documents, official portal,
    and toll-free helpline for 'nid_correction', 'epassport', or 'land_mutation'.
    """
    aliases = {
        "nid": "nid_correction",
        "passport": "epassport",
        "e-passport": "epassport",
        "mutation": "land_mutation",
        "namjari": "land_mutation",
    }
    normalized = aliases.get(service_id.strip().lower(), service_id.strip().lower())
    data = _load_service_json(normalized)
    if not data:
        return {
            "error": f"Unknown service_id '{service_id}'. Valid options: nid_correction, epassport, land_mutation."
        }
    return {
        "service_id": data.get("service_id"),
        "service_name_bn": data.get("service_name_bn"),
        "service_name_en": data.get("service_name_en"),
        "authority": data.get("authority"),
        "official_url": data.get("official_url"),
        "hotline": data.get("hotline"),
        "official_fees": data.get("official_fees"),
        "required_documents": data.get("required_documents"),
    }


@mcp.tool()
def inspect_citizen_document(
    image_path: str,
    doc_type: str = "nid",
    expected_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run pre-submission document verification (resolution, readability, seals, name check)
    on a local image file for doc_type in {'nid', 'passport_slip', 'land_deed', 'certificate'}.
    """
    return DocumentVisionChecker.inspect_document(
        image_path=image_path,
        doc_type=doc_type,
        expected_name=expected_name,
        api_key=os.getenv("GEMINI_API_KEY"),
    )


@mcp.tool()
def get_live_telemetry() -> Dict[str, Any]:
    """
    Return NagorikAI's live operational telemetry snapshot (sessions, queries,
    Dalal savings protected, knowledge base chunk counts, and feature health).
    """
    return collect_live_system_snapshot(
        base_dir=_BASE_DIR,
        telemetry_path=TELEMETRY_PATH,
        history_path=HISTORY_PATH,
        data_dir=DATA_DIR,
        gemini_key=os.getenv("GEMINI_API_KEY"),
    )


# ==============================================================================
# MCP RESOURCES (3 Static + 1 Dynamic Template)
# ==============================================================================
@mcp.resource("nagorik://services/catalog")
def resource_services_catalog() -> str:
    """Catalog of all verified Bangladesh government services indexed in NagorikAI."""
    snap = collect_live_system_snapshot(
        base_dir=_BASE_DIR,
        telemetry_path=TELEMETRY_PATH,
        history_path=HISTORY_PATH,
        data_dir=DATA_DIR,
    )
    return json.dumps(snap["knowledge_base"], ensure_ascii=False, indent=2)


@mcp.resource("nagorik://service/{service_id}")
def resource_service_detail(service_id: str) -> str:
    """Full verified gazette JSON for nid_correction, epassport, or land_mutation."""
    data = _load_service_json(service_id)
    if not data:
        return json.dumps({"error": f"Service '{service_id}' not found."}, ensure_ascii=False)
    return json.dumps(data, ensure_ascii=False, indent=2)


@mcp.resource("nagorik://hotlines")
def resource_official_hotlines() -> str:
    """Verified Bangladesh statutory helplines and anti-corruption escalation channels."""
    hotlines = {
        "anti_corruption_commission_acc": {"number": "106", "label": "দুদক (ACC Toll-Free)"},
        "national_info_service": {"number": "333", "label": "জাতীয় তথ্য ও সেবা"},
        "national_emergency": {"number": "999", "label": "জাতীয় জরুরি সেবা"},
        "nid_wing_ec": {"number": "105", "portal": "https://services.nidw.gov.bd/"},
        "epassport_helpdesk": {"number": "16445", "portal": "https://www.epassport.gov.bd/"},
        "land_mutation_helpline": {"number": "16122", "portal": "https://mutation.land.gov.bd/"},
    }
    return json.dumps(hotlines, ensure_ascii=False, indent=2)


@mcp.resource("nagorik://telemetry/snapshot")
def resource_live_telemetry() -> str:
    """Real-time JSON telemetry snapshot for NagorikAI."""
    snap = collect_live_system_snapshot(
        base_dir=_BASE_DIR,
        telemetry_path=TELEMETRY_PATH,
        history_path=HISTORY_PATH,
        data_dir=DATA_DIR,
    )
    return json.dumps(snap, ensure_ascii=False, indent=2)


# ==============================================================================
# MCP PROMPTS (2 Reusable Grounding Prompts)
# ==============================================================================
@mcp.prompt()
def civic_grounding_prompt(service_topic: str, user_question: str) -> str:
    """Generate a strict zero-hallucination civic guidance prompt in formal Bangla."""
    return (
        f"You are NagorikAI, an institutional Bangladesh public-service assistant for {service_topic}.\n"
        "Rules:\n"
        "1. Answer strictly in formal Bangla using only verified government gazette context.\n"
        "2. Never fabricate fees, steps, or documents.\n"
        "3. Cite the official portal URL and toll-free helpline.\n"
        "4. Warn against unauthorized middlemen (dalals) and cite ACC 106 if extra fees appear.\n\n"
        f"Citizen Question: {user_question}"
    )


@mcp.prompt()
def dalal_audit_prompt(claimed_fee_bdt: int, service_name: str) -> str:
    """Generate an anti-corruption fee discrepancy audit prompt."""
    return (
        f"A citizen reports being asked for {claimed_fee_bdt} BDT for '{service_name}'.\n"
        "Use the `get_statutory_fees` and `scan_dalal_extortion` MCP tools to verify the "
        "exact statutory government fee, compute the potential citizen savings, and provide "
        "formal Bangla reporting instructions for ACC Hotline 106."
    )


def get_mcp_inventory() -> Dict[str, Any]:
    """Returns static/introspected inventory of this MCP server's endpoints & transports."""
    tools = list(mcp._tool_manager._tools.keys())
    resources = list(mcp._resource_manager._resources.keys())
    templates = list(mcp._resource_manager._templates.keys())
    prompts = list(mcp._prompt_manager._prompts.keys())
    return {
        "server_name": mcp.name,
        "entrypoint": "src/mcp_server.py",
        "client_bridge": "src/mcp_client.py",
        "transports": ["stdio", "streamable-http", "sse"],
        "tools_count": len(tools),
        "tools": tools,
        "resources_count": len(resources),
        "resources": resources,
        "resource_templates_count": len(templates),
        "resource_templates": templates,
        "prompts_count": len(prompts),
        "prompts": prompts,
        "total_endpoints": len(tools) + len(resources) + len(templates) + len(prompts),
    }


def main():
    parser = argparse.ArgumentParser(description="Run the NagorikAI MCP Server.")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http", "sse"],
        default="stdio",
        help="MCP transport protocol (default: stdio)",
    )
    args = parser.parse_args()
    TelemetryTracker(TELEMETRY_PATH).record_event(
        "mcp_server_started",
        module="mcp",
        metadata={"transport": args.transport},
    )
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
