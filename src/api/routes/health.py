from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter

from src.schemas.common import HealthResponse

router = APIRouter()


@router.get("", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(status="ok", timestamp=datetime.utcnow())
