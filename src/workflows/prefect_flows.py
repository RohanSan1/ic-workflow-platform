from __future__ import annotations

from prefect import flow, task
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.models.database import Deal, DealStatus, Document

settings = get_settings()


def _sync_db_url() -> str:
    url = settings.database_url
    if url.startswith("postgresql+asyncpg"):
        return url.replace("+asyncpg", "")
    if url.startswith("sqlite+aiosqlite"):
        return url.replace("+aiosqlite", "")
    return url


@task
def collect_deal_documents(deal_id: int) -> list[int]:
    engine = create_engine(_sync_db_url())
    with Session(engine) as session:
        docs = session.execute(select(Document.id).where(Document.deal_id == deal_id)).scalars().all()
    return list(docs)


@task
def compute_package_completeness(deal_id: int) -> dict:
    engine = create_engine(_sync_db_url())
    with Session(engine) as session:
        total_docs = session.execute(select(Document).where(Document.deal_id == deal_id)).scalars().all()
        processed_docs = [doc for doc in total_docs if doc.is_processed]

    total = len(total_docs)
    processed = len(processed_docs)
    completion = (processed / total) if total else 0.0
    return {
        "deal_id": deal_id,
        "total_documents": total,
        "processed_documents": processed,
        "completion": completion,
    }


@task
def suggest_next_stage(metrics: dict) -> str:
    if metrics["completion"] >= 0.8:
        return DealStatus.RISK_REVIEW.value
    if metrics["completion"] >= 0.5:
        return DealStatus.ANALYST_REVIEW.value
    return DealStatus.SUBMITTED.value


@flow(name="deal-package-monitoring-flow")
def deal_package_monitoring_flow(deal_id: int) -> dict:
    _ = collect_deal_documents(deal_id)
    metrics = compute_package_completeness(deal_id)
    recommendation = suggest_next_stage(metrics)
    return {"metrics": metrics, "recommended_stage": recommendation}
