from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from src.schemas.common import ORMModel


class CommentCreate(BaseModel):
    deal_id: int
    user: str
    comment_text: str
    tagged_section: str | None = None


class CommentRead(ORMModel):
    id: int
    deal_id: int
    user: str
    comment_text: str
    tagged_section: str | None = None
    created_at: datetime
    edited_at: datetime | None = None
