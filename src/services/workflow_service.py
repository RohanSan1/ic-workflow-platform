from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.database import DDItem, Deal, DealStatus, Task
from src.services.audit_service import log_audit_event
from src.services.dd_checklist_service import DDChecklistService
from src.workflows.state_machine import DealWorkflowEngine


class WorkflowService:
    def __init__(self) -> None:
        self.engine = DealWorkflowEngine()
        self.checklist = DDChecklistService()

    async def transition_deal(
        self,
        db: AsyncSession,
        *,
        deal: Deal,
        target_status: DealStatus,
        actor: str,
        actor_role: str | None = None,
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
            user_role=actor_role,
            before_state={"status": previous_status.value},
            after_state={"status": deal.status.value, "reason": reason},
        )

        return deal

    async def bootstrap_dd_items(
        self,
        db: AsyncSession,
        *,
        deal_id: int,
        actor: str,
        actor_role: str | None = None,
    ) -> tuple[int, int]:
        deal = await db.get(Deal, deal_id)
        if deal is None:
            raise ValueError(f"Deal {deal_id} not found")

        existing_items_result = await db.execute(select(DDItem).where(DDItem.deal_id == deal_id))
        existing_items: Sequence[DDItem] = list(existing_items_result.scalars().all())
        existing_names = {item.item_name.strip().lower() for item in existing_items}

        created = 0
        for template in self.checklist.load_templates():
            normalized_name = template["item_name"].strip().lower()
            if normalized_name in existing_names:
                continue

            db.add(
                DDItem(
                    deal_id=deal_id,
                    category=template["category"],
                    item_name=template["item_name"],
                    description=template["description"],
                    required_documents=template["required_documents"],
                    is_mandatory=template["is_mandatory"],
                    status="not_started",
                    completion_percentage=0.0,
                )
            )
            created += 1
            existing_names.add(normalized_name)

        await db.commit()

        await log_audit_event(
            db,
            entity_type="dd_item",
            entity_id=deal_id,
            action="bootstrap_checklist",
            user=actor,
            user_role=actor_role,
            after_state={"created_items": created, "total_items": len(existing_names)},
        )

        return created, len(existing_names)
