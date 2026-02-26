from __future__ import annotations

from pathlib import Path
from typing import Any

import pdfplumber
import pytesseract
from docx import Document as DocxDocument
from loguru import logger
from pdf2image import convert_from_path
from pptx import Presentation


class DocumentExtractor:
    """Extract text from multiple file formats."""

    def extract_text(self, file_path: str, file_type: str) -> dict[str, Any]:
        extractors = {
            "pdf": self._extract_pdf,
            "pptx": self._extract_pptx,
            "ppt": self._extract_pptx,
            "docx": self._extract_docx,
            "doc": self._extract_docx,
            "txt": self._extract_txt,
            "csv": self._extract_txt,
        }

        extractor = extractors.get(file_type.lower())
        if extractor is None:
            raise ValueError(f"No extractor available for {file_type}")

        try:
            return extractor(file_path)
        except Exception as exc:
            logger.exception("Extraction failed for %s", file_path)
            return {"text": "", "pages": 0, "error": str(exc)}

    def _extract_pdf(self, file_path: str) -> dict[str, Any]:
        text_content: list[str] = []
        has_text = False

        with pdfplumber.open(file_path) as pdf:
            page_count = len(pdf.pages)
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    has_text = True
                text_content.append(page_text)

        if not has_text:
            logger.info("No embedded text found, using OCR for %s", file_path)
            text_content = self._ocr_pdf(file_path)
            method = "ocr"
        else:
            method = "text"

        return {
            "text": "\n\n".join(text_content),
            "pages": len(text_content),
            "extraction_method": method,
        }

    def _ocr_pdf(self, file_path: str) -> list[str]:
        images = convert_from_path(file_path)
        return [pytesseract.image_to_string(image) for image in images]

    def _extract_pptx(self, file_path: str) -> dict[str, Any]:
        presentation = Presentation(file_path)
        slide_blocks: list[str] = []

        for slide in presentation.slides:
            lines: list[str] = []
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    lines.append(shape.text)
                if getattr(shape, "has_table", False):
                    for row in shape.table.rows:
                        lines.append(" | ".join(cell.text for cell in row.cells))
            slide_blocks.append("\n".join(lines))

        return {
            "text": "\n\n--- Slide Break ---\n\n".join(slide_blocks),
            "pages": len(presentation.slides),
            "extraction_method": "pptx",
        }

    def _extract_docx(self, file_path: str) -> dict[str, Any]:
        document = DocxDocument(file_path)
        paragraphs = [para.text for para in document.paragraphs if para.text.strip()]
        table_rows: list[str] = []

        for table in document.tables:
            for row in table.rows:
                table_rows.append(" | ".join(cell.text for cell in row.cells))

        combined = paragraphs + table_rows
        return {
            "text": "\n\n".join(combined),
            "pages": len(document.sections) or 1,
            "extraction_method": "docx",
        }

    def _extract_txt(self, file_path: str) -> dict[str, Any]:
        path = Path(file_path)
        text = path.read_text(encoding="utf-8", errors="ignore")
        return {"text": text, "pages": 1, "extraction_method": "txt"}
