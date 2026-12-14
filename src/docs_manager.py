"""
Documentation, Pitch Deck, Access Scheduling, and Team Manager for NagorikAI (/docs).
Provides persistent JSON storage, ON/OFF/Scheduled visibility control,
editable Pitch Deck sections, and Pillow auto-resized team member avatars.
"""

import base64
import copy
import io
import json
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont, ImageOps

DHAKA_TZ = ZoneInfo("Asia/Dhaka")
DEFAULT_ADMIN_PASSWORD = "nagorik2026"


def _default_config() -> Dict[str, Any]:
    """Returns initial production configuration for /docs."""
    now_dhaka = datetime.now(DHAKA_TZ)
    start_default = now_dhaka.strftime("%Y-%m-%dT00:00")
    end_default = now_dhaka.replace(year=now_dhaka.year + 1).strftime("%Y-%m-%dT23:59")

    return {
        "access_control": {
            "mode": "ON",  # "ON" | "OFF" | "SCHEDULED"
            "start_at": start_default,
            "end_at": end_default,
            "timezone": "Asia/Dhaka",
            "restricted_title": "Documentation Access Restricted",
            "restricted_message": (
                "This /docs portal is currently restricted by the project administrator. "
                "Please contact the NagorikAI team or sign in with administrator credentials below."
            ),
        },
        "pitch_deck": {
            "hero": {
                "project_name": "NagorikAI (নাগরিক AI)",
                "tagline": "GovCopilot & Dalal-Free Citizen Assistant for Bangladesh Public Services",
                "event_badge": "International AI Builders Congress 2026",
                "track": "GovTech • Public Administrative Transparency • Citizen First",
                "elevator_pitch": (
                    "A strictly grounded, bilingual Bangla & Banglish AI assistant that gives citizens "
                    "exact statutory fees, required documents, pre-submission document audits, and active "
                    "anti-corruption alerts—eliminating reliance on predatory middlemen (dalals)."
                ),
                "live_url": "https://nagorikai.streamlit.app",
                "repo_url": "https://github.com/tr-rahmaan/NagorikAI",
            },
            "sections": [
                {
                    "id": "problem",
                    "number": "01",
                    "title": "The Citizen Problem & Economic Exploitation",
                    "subtitle": "Information asymmetry creates a 2,500% corruption markup",
                    "summary": (
                        "Every year, millions of Bangladeshi citizens require National ID (NID) corrections, "
                        "e-Passports, and Land Mutation (e-Namjari). Complex gazettes and fear of rejection "
                        "push citizens toward unauthorized middlemen (dalals)."
                    ),
                    "bullets": [
                        "Dalals routinely charge ৳5,000–৳30,000 for services capped by law at ৳230–৳4,025 (up to 2,500% markup).",
                        "Rural applicants travel hours to district offices only to be rejected over missing seals or mismatched names.",
                        "Legal circulars are written in dense bureaucratic Bangla, creating a sharp literacy and digital access barrier.",
                    ],
                    "highlight_metric": "Up to 2,500% informal fee markup eliminated",
                },
                {
                    "id": "solution",
                    "number": "02",
                    "title": "The Solution: Dual-Engine Civic Architecture",
                    "subtitle": "Zero-hallucination RAG paired with an active anti-corruption shield",
                    "summary": (
                        "NagorikAI unifies verified government portals into one formal, accessible assistant "
                        "built specifically for Bangla, phonetic Banglish, and spoken Bengali audio."
                    ),
                    "bullets": [
                        "Grounded RAG Engine: Hybrid BM25 + Bengali morphological stemmer retrieves verified gazette chunks with direct portal citations.",
                        "Deterministic Offline Fallback: Guarantees 100% uptime even when external cloud LLM APIs time out or are unreachable.",
                        "Bangla Voice Narration (gTTS): Converts sanitized official instructions into clear Bengali audio for low-literacy accessibility.",
                    ],
                    "highlight_metric": "Zero-hallucination citation policy + Offline resilience",
                },
                {
                    "id": "guardrail",
                    "number": "03",
                    "title": "Dalal-Free Guardrail & Document Pre-Verification",
                    "subtitle": "Real-time extortion detection and pre-flight document inspection",
                    "summary": (
                        "NagorikAI goes beyond passive Q&A by actively protecting citizens' money before they "
                        "pay a broker and auditing their paperwork before they visit an office."
                    ),
                    "bullets": [
                        "DalalDetector scans queries for broker phrases and inflated amounts, displaying exact savings vs. statutory fees.",
                        "Surfaces direct escalation helplines: ACC Anti-Corruption (106), NID (105), e-Passport (16445), Land (16122), Police (999).",
                        "Multimodal Document Vision Inspector checks uploaded NIDs, passport slips, land deeds, and certificates for legibility and resolution.",
                    ],
                    "highlight_metric": "Direct escalation to ACC Hotline 106 & 16122",
                },
                {
                    "id": "impact",
                    "number": "04",
                    "title": "Social Impact & UN SDG Alignment",
                    "subtitle": "Measurable public accountability for 170M+ citizens",
                    "summary": (
                        "Designed as Digital Public Infrastructure (DPI) that restores citizen trust, "
                        "reduces wasted travel, and democratizes public administrative rights."
                    ),
                    "bullets": [
                        "SDG 16 (Peace, Justice & Strong Institutions): Combats petty bribery and enforces statutory fee transparency.",
                        "SDG 10 (Reduced Inequalities): Banglish phonetic understanding + Bangla voice output serve rural and non-technical users.",
                        "SDG 9 (Industry, Innovation & Infrastructure): Lightweight JSON + BM25 architecture runs reliably on minimal cloud compute.",
                    ],
                    "highlight_metric": "Aligned with UN SDGs 16, 10 & 9",
                },
                {
                    "id": "roadmap",
                    "number": "05",
                    "title": "Scalability & National Deployment Roadmap",
                    "subtitle": "Modular knowledge schema engineered for rapid ministry expansion",
                    "summary": (
                        "Adding a new government service requires only a verified JSON gazette file—zero "
                        "model retraining or pipeline rewrites."
                    ),
                    "bullets": [
                        "Phase 1 (Live): NID Correction, e-Passport, and e-Namjari Land Mutation with automated pytest verification.",
                        "Phase 2 (Next): Birth Registration (BRIS), Trade License, and Union Digital Center (UDC) kiosk mode.",
                        "Phase 3 (Scale): Official a2i / National Helpline 333 API integration and district-level analytics.",
                    ],
                    "highlight_metric": "Plug-and-play JSON gazette ingestion",
                },
            ],
        },
        "tech_docs": {
            "architecture_notes": (
                "NagorikAI separates presentation (Streamlit multi-page UI), safety guardrails (DalalDetector), "
                "retrieval (HybridVectorStore with Bengali morphological suffix stemming), LLM synthesis "
                "(Google Gemini with 3.5s ThreadPoolExecutor timeout + deterministic fallback), and live telemetry."
            ),
            "security_notes": (
                "Zero-PII persistence: citizen document uploads are inspected ephemerally and telemetry logs "
                "record only aggregate event counters and sanitized metadata—never user query text or personal IDs."
            ),
        },
        "team": [
            {
                "id": "member_lead",
                "name": "Tamima Rahman Choity",
                "role": "Founder & Lead AI Engineer",
                "email": "trrahmaan@gmail.com",
                "bio": "Architected NagorikAI's grounded RAG engine, Dalal-Free guardrail, multimodal document auditor, and institutional UI.",
                "avatar_uri": "",
            }
        ],
        "updated_at": now_dhaka.isoformat(timespec="seconds"),
    }


