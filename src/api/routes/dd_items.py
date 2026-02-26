from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor, get_actor_role
from src.database.session import get_db
from src.models.database import DDItem
from src.schemas.dd_item import DDItemCreate, DDItemRead, DDItemUpdate
from src.services.audit_service import log_audit_event

router = APIRouter()


@router.post("", response_model=DDItemRead, status_code=status.HTTP_201_CREATED)
async def create_dd_item(
    payload: DDItemCreate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> DDItem:
    item = DDItem(**payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)

    await log_audit_event(
        db,
        entity_type="dd_item",
        entity_id=item.id,
        action="created",
        user=actor,
        user_role=actor_role,
    )
    return item


@router.get("", response_model=list[DDItemRead])
async def list_dd_items(
    deal_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
) -> list[DDItem]:
    result = await db.execute(
        select(DDItem).where(DDItem.deal_id == deal_id).order_by(desc(DDItem.created_at))
    )
    return list(result.scalars().all())


@router.patch("/{item_id}", response_model=DDItemRead)
async def update_dd_item(
    item_id: int,
    payload: DDItemUpdate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> DDItem:
    item = await db.get(DDItem, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DD item not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)

    await db.commit()
    await db.refresh(item)

    await log_audit_event(
        db,
        entity_type="dd_item",
        entity_id=item.id,
        action="updated",
        user=actor,
        user_role=actor_role,
        after_state={"status": item.status, "completion_percentage": item.completion_percentage},
    )
    return item
