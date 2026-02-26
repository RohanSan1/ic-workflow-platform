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
        self.llm_extractor = LLMDataExtractor(
            provider=settings.ai_provider,
            model=settings.ai_model,
            api_key=settings.ai_api_key,
            ollama_base_url=settings.ollama_base_url,
            huggingface_model=settings.huggingface_model,
        )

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

        metrics_payload: dict = {}
        thesis_payload: dict = {}
        if document.raw_text:
            metrics_response = self.llm_extractor.extract_deal_metrics(
                document.raw_text,
                document.document_type.value if document.document_type else "other",
            )
            metrics_payload = metrics_response.get("extracted_data", {})
            thesis_payload = self.llm_extractor.extract_investment_thesis(document.raw_text)

        document.structured_data = {
            "extraction": extraction_result,
            "metrics": metrics_payload,
            "thesis": thesis_payload,
        }
        document.processing_status = "completed"
        document.processing_completed_at = datetime.utcnow()
        document.is_processed = True

        deal = await db.get(Deal, document.deal_id)
        if deal is not None:
            existing = deal.extracted_metrics or {}
            existing[document.filename] = metrics_payload
            deal.extracted_metrics = existing

            if thesis_payload:
                deal.investment_thesis = thesis_payload.get("thesis") or deal.investment_thesis
                if thesis_payload.get("risks"):
                    deal.key_risks = thesis_payload.get("risks")
                if thesis_payload.get("opportunities"):
                    deal.key_opportunities = thesis_payload.get("opportunities")

        await db.commit()
        await db.refresh(document)
        return document

    async def list_documents(self, db: AsyncSession, deal_id: int) -> list[Document]:
        result = await db.execute(select(Document).where(Document.deal_id == deal_id).order_by(Document.uploaded_at.desc()))
        return list(result.scalars().all())

    def document_exists(self, file_path: str) -> bool:
        return Path(file_path).exists()
