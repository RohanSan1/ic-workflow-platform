from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor, get_actor_role
from src.database.session import get_db
from src.models.database import Document, DocumentType
from src.schemas.document import DocumentRead
from src.services.audit_service import log_audit_event
from src.services.document_service import DocumentService
from src.tasks.jobs import process_document_task

router = APIRouter()
service = DocumentService()


@router.post("/upload", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    deal_id: int = Form(...),
    document_type: DocumentType | None = Form(default=None),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> DocumentRead:
    try:
        document = await service.upload_document(
            db,
            deal_id=deal_id,
            filename=file.filename,
            file=file.file,
            document_type=document_type,
            uploaded_by=actor,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await log_audit_event(
        db,
        entity_type="document",
        entity_id=document.id,
        action="uploaded",
        user=actor,
        user_role=actor_role,
        after_state={"filename": document.filename, "document_type": document.document_type.value if document.document_type else None},
    )

    return document


@router.get("", response_model=list[DocumentRead])
async def list_documents(
    deal_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentRead]:
    return await service.list_documents(db, deal_id)


@router.post("/{document_id}/process", response_model=DocumentRead)
async def process_document(
    document_id: int,
    use_async_worker: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> DocumentRead:
    if use_async_worker:
        document = await db.get(Document, document_id)
        if document is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

        process_document_task.delay(document_id)
        document.processing_status = "queued"
        await db.commit()
        await db.refresh(document)

        await log_audit_event(
            db,
            entity_type="document",
            entity_id=document.id,
            action="queued_for_processing",
            user=actor,
            user_role=actor_role,
            after_state={"queued_at": datetime.utcnow().isoformat()},
        )
        return document

    try:
        document = await service.process_document(db, document_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    await log_audit_event(
        db,
        entity_type="document",
        entity_id=document.id,
        action="processed",
        user=actor,
        user_role=actor_role,
        after_state={"processed_at": datetime.utcnow().isoformat(), "status": document.processing_status},
    )
    return document
