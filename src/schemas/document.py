from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel

from src.models.database import DocumentType
from src.schemas.common import ORMModel


class DocumentRead(ORMModel):
    id: int
    deal_id: int
    filename: str
    file_path: str
    file_size: int | None = None
    file_type: str | None = None
    document_type: DocumentType | None = None
    is_processed: bool
    processing_status: str | None = None
    raw_text: str | None = None
    structured_data: dict[str, Any] | None = None
    uploaded_at: datetime
    uploaded_by: str | None = None


class DocumentUpdate(BaseModel):
    document_type: DocumentType | None = None
    processing_status: str | None = None
    is_processed: bool | None = None
    raw_text: str | None = None
    structured_data: dict[str, Any] | None = None
