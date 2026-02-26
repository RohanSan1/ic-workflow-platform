from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import get_db
from src.schemas.common import HealthResponse
from src.services.health_service import HealthService

router = APIRouter()
health_service = HealthService()


@router.get("", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)) -> HealthResponse:
    return HealthResponse(**await health_service.run_checks(db))
