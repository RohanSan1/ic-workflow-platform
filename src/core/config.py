from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "IC-Workflow-Platform"
    environment: str = "development"
    secret_key: str = "change-me"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite+aiosqlite:///./ic_workflow.db"
    database_pool_size: int = 20
    database_max_overflow: int = 10

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    storage_type: str = "local"
    local_storage_path: str = "./data/uploads"
    max_upload_size_mb: int = 100

    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    anthropic_api_key: str = ""

    azure_form_recognizer_endpoint: str = ""
    azure_form_recognizer_key: str = ""

    sendgrid_api_key: str = ""
    from_email: str = "notifications@yourfirm.com"
    slack_webhook_url: str = ""

    ic_approval_stages: str = "analyst_review,risk_review,legal_review,ic_vote"
    ic_quorum_required: int = 3
    ic_approval_threshold: float = 0.67

    sla_analyst_review: int = 48
    sla_risk_review: int = 24
    sla_legal_review: int = 72
    sla_ic_decision: int = 168

    cors_origins: str = "http://localhost:3000,http://localhost:8080,http://localhost:5173"

    sentry_dsn: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def approval_stages(self) -> List[str]:
        return [stage.strip() for stage in self.ic_approval_stages.split(",") if stage.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
