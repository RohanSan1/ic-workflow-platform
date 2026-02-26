from __future__ import annotations

from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor
from src.database.session import get_db
from src.models.database import Deal, DealStatus
from src.schemas.deal import DealRead
from src.services.workflow_service import WorkflowService

router = APIRouter()
workflow_service = WorkflowService()


class TransitionRequest(BaseModel):
    target_status: DealStatus
    reason: str | None = None


@router.post("/deals/{deal_id}/transition", response_model=DealRead)
async def transition_deal(
    deal_id: int,
    payload: TransitionRequest,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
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
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
