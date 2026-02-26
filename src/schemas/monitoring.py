from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ProgressSummary(BaseModel):
    total: int
    completion_pct: float
    processed: int | None = None
    completed: int | None = None


class TaskHealthSummary(BaseModel):
    total: int
    open: int
    completed: int
    overdue: int
    overdue_task_ids: list[int] = Field(default_factory=list)


class ICDecisionSnapshot(BaseModel):
    id: int
    meeting_date: datetime
    decision: str | None = None
    approval_percentage: float | None = None
    recorded_by: str | None = None


class DealKeyDates(BaseModel):
    submitted_date: datetime | None = None
    target_close_date: datetime | None = None
    actual_close_date: datetime | None = None


class DealMonitoringRead(BaseModel):
    deal_id: int
    deal_name: str
    status: str
    current_stage: str | None = None
    documents: ProgressSummary
    dd_items: ProgressSummary
    tasks: TaskHealthSummary
    latest_ic_decision: ICDecisionSnapshot | None = None
    key_dates: DealKeyDates
    generated_at: datetime


class PortfolioTaskHealth(BaseModel):
    total: int
    open: int
    overdue: int


class ApprovedDealRiskItem(BaseModel):
    deal_id: int
    deal_name: str
    overdue_task_count: int
    overdue_task_ids: list[int]


class UpcomingCloseItem(BaseModel):
    deal_id: int
    deal_name: str
    target_close_date: datetime | None = None
    status: str


class PortfolioMonitoringRead(BaseModel):
    generated_at: datetime
    total_deals: int
    status_counts: dict[str, int]
    task_health: PortfolioTaskHealth
    approved_deals_at_risk: list[ApprovedDealRiskItem]
    upcoming_closes_30d: list[UpcomingCloseItem]
