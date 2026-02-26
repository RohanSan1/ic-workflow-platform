from __future__ import annotations

from fastapi import APIRouter

from src.api.routes import audit, branding, comments, deals, dd_items, demo, documents, health, ic_decisions, monitoring, tasks, workflows

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(demo.router, prefix="/demo", tags=["demo"])
api_router.include_router(branding.router, prefix="/branding", tags=["branding"])
api_router.include_router(deals.router, prefix="/deals", tags=["deals"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(dd_items.router, prefix="/dd-items", tags=["due-diligence"])
api_router.include_router(comments.router, prefix="/comments", tags=["comments"])
api_router.include_router(ic_decisions.router, prefix="/ic-decisions", tags=["ic-decisions"])
api_router.include_router(workflows.router, prefix="/workflows", tags=["workflows"])
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["monitoring"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
