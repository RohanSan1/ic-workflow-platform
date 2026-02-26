from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from src.models.database import TaskPriority
from src.schemas.common import ORMModel


class TaskCreate(BaseModel):
    deal_id: int
    task_type: str
    task_name: str
    description: str | None = None
    assigned_to: str | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: datetime | None = None


class TaskUpdate(BaseModel):
    status: str | None = None
    assigned_to: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    is_overdue: bool | None = None
    completion_notes: str | None = None
    completed_by: str | None = None


class TaskRead(ORMModel):
    id: int
    deal_id: int
    task_type: str | None = None
    task_name: str
    description: str | None = None
    assigned_to: str | None = None
    status: str | None = None
    priority: TaskPriority
    created_at: datetime
    due_date: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    is_overdue: bool
