from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor, get_actor_role
from src.database.session import get_db
from src.models.database import Deal, DealStatus
from src.schemas.deal import DealRead
from src.services.workflow_service import WorkflowService
from src.workflows.prefect_flows import deal_package_monitoring_flow

router = APIRouter()
workflow_service = WorkflowService()


class TransitionRequest(BaseModel):
    target_status: DealStatus
    reason: str | None = None


class DDBootstrapResponse(BaseModel):
    deal_id: int
    created_items: int
    total_items: int


class PackageMonitoringResponse(BaseModel):
    metrics: dict[str, Any]
    recommended_stage: str


@router.post("/deals/{deal_id}/transition", response_model=DealRead)
async def transition_deal(
    deal_id: int,
    payload: TransitionRequest,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> Deal:
    deal = await db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    try:
        return await workflow_service.transition_deal(
            db,
            deal=deal,
            target_status=payload.target_status,
            actor=actor,
            actor_role=actor_role,
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/deals/{deal_id}/bootstrap-dd", response_model=DDBootstrapResponse, status_code=status.HTTP_201_CREATED)
async def bootstrap_dd_items(
    deal_id: int,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> DDBootstrapResponse:
    try:
        created_items, total_items = await workflow_service.bootstrap_dd_items(
            db, deal_id=deal_id, actor=actor, actor_role=actor_role
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return DDBootstrapResponse(deal_id=deal_id, created_items=created_items, total_items=total_items)


@router.get("/deals/{deal_id}/package-monitoring", response_model=PackageMonitoringResponse)
async def run_package_monitoring_flow(
    deal_id: int,
    db: AsyncSession = Depends(get_db),
) -> PackageMonitoringResponse:
    deal = await db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    result = deal_package_monitoring_flow(deal_id=deal_id)
    return PackageMonitoringResponse(**result)
