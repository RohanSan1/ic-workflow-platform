from __future__ import annotations

from datetime import datetime
from typing import Any

from src.schemas.common import ORMModel


class AuditLogRead(ORMModel):
    id: int
    entity_type: str
    entity_id: int
    action: str
    user: str
    user_role: str | None = None
    before_state: dict[str, Any] | None = None
    after_state: dict[str, Any] | None = None
    timestamp: datetime
    ip_address: str | None = None
    user_agent: str | None = None
