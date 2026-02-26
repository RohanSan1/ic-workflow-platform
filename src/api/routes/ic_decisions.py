from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor
from src.database.session import get_db
from src.models.database import Deal, DealStatus, ICDecision
from src.schemas.ic_decision import ICDecisionCreate, ICDecisionRead
from src.services.audit_service import log_audit_event

router = APIRouter()


def compute_approval_percentage(vote_results: dict[str, str]) -> float:
    if not vote_results:
        return 0.0
    approvals = sum(1 for vote in vote_results.values() if vote.lower() in {"approve", "approved", "yes"})
    return approvals / len(vote_results)


@router.post("", response_model=ICDecisionRead, status_code=status.HTTP_201_CREATED)
async def create_ic_decision(
    payload: ICDecisionCreate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
) -> ICDecision:
    deal = await db.get(Deal, payload.deal_id)
    if deal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    approval_percentage = compute_approval_percentage(payload.vote_results)
    decision = ICDecision(
        **payload.model_dump(),
        approval_percentage=approval_percentage,
    )
    db.add(decision)

    normalized = (payload.decision or "").lower()
    if normalized in {"approved", "approve"}:
        deal.status = DealStatus.APPROVED
    elif normalized in {"rejected", "reject"}:
        deal.status = DealStatus.REJECTED
    else:
        deal.status = DealStatus.IC_PENDING

    deal.current_stage = deal.status.value

    await db.commit()
    await db.refresh(decision)

    await log_audit_event(
        db,
        entity_type="ic_decision",
        entity_id=decision.id,
        action="recorded",
        user=actor,
        after_state={
            "decision": decision.decision,
            "approval_percentage": decision.approval_percentage,
            "deal_status": deal.status.value,
        },
    )
    return decision


@router.get("", response_model=list[ICDecisionRead])
async def list_ic_decisions(
    deal_id: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[ICDecision]:
    statement = select(ICDecision)
    if deal_id is not None:
        statement = statement.where(ICDecision.deal_id == deal_id)
    result = await db.execute(statement.order_by(desc(ICDecision.created_at)))
    return list(result.scalars().all())
