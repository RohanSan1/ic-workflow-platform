from __future__ import annotations

from pathlib import Path

from src.services.dd_checklist_service import DDChecklistService


def test_dd_checklist_loads_yaml_templates(tmp_path: Path) -> None:
    config = tmp_path / "dd.yaml"
    config.write_text(
        """
items:
  - category: Financial
    item_name: Working capital quality
    description: Validate receivables aging and inventory reserves.
    required_documents: [financial_statements]
    is_mandatory: true
""".strip(),
        encoding="utf-8",
    )

    service = DDChecklistService(checklist_path=str(config))
    templates = service.load_templates()

    assert len(templates) == 1
    assert templates[0]["item_name"] == "Working capital quality"
    assert templates[0]["is_mandatory"] is True


def test_dd_checklist_falls_back_to_defaults_for_missing_file(tmp_path: Path) -> None:
    service = DDChecklistService(checklist_path=str(tmp_path / "missing.yaml"))
    templates = service.load_templates()

    assert len(templates) >= 1
    assert any(item["item_name"] == "Quality of earnings review" for item in templates)
