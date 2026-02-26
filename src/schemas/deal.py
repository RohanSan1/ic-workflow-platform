from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from src.models.database import DealStatus, TaskPriority
from src.schemas.common import ORMModel


class DealBase(BaseModel):
    deal_name: str = Field(min_length=1, max_length=200)
    target_name: str = Field(min_length=1, max_length=200)
    deal_type: str | None = None
    industry: str | None = None
    geography: str | None = None
    deal_size: float | None = None
    valuation: float | None = None
    currency: str = "USD"
    source: str | None = None
    originator: str | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    target_close_date: datetime | None = None
    investment_thesis: str | None = None
    created_by: str | None = None


class DealCreate(DealBase):
    pass


class DealUpdate(BaseModel):
    deal_name: str | None = None
    target_name: str | None = None
    deal_type: str | None = None
    industry: str | None = None
    geography: str | None = None
    deal_size: float | None = None
    valuation: float | None = None
    currency: str | None = None
    source: str | None = None
    originator: str | None = None
    status: DealStatus | None = None
    current_stage: str | None = None
    priority: TaskPriority | None = None
    target_close_date: datetime | None = None
    actual_close_date: datetime | None = None
    investment_thesis: str | None = None
    key_risks: list[str] | None = None
    key_opportunities: list[str] | None = None
    extracted_metrics: dict[str, Any] | None = None


class DealRead(DealBase, ORMModel):
    id: int
    status: DealStatus
    current_stage: str | None = None
    submitted_date: datetime
    actual_close_date: datetime | None = None
    key_risks: list[str] | None = None
    key_opportunities: list[str] | None = None
    extracted_metrics: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime | None = None
