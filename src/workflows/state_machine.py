from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from src.core.config import get_settings
from src.models.database import DealStatus, TaskPriority


@dataclass(frozen=True)
class TaskTemplate:
    task_type: str
    task_name: str
    description: str
    priority: TaskPriority
    due_in_hours: int


class DealWorkflowEngine:
    """Encodes allowed transitions and task templates per stage."""

    transitions: dict[DealStatus, set[DealStatus]] = {
        DealStatus.SUBMITTED: {DealStatus.ANALYST_REVIEW, DealStatus.ON_HOLD},
        DealStatus.ANALYST_REVIEW: {DealStatus.RISK_REVIEW, DealStatus.ON_HOLD, DealStatus.REJECTED},
        DealStatus.RISK_REVIEW: {DealStatus.LEGAL_REVIEW, DealStatus.ON_HOLD, DealStatus.REJECTED},
        DealStatus.LEGAL_REVIEW: {DealStatus.IC_PENDING, DealStatus.ON_HOLD, DealStatus.REJECTED},
        DealStatus.IC_PENDING: {DealStatus.APPROVED, DealStatus.REJECTED, DealStatus.ON_HOLD},
        DealStatus.ON_HOLD: {
            DealStatus.ANALYST_REVIEW,
            DealStatus.RISK_REVIEW,
            DealStatus.LEGAL_REVIEW,
            DealStatus.IC_PENDING,
            DealStatus.REJECTED,
        },
        DealStatus.APPROVED: set(),
        DealStatus.REJECTED: set(),
    }

    def __init__(self) -> None:
        settings = get_settings()
        self.stage_task_templates: dict[DealStatus, list[TaskTemplate]] = {
            DealStatus.ANALYST_REVIEW: [
                TaskTemplate(
                    task_type="document_review",
                    task_name="Analyst document and market review",
                    description="Review submitted package, validate assumptions, and summarize key value drivers.",
                    priority=TaskPriority.HIGH,
                    due_in_hours=settings.sla_analyst_review,
                ),
                TaskTemplate(
                    task_type="thesis_draft",
                    task_name="Draft investment thesis",
                    description="Produce first-pass investment thesis with key opportunities and risks.",
                    priority=TaskPriority.MEDIUM,
                    due_in_hours=settings.sla_analyst_review,
                ),
            ],
            DealStatus.RISK_REVIEW: [
                TaskTemplate(
                    task_type="risk_assessment",
                    task_name="Risk and scenario analysis",
                    description="Assess downside scenarios, concentration exposure, and execution risk.",
                    priority=TaskPriority.HIGH,
                    due_in_hours=settings.sla_risk_review,
                )
            ],
            DealStatus.LEGAL_REVIEW: [
                TaskTemplate(
                    task_type="legal_review",
                    task_name="Legal diligence checklist",
                    description="Review legal documents, terms, and unresolved legal contingencies.",
                    priority=TaskPriority.HIGH,
                    due_in_hours=settings.sla_legal_review,
                )
            ],
            DealStatus.IC_PENDING: [
                TaskTemplate(
                    task_type="ic_memo",
                    task_name="Prepare IC memo and vote package",
                    description="Compile final investment memo with recommendation and approval conditions.",
                    priority=TaskPriority.URGENT,
                    due_in_hours=settings.sla_ic_decision,
                )
            ],
        }

    def can_transition(self, current_status: DealStatus, target_status: DealStatus) -> bool:
        return target_status in self.transitions.get(current_status, set())

    def next_tasks(self, status: DealStatus) -> list[TaskTemplate]:
        return self.stage_task_templates.get(status, [])

    @staticmethod
    def due_date(hours: int) -> datetime:
        return datetime.utcnow() + timedelta(hours=hours)
