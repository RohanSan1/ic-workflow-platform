from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import Deal, DealStatus, Task
from src.services.audit_service import log_audit_event
from src.workflows.state_machine import DealWorkflowEngine


class WorkflowService:
    def __init__(self) -> None:
        self.engine = DealWorkflowEngine()

    async def transition_deal(
        self,
        db: AsyncSession,
        *,
        deal: Deal,
        target_status: DealStatus,
        actor: str,
        reason: str | None = None,
    ) -> Deal:
        if not self.engine.can_transition(deal.status, target_status):
            raise ValueError(f"Invalid transition: {deal.status.value} -> {target_status.value}")

        previous_status = deal.status
        deal.status = target_status
        deal.current_stage = target_status.value

        for template in self.engine.next_tasks(target_status):
            db.add(
                Task(
                    deal_id=deal.id,
                    task_type=template.task_type,
                    task_name=template.task_name,
                    description=template.description,
                    priority=template.priority,
                    status="pending",
                    due_date=self.engine.due_date(template.due_in_hours),
                )
            )

        await db.commit()
        await db.refresh(deal)

        await log_audit_event(
            db,
            entity_type="deal",
            entity_id=deal.id,
            action="status_transition",
            user=actor,
            before_state={"status": previous_status.value},
            after_state={"status": deal.status.value, "reason": reason},
        )

        return deal
