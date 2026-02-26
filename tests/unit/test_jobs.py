from __future__ import annotations

from src.models.database import Deal, DealStatus, Task
from src.tasks.jobs import summarize_portfolio_risk


def test_summarize_portfolio_risk_counts_overdue_and_approved_exposure() -> None:
    deals = [
        Deal(id=1, deal_name="Approved Deal", target_name="A", status=DealStatus.APPROVED),
        Deal(id=2, deal_name="Review Deal", target_name="B", status=DealStatus.ANALYST_REVIEW),
    ]
    tasks = [
        Task(id=10, deal_id=1, task_name="Overdue approved", is_overdue=True, status="in_progress"),
        Task(id=11, deal_id=2, task_name="Overdue review", is_overdue=True, status="pending"),
        Task(id=12, deal_id=1, task_name="Completed", is_overdue=False, status="completed"),
    ]

    summary = summarize_portfolio_risk(deals=deals, tasks=tasks)

    assert summary["total_deals"] == 2
    assert summary["total_tasks"] == 3
    assert summary["overdue_tasks"] == 2
    assert summary["approved_deals_with_overdue"] == 1
    assert summary["approved_deal_ids_at_risk"] == [1]
