from __future__ import annotations

from datetime import datetime

from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from src.core.config import get_settings
from src.tasks.celery_app import celery_app

settings = get_settings()


class HealthService:
    async def run_checks(self, db: AsyncSession) -> dict:
        checks: dict[str, str] = {
            "database": "down",
            "redis": "down",
            "celery_broker": "down",
            "celery_worker": "down",
        }
        details: dict[str, str] = {}

        try:
            await db.execute(text("SELECT 1"))
            checks["database"] = "up"
        except Exception as exc:
            details["database"] = str(exc)

        redis_client: Redis | None = None
        try:
            redis_client = Redis.from_url(settings.redis_url)
            await redis_client.ping()
            checks["redis"] = "up"
        except Exception as exc:
            details["redis"] = str(exc)
        finally:
            if redis_client is not None:
                await redis_client.aclose()

        celery_result = await run_in_threadpool(self._check_celery)
        checks.update(celery_result["checks"])
        details.update(celery_result["details"])

        healthy = all(checks[key] == "up" for key in ["database", "redis", "celery_broker"])
        worker_online = checks["celery_worker"] == "up"

        if healthy and worker_online:
            overall = "ok"
        elif healthy:
            overall = "degraded"
        else:
            overall = "down"

        return {
            "status": overall,
            "timestamp": datetime.utcnow(),
            "checks": checks,
            "details": details,
        }

    def _check_celery(self) -> dict:
        checks = {"celery_broker": "down", "celery_worker": "down"}
        details: dict[str, str] = {}

        connection = None
        try:
            connection = celery_app.connection_for_read()
            connection.ensure_connection(max_retries=1)
            checks["celery_broker"] = "up"
        except Exception as exc:
            details["celery_broker"] = str(exc)
        finally:
            if connection is not None:
                try:
                    connection.release()
                except Exception:
                    pass

        try:
            ping_result = celery_app.control.ping(timeout=1.5)
            checks["celery_worker"] = "up" if ping_result else "down"
            if not ping_result:
                details["celery_worker"] = "No celery worker responded"
        except Exception as exc:
            details["celery_worker"] = str(exc)

        return {"checks": checks, "details": details}
