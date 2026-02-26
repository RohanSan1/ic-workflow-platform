from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import DDItem, Deal, DealStatus, Document, ICDecision, MonitoringAlert, Task


class MonitoringService:
    async def deal_monitoring_snapshot(self, db: AsyncSession, *, deal_id: int) -> dict[str, Any]:
        deal = await db.get(Deal, deal_id)
        if deal is None:
            raise ValueError(f"Deal {deal_id} not found")

        documents = list(
            (
                await db.execute(select(Document).where(Document.deal_id == deal_id).order_by(desc(Document.uploaded_at)))
            ).scalars()
        )
        dd_items = list((await db.execute(select(DDItem).where(DDItem.deal_id == deal_id))).scalars())
        tasks = list((await db.execute(select(Task).where(Task.deal_id == deal_id))).scalars())
        alerts = list(
            (
                await db.execute(
                    select(MonitoringAlert)
                    .where(MonitoringAlert.deal_id == deal_id, MonitoringAlert.status == "open")
                    .order_by(desc(MonitoringAlert.created_at))
                )
            ).scalars()
        )
        latest_decision = (
            await db.execute(
                select(ICDecision)
                .where(ICDecision.deal_id == deal_id)
                .order_by(desc(ICDecision.meeting_date), desc(ICDecision.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()

        total_docs = len(documents)
        processed_docs = sum(1 for item in documents if item.is_processed)
        total_dd_items = len(dd_items)
        completed_dd_items = sum(
            1
            for item in dd_items
            if (item.status or "").lower() in {"completed", "done"} or (item.completion_percentage or 0) >= 100
        )
        total_tasks = len(tasks)
        completed_tasks = sum(1 for task in tasks if (task.status or "").lower() in {"completed", "done"})
        open_tasks = total_tasks - completed_tasks
        overdue_tasks = [task for task in tasks if task.is_overdue]

        return {
            "deal_id": deal.id,
            "deal_name": deal.deal_name,
            "status": deal.status.value,
            "current_stage": deal.current_stage,
            "documents": {
                "total": total_docs,
                "processed": processed_docs,
                "completion_pct": _ratio(processed_docs, total_docs),
            },
            "dd_items": {
                "total": total_dd_items,
                "completed": completed_dd_items,
                "completion_pct": _ratio(completed_dd_items, total_dd_items),
            },
            "tasks": {
                "total": total_tasks,
                "open": open_tasks,
                "completed": completed_tasks,
                "overdue": len(overdue_tasks),
                "overdue_task_ids": [task.id for task in overdue_tasks],
            },
            "open_alerts": len(alerts),
            "latest_ic_decision": (
                {
                    "id": latest_decision.id,
                    "meeting_date": latest_decision.meeting_date,
                    "decision": latest_decision.decision,
                    "approval_percentage": latest_decision.approval_percentage,
                    "recorded_by": latest_decision.recorded_by,
                }
                if latest_decision
                else None
            ),
            "key_dates": {
                "submitted_date": deal.submitted_date,
                "target_close_date": deal.target_close_date,
                "actual_close_date": deal.actual_close_date,
            },
            "generated_at": datetime.utcnow(),
        }

    async def portfolio_monitoring_snapshot(self, db: AsyncSession) -> dict[str, Any]:
        deals = list((await db.execute(select(Deal))).scalars())
        tasks = list((await db.execute(select(Task))).scalars())
        ic_decisions = list((await db.execute(select(ICDecision))).scalars())

        status_counts: dict[str, int] = {status.value: 0 for status in DealStatus}
        for deal in deals:
            status_counts[deal.status.value] = status_counts.get(deal.status.value, 0) + 1

        total_tasks = len(tasks)
        overdue_tasks = [task for task in tasks if task.is_overdue]
        open_tasks = [task for task in tasks if (task.status or "").lower() not in {"completed", "done"}]

        approved_ids = {deal.id for deal in deals if deal.status == DealStatus.APPROVED}
        approved_deals_at_risk: list[dict[str, Any]] = []
        for deal in deals:
            if deal.id not in approved_ids:
                continue
            deal_overdue = [task.id for task in overdue_tasks if task.deal_id == deal.id]
            if deal_overdue:
                approved_deals_at_risk.append(
                    {
                        "deal_id": deal.id,
                        "deal_name": deal.deal_name,
                        "overdue_task_count": len(deal_overdue),
                        "overdue_task_ids": deal_overdue,
                    }
                )

        now = datetime.utcnow()
        cutoff = now + timedelta(days=30)
        upcoming_closes = [
            {
                "deal_id": deal.id,
                "deal_name": deal.deal_name,
                "target_close_date": deal.target_close_date,
                "status": deal.status.value,
            }
            for deal in deals
            if deal.target_close_date is not None and now <= deal.target_close_date <= cutoff
        ]

        deal_ids_with_decisions = {decision.deal_id for decision in ic_decisions}
        deals_without_decisions = [
            {
                "deal_id": deal.id,
                "deal_name": deal.deal_name,
                "status": deal.status.value,
                "current_stage": deal.current_stage,
            }
            for deal in deals
            if deal.id not in deal_ids_with_decisions and deal.status in {DealStatus.IC_PENDING, DealStatus.APPROVED, DealStatus.REJECTED}
        ]

        return {
            "generated_at": now,
            "total_deals": len(deals),
            "status_counts": status_counts,
            "task_health": {
                "total": total_tasks,
                "open": len(open_tasks),
                "overdue": len(overdue_tasks),
            },
            "approved_deals_at_risk": approved_deals_at_risk,
            "upcoming_closes_30d": sorted(upcoming_closes, key=lambda item: item["target_close_date"] or now),
            "deals_without_ic_decision_count": len(deals_without_decisions),
            "deals_without_ic_decision": deals_without_decisions,
        }

    async def list_alerts(self, db: AsyncSession, *, deal_id: int | None = None) -> list[MonitoringAlert]:
        statement = select(MonitoringAlert).order_by(desc(MonitoringAlert.created_at))
        if deal_id is not None:
            statement = statement.where(MonitoringAlert.deal_id == deal_id)
        result = await db.execute(statement)
        return list(result.scalars().all())

    async def create_alert(
        self,
        db: AsyncSession,
        *,
        title: str,
        message: str,
        severity: str = "medium",
        source: str = "monitoring",
        deal_id: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> MonitoringAlert:
        alert = MonitoringAlert(
            deal_id=deal_id,
            severity=severity,
            title=title,
            message=message,
            source=source,
            status="open",
            details=details or {},
        )
        db.add(alert)
        await db.commit()
        await db.refresh(alert)
        return alert


def _ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return numerator / denominator
