from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from loguru import logger

from src.core.config import get_settings


DEFAULT_CHECKLIST: tuple[dict[str, Any], ...] = (
    {
        "category": "Financial",
        "item_name": "Quality of earnings review",
        "description": "Validate revenue recognition, non-recurring items, and normalization adjustments.",
        "required_documents": ["financial_statements"],
        "is_mandatory": True,
    },
    {
        "category": "Legal",
        "item_name": "Corporate and contractual diligence",
        "description": "Review governance docs, material contracts, and pending legal matters.",
        "required_documents": ["legal_docs", "offering_memo"],
        "is_mandatory": True,
    },
    {
        "category": "Operational",
        "item_name": "Operating model resilience",
        "description": "Assess leadership depth, process maturity, and scaling constraints.",
        "required_documents": ["pitch_deck"],
        "is_mandatory": True,
    },
    {
        "category": "ESG",
        "item_name": "ESG and reputational risk screen",
        "description": "Evaluate ESG posture and identify material reputational exposures.",
        "required_documents": ["dd_questionnaire"],
        "is_mandatory": False,
    },
)


class DDChecklistService:
    """Loads DD checklist templates from yaml so firms can tweak items without code edits."""

    def __init__(self, checklist_path: str | None = None) -> None:
        settings = get_settings()
        self.checklist_path = Path(checklist_path or settings.dd_checklist_path)

    def load_templates(self) -> tuple[dict[str, Any], ...]:
        if not self.checklist_path.exists():
            logger.warning("DD checklist file not found at %s, falling back to defaults", self.checklist_path)
            return DEFAULT_CHECKLIST

        try:
            payload = yaml.safe_load(self.checklist_path.read_text(encoding="utf-8")) or {}
        except Exception as exc:
            logger.warning("Failed to parse DD checklist yaml %s, using defaults: %s", self.checklist_path, exc)
            return DEFAULT_CHECKLIST

        items = payload.get("items", []) if isinstance(payload, dict) else []
        normalized: list[dict[str, Any]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("item_name", "")).strip()
            if not name:
                continue
            normalized.append(
                {
                    "category": str(item.get("category", "General")).strip() or "General",
                    "item_name": name,
                    "description": str(item.get("description") or "").strip() or None,
                    "required_documents": item.get("required_documents") or [],
                    "is_mandatory": bool(item.get("is_mandatory", True)),
                }
            )

        return tuple(normalized) if normalized else DEFAULT_CHECKLIST
