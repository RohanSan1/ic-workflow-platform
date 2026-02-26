from __future__ import annotations

from src.models.database import DealStatus
from src.workflows.state_machine import DealWorkflowEngine


def test_transition_matrix_allows_expected_path() -> None:
    engine = DealWorkflowEngine()

    assert engine.can_transition(DealStatus.SUBMITTED, DealStatus.ANALYST_REVIEW)
    assert engine.can_transition(DealStatus.ANALYST_REVIEW, DealStatus.RISK_REVIEW)
    assert engine.can_transition(DealStatus.RISK_REVIEW, DealStatus.LEGAL_REVIEW)
    assert engine.can_transition(DealStatus.LEGAL_REVIEW, DealStatus.IC_PENDING)
    assert engine.can_transition(DealStatus.IC_PENDING, DealStatus.APPROVED)


def test_transition_matrix_blocks_invalid_jump() -> None:
    engine = DealWorkflowEngine()

    assert not engine.can_transition(DealStatus.SUBMITTED, DealStatus.APPROVED)
    assert not engine.can_transition(DealStatus.APPROVED, DealStatus.SUBMITTED)


def test_task_templates_exist_for_review_stages() -> None:
    engine = DealWorkflowEngine()

    analyst_tasks = engine.next_tasks(DealStatus.ANALYST_REVIEW)
    ic_tasks = engine.next_tasks(DealStatus.IC_PENDING)

    assert analyst_tasks
    assert ic_tasks
    assert analyst_tasks[0].due_in_hours > 0
