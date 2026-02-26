from __future__ import annotations

import asyncio
from datetime import datetime

from celery import shared_task
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.models.database import Deal, DealStatus, MonitoringAlert, Task
from src.services.notification_service import NotificationService

settings = get_settings()


def _sync_db_url() -> str:
    url = settings.database_url
    if url.startswith("postgresql+asyncpg"):
        return url.replace("+asyncpg", "")
    if url.startswith("sqlite+aiosqlite"):
        return url.replace("+aiosqlite", "")
    return url


def summarize_portfolio_risk(*, deals: list[Deal], tasks: list[Task]) -> dict:
    overdue_tasks = [task for task in tasks if task.is_overdue]
    approved_deal_ids = {deal.id for deal in deals if deal.status == DealStatus.APPROVED}
    approved_deal_ids_at_risk = sorted({task.deal_id for task in overdue_tasks if task.deal_id in approved_deal_ids})

    return {
        "total_deals": len(deals),
        "total_tasks": len(tasks),
        "overdue_tasks": len(overdue_tasks),
        "approved_deals_with_overdue": len(approved_deal_ids_at_risk),
        "approved_deal_ids_at_risk": approved_deal_ids_at_risk,
    }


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


@shared_task(name="src.tasks.jobs.monitor_portfolio_risk_task")
def monitor_portfolio_risk_task() -> dict:
    engine = create_engine(_sync_db_url())
    with Session(engine) as session:
        deals = list(session.execute(select(Deal)).scalars())
        tasks = list(session.execute(select(Task)).scalars())

    summary = summarize_portfolio_risk(deals=deals, tasks=tasks)
    summary["checked_at"] = datetime.utcnow().isoformat()

    with Session(engine) as session:
        if summary["overdue_tasks"] > 0:
            existing_alert = session.execute(
                select(MonitoringAlert).where(
                    MonitoringAlert.source == "portfolio_risk_auto",
                    MonitoringAlert.status == "open",
                )
            ).scalar_one_or_none()

            message = (
                f"{summary['overdue_tasks']} overdue task(s) and "
                f"{summary['approved_deals_with_overdue']} approved deal(s) at risk."
            )

            if existing_alert is None:
                session.add(
                    MonitoringAlert(
                        deal_id=None,
                        severity="high",
                        title="Portfolio Risk Alert",
                        message=message,
                        source="portfolio_risk_auto",
                        status="open",
                        details=summary,
                    )
                )
            else:
                existing_alert.message = message
                existing_alert.details = summary
            session.commit()

    notifier = NotificationService()
    text = (
        "Portfolio monitoring alert: "
        f"{summary['overdue_tasks']} overdue task(s), "
        f"{summary['approved_deals_with_overdue']} approved deal(s) at risk."
    )

    if summary["overdue_tasks"] > 0 and settings.monitoring_alert_email:
        notifier.send_email(
            settings.monitoring_alert_email,
            "IC Workflow Portfolio Risk Alert",
            text,
        )

    if summary["overdue_tasks"] > 0:
        asyncio.run(notifier.send_webhook(text=text, metadata=summary))
    return summary
