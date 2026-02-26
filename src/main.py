from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime

import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.staticfiles import StaticFiles

from src.api.router import api_router
from src.core.config import get_settings
from src.core.logging import configure_logging
from src.database.base import Base
from src.database.session import AsyncSessionLocal, engine
from src.schemas.common import HealthResponse
from src.services.health_service import HealthService

settings = get_settings()
configure_logging(settings.debug, settings.log_level)

if settings.sentry_dsn:
    sentry_sdk.init(dsn=settings.sentry_dsn, environment=settings.environment)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async_engine: AsyncEngine = engine
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)
app.include_router(api_router, prefix=settings.api_v1_prefix)
app.mount("/assets", StaticFiles(directory="data"), name="assets")
health_service = HealthService()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)


@app.get("/", tags=["root"])
async def root() -> dict[str, str]:
    return {"message": "IC Workflow Platform API", "timestamp": datetime.utcnow().isoformat()}


@app.get("/health", tags=["root"], response_model=HealthResponse)
async def root_health() -> HealthResponse:
    async with AsyncSessionLocal() as db:
        return HealthResponse(**await health_service.run_checks(db))
