from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor, get_actor_role
from src.database.session import get_db
from src.models.database import Deal
from src.schemas.deal import DealCreate, DealRead, DealUpdate
from src.services.audit_service import log_audit_event

router = APIRouter()


@router.post("", response_model=DealRead, status_code=status.HTTP_201_CREATED)
async def create_deal(
    payload: DealCreate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> Deal:
    deal = Deal(**payload.model_dump(exclude_none=True))
    db.add(deal)
    await db.commit()
    await db.refresh(deal)

    await log_audit_event(
        db,
        entity_type="deal",
        entity_id=deal.id,
        action="created",
        user=actor,
        user_role=actor_role,
        after_state={"deal_name": deal.deal_name, "status": deal.status.value},
    )
    return deal


@router.get("", response_model=list[DealRead])
async def list_deals(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> list[Deal]:
    result = await db.execute(select(Deal).order_by(desc(Deal.created_at)).offset(offset).limit(limit))
    return list(result.scalars().all())


@router.get("/{deal_id}", response_model=DealRead)
async def get_deal(deal_id: int, db: AsyncSession = Depends(get_db)) -> Deal:
    deal = await db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")
    return deal


@router.patch("/{deal_id}", response_model=DealRead)
async def update_deal(
    deal_id: int,
    payload: DealUpdate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> Deal:
    deal = await db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    before_state: dict[str, Any] = {
        "status": deal.status.value,
        "priority": deal.priority.value,
        "current_stage": deal.current_stage,
    }

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(deal, field, value)

    await db.commit()
    await db.refresh(deal)

    await log_audit_event(
        db,
        entity_type="deal",
        entity_id=deal.id,
        action="updated",
        user=actor,
        user_role=actor_role,
        before_state=before_state,
        after_state={"status": deal.status.value, "priority": deal.priority.value, "current_stage": deal.current_stage},
    )
    return deal


@router.delete("/{deal_id}", status_code=status.HTTP_204_NO_CONTENT, response_model=None)
async def delete_deal(
    deal_id: int,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> Response:
    deal = await db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    await db.delete(deal)
    await db.commit()

    await log_audit_event(
        db,
        entity_type="deal",
        entity_id=deal_id,
        action="deleted",
        user=actor,
        user_role=actor_role,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
