"""
Persistent Chat History Manager for NagorikAI.
Provides ChatGPT / Gemini style multi-session conversation history,
auto-titling from the first user query, date grouping, and JSON persistence.
"""

import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_CHAT_TITLE = "নতুন কথোপকথন"


class ChatHistoryManager:
    """Manages persistent multi-turn conversation sessions."""

    def __init__(self, storage_path: str):
        self.storage_path = storage_path
        os.makedirs(os.path.dirname(os.path.abspath(storage_path)), exist_ok=True)

    def _load_raw(self) -> Dict[str, Dict[str, Any]]:
        if not os.path.exists(self.storage_path):
            return {}
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            convs = data.get("conversations", {})
            return convs if isinstance(convs, dict) else {}
        except Exception:
            return {}

    def _save_raw(self, conversations: Dict[str, Dict[str, Any]]) -> None:
        try:
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump({"conversations": conversations}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    @staticmethod
    def generate_title(prompt: str, max_len: int = 34) -> str:
        """Creates a concise conversation title from the first user prompt."""
        clean = " ".join((prompt or "").split())
        if not clean:
            return DEFAULT_CHAT_TITLE
        if len(clean) <= max_len:
            return clean
        return clean[: max_len - 1].rstrip() + "…"

    def list_conversations(self) -> List[Dict[str, Any]]:
        """Returns all conversations sorted newest-first by updated_at."""
        convs = list(self._load_raw().values())
        convs.sort(key=lambda c: c.get("updated_at", ""), reverse=True)
        return convs

    def get_conversation(self, conv_id: str) -> Optional[Dict[str, Any]]:
        """Fetches a single conversation by ID."""
        if not conv_id:
            return None
        return self._load_raw().get(conv_id)

    def create_conversation(self, title: str = DEFAULT_CHAT_TITLE) -> Dict[str, Any]:
        """Creates and persists a new conversation session."""
        now_iso = datetime.now().isoformat(timespec="seconds")
        conv_id = uuid.uuid4().hex[:12]
        conv = {
            "id": conv_id,
            "title": title,
            "created_at": now_iso,
            "updated_at": now_iso,
            "messages": [],
        }
        convs = self._load_raw()
        convs[conv_id] = conv
        self._save_raw(convs)
        return conv

    def add_message(
        self,
        conv_id: str,
        role: str,
        content: str,
        dalal_alert: Optional[Dict[str, Any]] = None,
        sources: Optional[List[str]] = None,
        mode: Optional[str] = None,
        audio_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Appends a message to a conversation and updates its title/timestamp."""
        convs = self._load_raw()
        conv = convs.get(conv_id)
        if not conv:
            conv = self.create_conversation()
            conv_id = conv["id"]
            convs = self._load_raw()

        now_iso = datetime.now().isoformat(timespec="seconds")
        has_user_msg = any(m.get("role") == "user" for m in conv.get("messages", []))

        msg: Dict[str, Any] = {
            "role": role,
            "content": content,
            "timestamp": now_iso,
        }
        if dalal_alert is not None:
            msg["dalal_alert"] = dalal_alert
        if sources:
            msg["sources"] = sources
        if mode:
            msg["mode"] = mode
        if audio_path:
            msg["audio_path"] = audio_path

        conv.setdefault("messages", []).append(msg)
        conv["updated_at"] = now_iso

        if role == "user" and (not has_user_msg or conv.get("title") == DEFAULT_CHAT_TITLE):
            conv["title"] = self.generate_title(content)

        convs[conv_id] = conv
        self._save_raw(convs)
        return conv

    def delete_conversation(self, conv_id: str) -> None:
        """Removes a single conversation from history."""
        convs = self._load_raw()
        if conv_id in convs:
            del convs[conv_id]
            self._save_raw(convs)

    def clear_all(self) -> None:
        """Clears all saved conversations."""
        self._save_raw({})

    def get_grouped_conversations(self, include_empty: bool = False) -> List[Tuple[str, List[Dict[str, Any]]]]:
        """
        Groups conversations by relative date (Today, Yesterday, Previous 7 Days, Older)
        similar to ChatGPT and Gemini sidebars.
        """
        today = datetime.now().date()
        yesterday = today - timedelta(days=1)
        week_ago = today - timedelta(days=7)

        buckets: Dict[str, List[Dict[str, Any]]] = {
            "আজ (Today)": [],
            "গতকাল (Yesterday)": [],
            "গত ৭ দিন (Previous 7 Days)": [],
            "পূর্ববর্তী (Older)": [],
        }

        for conv in self.list_conversations():
            if not include_empty and not conv.get("messages"):
                continue
            ts_str = conv.get("updated_at") or conv.get("created_at") or ""
            try:
                conv_date = datetime.fromisoformat(ts_str).date()
            except Exception:
                conv_date = today

            if conv_date == today:
                buckets["আজ (Today)"].append(conv)
            elif conv_date == yesterday:
                buckets["গতকাল (Yesterday)"].append(conv)
            elif conv_date >= week_ago:
                buckets["গত ৭ দিন (Previous 7 Days)"].append(conv)
            else:
                buckets["পূর্ববর্তী (Older)"].append(conv)

        return [(label, items) for label, items in buckets.items() if items]
