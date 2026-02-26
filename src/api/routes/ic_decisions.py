from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor
from src.core.config import get_settings
from src.database.session import get_db
from src.models.database import Deal, DealStatus, ICDecision
from src.schemas.ic_decision import ICDecisionCreate, ICDecisionRead
from src.services.audit_service import log_audit_event

router = APIRouter()
settings = get_settings()


def compute_approval_percentage(vote_results: dict[str, str]) -> float:
    if not vote_results:
        return 0.0
    approvals = sum(1 for vote in vote_results.values() if vote.lower() in {"approve", "approved", "yes"})
    return approvals / len(vote_results)


def determine_ic_decision(
    vote_results: dict[str, str],
    quorum_required: int,
    approval_threshold: float,
) -> tuple[str, float, bool]:
    approval_percentage = compute_approval_percentage(vote_results)
    quorum_met = len(vote_results) >= quorum_required

    if not quorum_met:
        return "deferred", approval_percentage, False
    if approval_percentage >= approval_threshold:
        return "approved", approval_percentage, True
    return "rejected", approval_percentage, True


@router.post("", response_model=ICDecisionRead, status_code=status.HTTP_201_CREATED)
async def create_ic_decision(
    payload: ICDecisionCreate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
) -> ICDecision:
    deal = await db.get(Deal, payload.deal_id)
    if deal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    auto_decision, approval_percentage, quorum_met = determine_ic_decision(
        payload.vote_results,
        settings.ic_quorum_required,
        settings.ic_approval_threshold,
    )

    provided_decision = (payload.decision or "auto").strip().lower()
    allowed = {"approved", "rejected", "deferred", "request_more_info", "auto"}
    if provided_decision not in allowed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid decision value")

    final_decision = auto_decision if provided_decision == "auto" else provided_decision
    if final_decision == "approved" and not quorum_met:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve with quorum not met (required={settings.ic_quorum_required})",
        )

    decision = ICDecision(
        **payload.model_dump(exclude={"decision"}),
        decision=final_decision,
        approval_percentage=approval_percentage,
    )
    db.add(decision)

    normalized = final_decision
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
            "quorum_met": quorum_met,
            "votes_cast": len(payload.vote_results),
            "quorum_required": settings.ic_quorum_required,
            "approval_threshold": settings.ic_approval_threshold,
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