def _generate_initials_avatar(name: str, size: int = 240) -> str:
    """Generates a clean institutional monogram PNG data URI for members without an uploaded photo."""
    parts = [p for p in (name or "NA").strip().split() if p]
    initials = (parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper()

    img = Image.new("RGB", (size, size), color=(0, 106, 78))
    draw = ImageDraw.Draw(img)
    # Subtle inner border ring
    draw.rectangle([6, 6, size - 7, size - 7], outline=(167, 243, 208), width=3)

    font = None
    try:
        font = ImageFont.load_default(size=int(size * 0.34))
    except TypeError:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), initials, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (size - tw) / 2 - bbox[0]
    ty = (size - th) / 2 - bbox[1]
    draw.text((tx, ty), initials, fill=(255, 255, 255), font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{encoded}"


def process_team_image(image_bytes: bytes, size: int = 240) -> str:
    """
    Auto-resizes and center-crops any uploaded team image to a uniform square PNG data URI
    so all team cards maintain consistent styling.
    """
    with Image.open(io.BytesIO(image_bytes)) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
            img = bg
        else:
            img = img.convert("RGB")

        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
        fitted = ImageOps.fit(img, (size, size), method=resample)

        buf = io.BytesIO()
        fitted.save(buf, format="PNG", optimize=True)
        encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
        return f"data:image/png;base64,{encoded}"


class DocsManager:
    """Manages /docs configuration, visibility scheduling, pitch deck, and team members."""

    def __init__(self, config_path: str):
        self.config_path = config_path
        os.makedirs(os.path.dirname(os.path.abspath(config_path)), exist_ok=True)
        if not os.path.exists(self.config_path):
            default_cfg = _default_config()
            for m in default_cfg["team"]:
                if not m.get("avatar_uri"):
                    m["avatar_uri"] = _generate_initials_avatar(m["name"])
            self._save(default_cfg)

    def load(self) -> Dict[str, Any]:
        """Loads configuration from disk, merging missing keys safely from defaults."""
        defaults = _default_config()
        if not os.path.exists(self.config_path):
            return defaults
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return defaults
            for key, val in defaults.items():
                if key not in data:
                    data[key] = copy.deepcopy(val)
            for m in data.get("team", []):
                if not m.get("avatar_uri"):
                    m["avatar_uri"] = _generate_initials_avatar(m.get("name", "Member"))
            return data
        except Exception:
            return defaults

    def _save(self, data: Dict[str, Any]) -> None:
        data["updated_at"] = datetime.now(DHAKA_TZ).isoformat(timespec="seconds")
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # Access Control & Date/Time Window Evaluation
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_dt(dt_str: str) -> Optional[datetime]:
        if not dt_str:
            return None
        try:
            dt = datetime.fromisoformat(dt_str.strip())
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=DHAKA_TZ)
            return dt.astimezone(DHAKA_TZ)
        except Exception:
            return None

    def evaluate_access(self, now: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Evaluates whether /docs is currently publicly accessible:
        - OFF -> False
        - ON -> True
        - SCHEDULED -> True iff start_at <= now <= end_at
        """
        cfg = self.load()
        ac = cfg.get("access_control", {})
        mode = str(ac.get("mode", "ON")).upper()

        current = now or datetime.now(DHAKA_TZ)
        if current.tzinfo is None:
            current = current.replace(tzinfo=DHAKA_TZ)
        else:
            current = current.astimezone(DHAKA_TZ)

        now_str = current.strftime("%Y-%m-%d %H:%M BST")

        if mode == "OFF":
            return {
                "allowed": False,
                "mode": "OFF",
                "reason": ac.get("restricted_message", "Documentation is currently disabled."),
                "title": ac.get("restricted_title", "Documentation Access Restricted"),
                "window_label": "Disabled (OFF)",
                "now_str": now_str,
            }

        if mode == "SCHEDULED":
            start_dt = self._parse_dt(ac.get("start_at", ""))
            end_dt = self._parse_dt(ac.get("end_at", ""))
            if not start_dt or not end_dt or start_dt > end_dt:
                return {
                    "allowed": False,
                    "mode": "SCHEDULED",
                    "reason": "Scheduled availability window is invalid or unconfigured.",
                    "title": "Scheduled Window Unavailable",
                    "window_label": "Invalid schedule",
                    "now_str": now_str,
                }
            window_label = f"{start_dt.strftime('%Y-%m-%d %H:%M')} → {end_dt.strftime('%Y-%m-%d %H:%M')} BST"
            in_window = start_dt <= current <= end_dt
            return {
                "allowed": in_window,
                "mode": "SCHEDULED",
                "reason": (
                    f"Publicly available during scheduled window ({window_label})."
                    if in_window
                    else f"Outside scheduled visibility window ({window_label})."
                ),
                "title": ac.get("restricted_title", "Scheduled Visibility Window"),
                "window_label": window_label,
                "now_str": now_str,
            }

        return {
            "allowed": True,
            "mode": "ON",
            "reason": "Publicly accessible",
            "title": "Public",
            "window_label": "Always On (Public)",
            "now_str": now_str,
        }

    def update_access_control(
        self,
        mode: str,
        start_at: str,
        end_at: str,
        restricted_title: str,
        restricted_message: str,
    ) -> None:
        cfg = self.load()
        cfg["access_control"] = {
            "mode": mode.upper() if mode.upper() in ("ON", "OFF", "SCHEDULED") else "ON",
            "start_at": start_at,
            "end_at": end_at,
            "timezone": "Asia/Dhaka",
            "restricted_title": restricted_title.strip() or "Documentation Access Restricted",
            "restricted_message": restricted_message.strip(),
        }
        self._save(cfg)

    # ------------------------------------------------------------------
    # Pitch Deck CRUD
    # ------------------------------------------------------------------
    def update_hero(self, hero_fields: Dict[str, str]) -> None:
        cfg = self.load()
        hero = cfg.setdefault("pitch_deck", {}).setdefault("hero", {})
        for k, v in hero_fields.items():
            hero[k] = v.strip()
        self._save(cfg)

    def update_pitch_section(
        self,
        section_id: str,
        number: str,
        title: str,
        subtitle: str,
        summary: str,
        bullets: List[str],
        highlight_metric: str,
    ) -> None:
        cfg = self.load()
        sections = cfg.setdefault("pitch_deck", {}).setdefault("sections", [])
        for sec in sections:
            if sec.get("id") == section_id:
                sec["number"] = number.strip()
                sec["title"] = title.strip()
                sec["subtitle"] = subtitle.strip()
                sec["summary"] = summary.strip()
                sec["bullets"] = [b.strip() for b in bullets if b.strip()]
                sec["highlight_metric"] = highlight_metric.strip()
                break
        self._save(cfg)

    def add_pitch_section(
        self,
        title: str,
        subtitle: str,
        summary: str,
        bullets: List[str],
        highlight_metric: str,
    ) -> Dict[str, Any]:
        cfg = self.load()
        sections = cfg.setdefault("pitch_deck", {}).setdefault("sections", [])
        next_num = f"{len(sections) + 1:02d}"
        new_sec = {
            "id": f"sec_{uuid.uuid4().hex[:8]}",
            "number": next_num,
            "title": title.strip(),
            "subtitle": subtitle.strip(),
            "summary": summary.strip(),
            "bullets": [b.strip() for b in bullets if b.strip()],
            "highlight_metric": highlight_metric.strip(),
        }
        sections.append(new_sec)
        self._save(cfg)
        return new_sec

    def delete_pitch_section(self, section_id: str) -> None:
        cfg = self.load()
        sections = cfg.setdefault("pitch_deck", {}).setdefault("sections", [])
        cfg["pitch_deck"]["sections"] = [s for s in sections if s.get("id") != section_id]
        self._save(cfg)

    # ------------------------------------------------------------------
    # Team CRUD (Auto-resized uniform avatars)
    # ------------------------------------------------------------------
    def add_team_member(
        self,
        name: str,
        role: str,
        email: str,
        bio: str = "",
        image_bytes: Optional[bytes] = None,
    ) -> Dict[str, Any]:
        cfg = self.load()
        team = cfg.setdefault("team", [])
        avatar_uri = (
            process_team_image(image_bytes)
            if image_bytes
            else _generate_initials_avatar(name)
        )
        member = {
            "id": f"member_{uuid.uuid4().hex[:8]}",
            "name": name.strip(),
            "role": role.strip(),
            "email": email.strip(),
            "bio": bio.strip(),
            "avatar_uri": avatar_uri,
        }
        team.append(member)
        self._save(cfg)
        return member

    def update_team_member(
        self,
        member_id: str,
        name: str,
        role: str,
        email: str,
        bio: str = "",
        image_bytes: Optional[bytes] = None,
    ) -> None:
        cfg = self.load()
        for member in cfg.setdefault("team", []):
            if member.get("id") == member_id:
                member["name"] = name.strip()
                member["role"] = role.strip()
                member["email"] = email.strip()
                member["bio"] = bio.strip()
                if image_bytes:
                    member["avatar_uri"] = process_team_image(image_bytes)
                elif not member.get("avatar_uri"):
                    member["avatar_uri"] = _generate_initials_avatar(name)
                break
        self._save(cfg)

    def delete_team_member(self, member_id: str) -> None:
        cfg = self.load()
        cfg["team"] = [m for m in cfg.get("team", []) if m.get("id") != member_id]
        self._save(cfg)

    # ------------------------------------------------------------------
    # Tech Docs Editable Notes & Admin Password
    # ------------------------------------------------------------------
    def update_tech_docs(self, architecture_notes: str, security_notes: str) -> None:
        cfg = self.load()
        cfg["tech_docs"] = {
            "architecture_notes": architecture_notes.strip(),
            "security_notes": security_notes.strip(),
        }
        self._save(cfg)

    @staticmethod
    def get_admin_password(secrets_obj: Any = None) -> str:
        try:
            if secrets_obj is not None and "DOCS_ADMIN_PASSWORD" in secrets_obj:
                val = str(secrets_obj["DOCS_ADMIN_PASSWORD"]).strip()
                if val:
                    return val
        except Exception:
            pass
        env_val = os.getenv("DOCS_ADMIN_PASSWORD", "").strip()
        return env_val or DEFAULT_ADMIN_PASSWORD
