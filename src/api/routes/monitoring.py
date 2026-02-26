from __future__ import annotations

from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from src.database.session import get_db
from src.schemas.monitoring import DealMonitoringRead, MonitoringAlertRead, PortfolioMonitoringRead
from src.services.monitoring_service import MonitoringService
from src.tasks.jobs import monitor_portfolio_risk_task

router = APIRouter()
monitoring_service = MonitoringService()


@router.get("/deals/{deal_id}", response_model=DealMonitoringRead)
async def get_deal_monitoring_snapshot(
    deal_id: int,
    db: AsyncSession = Depends(get_db),
) -> DealMonitoringRead:
    try:
        payload = await monitoring_service.deal_monitoring_snapshot(db, deal_id=deal_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return DealMonitoringRead(**payload)


@router.get("/portfolio", response_model=PortfolioMonitoringRead)
async def get_portfolio_monitoring_snapshot(
    db: AsyncSession = Depends(get_db),
) -> PortfolioMonitoringRead:
    payload = await monitoring_service.portfolio_monitoring_snapshot(db)
    return PortfolioMonitoringRead(**payload)


@router.get("/alerts", response_model=list[MonitoringAlertRead])
async def list_monitoring_alerts(
    deal_id: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[MonitoringAlertRead]:
    return await monitoring_service.list_alerts(db, deal_id=deal_id)


class RunAlertsResponse(BaseModel):
    queued: bool
    task_id: str | None = None
    summary: dict | None = None


@router.post("/alerts/run", response_model=RunAlertsResponse)
async def run_monitoring_alerts(
    use_async_worker: bool = Query(default=False),
) -> RunAlertsResponse:
    if use_async_worker:
        async_result = monitor_portfolio_risk_task.delay()
        return RunAlertsResponse(queued=True, task_id=async_result.id)

    summary = await run_in_threadpool(monitor_portfolio_risk_task)
    return RunAlertsResponse(queued=False, summary=summary)
