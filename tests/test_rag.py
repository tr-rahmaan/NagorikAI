"""
Automated Pytest / Unittest Suite for NagorikAI (GovCopilot).
Validates Hybrid Vector Store, Dalal-Free anti-bribery guardrail, and Vision document auditor.
"""

import base64
import io
import os
import sys
import tempfile
import unittest
from datetime import datetime
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.vector_store import HybridVectorStore
from src.dalal_detector import DalalDetector
from src.rag_engine import RAGEngine
from src.vision_checker import DocumentVisionChecker
from src.history_manager import ChatHistoryManager, DEFAULT_CHAT_TITLE
from src.docs_manager import DocsManager, DHAKA_TZ
from src.mcp_client import MCPClientBridge
from src.mcp_server import get_mcp_inventory
from src.telemetry import TelemetryTracker, collect_live_system_snapshot

class TestNagorikAI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
        cls.store = HybridVectorStore(cls.data_dir)
        cls.rag = RAGEngine(cls.data_dir)

    def test_vector_store_initialization(self):
        """Knowledge base should load chunks from JSON files."""
        self.assertGreater(len(self.store.chunks), 5)

    def test_search_nid_fee(self):
        """Querying NID fee should prioritize NID correction chunk."""
        results = self.store.search("NID সংশোধনে সরকারি ফি কত?")
        self.assertGreater(len(results), 0)
        top_chunk = results[0][0]
        self.assertIn("NID", top_chunk.title)

    def test_search_land_mutation(self):
        """Querying land mutation should surface 1170 Taka statutory fee chunk."""
        results = self.store.search("জমির নামজারি খারিজ ফি")
        self.assertGreater(len(results), 0)
        top_chunk = results[0][0]
        self.assertIn("নামজারি", top_chunk.title)

    def test_dalal_detector_flagged_bribe(self):
        """Mentions of brokers/dalals demanding extra fees must be caught."""
        query = "পাসপোর্টের জন্য দালাল আট হাজার টাকা চাচ্ছে, এটা কি দেওয়া ঠিক হবে?"
        alert = DalalDetector.scan_query(query)
        self.assertIsNotNone(alert)
        self.assertTrue(alert["flagged"])
        self.assertEqual(alert["service"], "passport")
        self.assertIn("১০৬", alert["emergency_hotline"])

    def test_dalal_detector_clean_query(self):
        """Clean queries should not trigger false positive alarms."""
        query = "জাতীয় পরিচয়পত্র সংশোধনে কি কি শিক্ষাগত সনদ লাগবে?"
        alert = DalalDetector.scan_query(query)
        self.assertIsNone(alert)

    def test_rag_query_response(self):
        """Verifies end-to-end RAG response has citations and official links."""
        res = self.rag.query("জাতীয় পরিচয়পত্র এনআইডি সংশোধনে কি কি লাগে?")
        self.assertIn("answer", res)
        self.assertTrue("services.nidw.gov.bd" in res["answer"] or len(res["sources"]) > 0)

    def test_vision_checker_synthetic_doc(self):
        """Verifies document pre-flight audit runs and produces report."""
        test_img_path = "/tmp/test_civic_doc.png"
        img = Image.new("RGB", (1000, 800), color=(255, 255, 255))
        img.save(test_img_path)

        res = DocumentVisionChecker.inspect_document(test_img_path, doc_type="nid")
        self.assertEqual(res["status"], "success")
        self.assertIn("ডকুমেন্ট", res["report_bn"])

        if os.path.exists(test_img_path):
            os.remove(test_img_path)

    def test_chat_history_manager(self):
        """Verifies ChatGPT/Gemini-style persistent conversation history and date grouping."""
        with tempfile.TemporaryDirectory() as tmpdir:
            store_path = os.path.join(tmpdir, "history.json")
            mgr = ChatHistoryManager(store_path)

            conv = mgr.create_conversation()
            self.assertEqual(conv["title"], DEFAULT_CHAT_TITLE)
            self.assertEqual(mgr.get_grouped_conversations(include_empty=False), [])

            mgr.add_message(conv["id"], "user", "পাসপোর্টে সরকারি ফি কত টাকা লাগে?")
            mgr.add_message(conv["id"], "assistant", "৪৮ পৃষ্ঠা ৫ বছর নিয়মিত ফি ৪,০২৫ টাকা।", sources=["https://www.epassport.gov.bd/"])

            loaded = mgr.get_conversation(conv["id"])
            self.assertIsNotNone(loaded)
            self.assertEqual(len(loaded["messages"]), 2)
            self.assertNotEqual(loaded["title"], DEFAULT_CHAT_TITLE)

            grouped = mgr.get_grouped_conversations(include_empty=False)
            self.assertEqual(len(grouped), 1)
            self.assertEqual(grouped[0][0], "আজ (Today)")

            mgr.delete_conversation(conv["id"])
            self.assertIsNone(mgr.get_conversation(conv["id"]))

    def test_docs_access_toggle_and_schedule(self):
        """Verifies ON, OFF, and SCHEDULED date-range visibility rules for /docs."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "docs_config.json")
            dm = DocsManager(cfg_path)

            # Default is ON
            self.assertTrue(dm.evaluate_access()["allowed"])

            # OFF -> inaccessible
            dm.update_access_control("OFF", "2026-12-01T00:00", "2026-12-31T23:59", "Locked", "Off")
            res_off = dm.evaluate_access()
            self.assertFalse(res_off["allowed"])
            self.assertEqual(res_off["mode"], "OFF")

            # SCHEDULED -> inside window allowed, outside window blocked
            dm.update_access_control("SCHEDULED", "2026-12-10T09:00", "2026-12-20T18:00", "Sched", "Window")
            inside_dt = datetime(2026, 12, 14, 12, 0, tzinfo=DHAKA_TZ)
            outside_dt = datetime(2026, 12, 25, 12, 0, tzinfo=DHAKA_TZ)
            self.assertTrue(dm.evaluate_access(now=inside_dt)["allowed"])
            self.assertFalse(dm.evaluate_access(now=outside_dt)["allowed"])

    def test_docs_pitch_and_team_auto_resize(self):
        """Verifies Pitch Deck edits persist immediately and team photos auto-resize to 240x240."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "docs_config.json")
            dm = DocsManager(cfg_path)

            dm.update_hero({"tagline": "Updated Live Tagline"})
            self.assertEqual(dm.load()["pitch_deck"]["hero"]["tagline"], "Updated Live Tagline")

            new_sec = dm.add_pitch_section("Traction", "Pilot Metrics", "Summary", ["Bullet 1"], "100% Uptime")
            self.assertTrue(any(s["id"] == new_sec["id"] for s in dm.load()["pitch_deck"]["sections"]))

            # Create non-square 800x400 image and verify auto-resize to 240x240
            buf = io.BytesIO()
            Image.new("RGB", (800, 400), color=(0, 106, 78)).save(buf, format="PNG")
            member = dm.add_team_member("Test Member", "Engineer", "test@example.com", "Bio", image_bytes=buf.getvalue())
            encoded = member["avatar_uri"].split(",", 1)[1]
            with Image.open(io.BytesIO(base64.b64decode(encoded))) as resized:
                self.assertEqual(resized.size, (240, 240))

    def test_live_telemetry_reflects_in_snapshot(self):
        """Verifies app events dynamically update the /docs live telemetry snapshot."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tel_path = os.path.join(tmpdir, "telemetry.json")
            hist_path = os.path.join(tmpdir, "chat_history.json")
            tracker = TelemetryTracker(tel_path)
            tracker.record_event("rag_query", "chat", {"dalal_flagged": True, "savings_bdt": 4975, "mode": "Gemini"})
            tracker.record_event("vision_audit", "vision", {"doc_type": "nid"})

            base_dir = os.path.dirname(self.data_dir)
            snap = collect_live_system_snapshot(base_dir, tel_path, hist_path, self.data_dir)
            self.assertGreaterEqual(snap["kpis"]["queries"], 1)
            self.assertGreaterEqual(snap["kpis"]["dalal_alerts"], 1)
            self.assertGreaterEqual(snap["kpis"]["savings_bdt"], 4975)
            self.assertGreaterEqual(snap["kpis"]["vision_audits"], 1)
            self.assertEqual(snap["kpis"]["services_covered"], 3)

    def test_mcp_server_inventory_and_stdio_roundtrip(self):
        """Verifies real MCP stdio handshake, tool invocation, and resource read."""
        inv = get_mcp_inventory()
        self.assertEqual(inv["server_name"], "nagorik-ai")
        self.assertEqual(inv["tools_count"], 6)
        self.assertEqual(inv["resources_count"] + inv["resource_templates_count"], 4)
        self.assertEqual(inv["prompts_count"], 2)

        with tempfile.TemporaryDirectory() as tmpdir:
            bridge = MCPClientBridge(telemetry_path=os.path.join(tmpdir, "tel.json"))
            hs = bridge.inspect_server_sync()
            self.assertEqual(hs["status"], "connected")
            self.assertEqual(hs["total_endpoints"], 12)

            tool_res = bridge.call_tool_sync(
                "get_statutory_fees",
                {"service_id": "land_mutation"},
            )
            self.assertFalse(tool_res["is_error"])
            self.assertEqual(tool_res["result"]["service_id"], "land_mutation")

            hotlines = bridge.read_resource_sync("nagorik://hotlines")
            self.assertIn("106", hotlines["content"])


if __name__ == "__main__":
    unittest.main()
