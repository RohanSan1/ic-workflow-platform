from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor, get_actor_role
from src.database.session import get_db
from src.models.database import Comment
from src.schemas.comment import CommentCreate, CommentRead
from src.services.audit_service import log_audit_event

router = APIRouter()


@router.post("", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
async def create_comment(
    payload: CommentCreate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> Comment:
    comment = Comment(**payload.model_dump())
    db.add(comment)
    await db.commit()
    await db.refresh(comment)

    await log_audit_event(
        db,
        entity_type="comment",
        entity_id=comment.id,
        action="created",
        user=actor,
        user_role=actor_role,
    )
    return comment


@router.get("", response_model=list[CommentRead])
async def list_comments(
    deal_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
) -> list[Comment]:
    result = await db.execute(select(Comment).where(Comment.deal_id == deal_id).order_by(desc(Comment.created_at)))
    return list(result.scalars().all())
