from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_db
from src.schemas.monitoring import DealMonitoringRead, PortfolioMonitoringRead
from src.services.monitoring_service import MonitoringService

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
