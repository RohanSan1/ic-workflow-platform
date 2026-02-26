from __future__ import annotations

import asyncio
from datetime import datetime

from celery import shared_task
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.models.database import Document, Task

settings = get_settings()


def _sync_db_url() -> str:
    url = settings.database_url
    if url.startswith("postgresql+asyncpg"):
        return url.replace("+asyncpg", "")
    if url.startswith("sqlite+aiosqlite"):
        return url.replace("+aiosqlite", "")
    return url


@shared_task(name="src.tasks.jobs.process_document_task")
def process_document_task(document_id: int) -> dict:
    from src.database.session import AsyncSessionLocal
    from src.services.document_service import DocumentService

    async def _run() -> dict:
        async with AsyncSessionLocal() as db:
            service = DocumentService()
            document = await service.process_document(db, document_id)
            return {
                "document_id": document.id,
                "status": document.processing_status,
                "processed": document.is_processed,
            }

    return asyncio.run(_run())


@shared_task(name="src.tasks.jobs.monitor_sla_task")
def monitor_sla_task() -> dict:
    engine = create_engine(_sync_db_url())
    marked_overdue = 0

    with Session(engine) as session:
        pending_tasks = session.execute(
            select(Task).where(Task.status.in_(["pending", "in_progress"]), Task.due_date.is_not(None), Task.is_overdue.is_(False))
        ).scalars()

        now = datetime.utcnow()
        for task in pending_tasks:
            if task.due_date and task.due_date < now:
                task.is_overdue = True
                marked_overdue += 1

        session.commit()

    return {"marked_overdue": marked_overdue, "checked_at": datetime.utcnow().isoformat()}
