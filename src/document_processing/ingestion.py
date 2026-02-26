from __future__ import annotations

import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO

from loguru import logger


class DocumentIngestionService:
    """Handle document uploads and local storage."""

    def __init__(self, storage_path: str):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.supported_formats = {
            ".pdf",
            ".pptx",
            ".ppt",
            ".docx",
            ".doc",
            ".xlsx",
            ".xls",
            ".txt",
            ".csv",
        }

    def save_document(self, file: BinaryIO, filename: str, deal_id: int) -> dict[str, Any]:
        file_ext = Path(filename).suffix.lower()
        if file_ext not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {file_ext}")

        deal_dir = self.storage_path / f"deal_{deal_id}"
        deal_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = f"{timestamp}_{os.path.basename(filename)}"
        file_path = deal_dir / safe_name

        with open(file_path, "wb") as destination:
            shutil.copyfileobj(file, destination)

        file_size = file_path.stat().st_size
        logger.info("Saved document %s (%s bytes)", safe_name, file_size)

        return {
            "filename": filename,
            "file_path": str(file_path),
            "file_size": file_size,
            "file_type": file_ext.lstrip("."),
            "uploaded_at": datetime.utcnow(),
        }

    def validate_document(self, file_path: str) -> bool:
        try:
            path = Path(file_path)
            return path.exists() and path.stat().st_size > 0
        except Exception as exc:
            logger.error("Document validation failed: %s", exc)
            return False
