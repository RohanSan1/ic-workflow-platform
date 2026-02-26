from __future__ import annotations

from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.document_processing.extractors import DocumentExtractor
from src.document_processing.ingestion import DocumentIngestionService
from src.extraction.llm_extractor import LLMDataExtractor
from src.models.database import Deal, Document, DocumentType


class DocumentService:
    def __init__(self) -> None:
        settings = get_settings()
        self.ingestion = DocumentIngestionService(settings.local_storage_path)
        self.extractor = DocumentExtractor()
        self.llm_extractor = LLMDataExtractor(settings.openai_api_key, settings.openai_model)

    async def upload_document(
        self,
        db: AsyncSession,
        *,
        deal_id: int,
        filename: str,
        file,
        document_type: DocumentType | None,
        uploaded_by: str | None,
    ) -> Document:
        deal = await db.get(Deal, deal_id)
        if deal is None:
            raise ValueError(f"Deal {deal_id} not found")

        metadata = self.ingestion.save_document(file, filename, deal_id)

        document = Document(
            deal_id=deal_id,
            filename=metadata["filename"],
            file_path=metadata["file_path"],
            file_size=metadata["file_size"],
            file_type=metadata["file_type"],
            document_type=document_type,
            processing_status="pending",
            uploaded_by=uploaded_by,
        )
        db.add(document)
        await db.commit()
        await db.refresh(document)
        return document

    async def process_document(self, db: AsyncSession, document_id: int) -> Document:
        document = await db.get(Document, document_id)
        if document is None:
            raise ValueError(f"Document {document_id} not found")

        document.processing_status = "processing"
        document.processing_started_at = datetime.utcnow()
        await db.commit()

        extraction_result = self.extractor.extract_text(document.file_path, document.file_type or "")
        document.raw_text = extraction_result.get("text")

        llm_structured = {}
        if document.raw_text:
            llm_response = self.llm_extractor.extract_deal_metrics(
                document.raw_text,
                document.document_type.value if document.document_type else "other",
            )
            llm_structured = llm_response.get("extracted_data", {})

        document.structured_data = {
            "extraction": extraction_result,
            "metrics": llm_structured,
        }
        document.processing_status = "completed"
        document.processing_completed_at = datetime.utcnow()
        document.is_processed = True

        # Roll up extracted metrics into the parent deal.
        deal = await db.get(Deal, document.deal_id)
        if deal is not None:
            existing = deal.extracted_metrics or {}
            metrics_key = document.filename
            existing[metrics_key] = llm_structured
            deal.extracted_metrics = existing

        await db.commit()
        await db.refresh(document)
        return document

    async def list_documents(self, db: AsyncSession, deal_id: int) -> list[Document]:
        result = await db.execute(select(Document).where(Document.deal_id == deal_id).order_by(Document.uploaded_at.desc()))
        return list(result.scalars().all())

    def document_exists(self, file_path: str) -> bool:
        return Path(file_path).exists()
