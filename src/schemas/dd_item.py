from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from src.schemas.common import ORMModel


class DDItemCreate(BaseModel):
    deal_id: int
    category: str
    item_name: str
    description: str | None = None
    required_documents: list[str] | None = None
    is_mandatory: bool = True
    assigned_to: str | None = None
    due_date: datetime | None = None


class DDItemUpdate(BaseModel):
    status: str | None = None
    completion_percentage: float | None = None
    findings: str | None = None
    red_flags: list[str] | None = None
    risk_rating: str | None = None
    assigned_to: str | None = None
    due_date: datetime | None = None
    completed_date: datetime | None = None


class DDItemRead(ORMModel):
    id: int
    deal_id: int
    category: str | None = None
    item_name: str
    description: str | None = None
    required_documents: list[str] | None = None
    is_mandatory: bool
    status: str | None = None
    completion_percentage: float
    findings: str | None = None
    red_flags: list[str] | None = None
    risk_rating: str | None = None
    assigned_to: str | None = None
    due_date: datetime | None = None
    completed_date: datetime | None = None
