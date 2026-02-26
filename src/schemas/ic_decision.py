from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from src.schemas.common import ORMModel


class ICDecisionCreate(BaseModel):
    deal_id: int
    meeting_date: datetime
    meeting_attendees: list[str] = Field(default_factory=list)
    decision: str | None = None
    vote_results: dict[str, str] = Field(default_factory=dict)
    voter_roles: dict[str, str] = Field(default_factory=dict)
    decision_rationale: str | None = None
    key_discussion_points: list[str] | None = None
    conditions: list[str] | None = None
    action_items: list[str] | None = None
    recorded_by: str | None = None


class ICDecisionRead(ORMModel):
    id: int
    deal_id: int
    meeting_date: datetime
    meeting_attendees: list[str] | None = None
    decision: str | None = None
    vote_results: dict | None = None
    approval_percentage: float | None = None
    decision_rationale: str | None = None
    key_discussion_points: list[str] | None = None
    conditions: list[str] | None = None
    action_items: list[str] | None = None
    created_at: datetime
    recorded_by: str | None = None
