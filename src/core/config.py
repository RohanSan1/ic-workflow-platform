from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "IC-Workflow-Platform"
    environment: str = "development"
    secret_key: str = "change-me"
    debug: bool = True
    log_level: str = "INFO"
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
    dd_checklist_path: str = "./data/dd_checklist.yaml"

    ai_provider: str = "heuristic"  # heuristic | ollama | huggingface
    ai_model: str = "llama3.1:8b"
    ai_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    huggingface_model: str = "HuggingFaceH4/zephyr-7b-beta"

    smtp_host: str = ""
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = False
    from_email: str = "notifications@localhost"
    monitoring_alert_email: str = ""
    notification_webhook_url: str = ""

    ic_approval_stages: str = "analyst_review,risk_review,legal_review,ic_vote"
    ic_quorum_required: int = 3
    ic_quorum_percentage: float = 0.0
    ic_approval_threshold: float = 0.67
    ic_required_roles: str = ""

    sla_analyst_review: int = 48
    sla_risk_review: int = 24
    sla_legal_review: int = 72
    sla_ic_decision: int = 168

    cors_origins: str = "http://localhost:3000,http://localhost:8080,http://localhost:5173"

    sentry_dsn: str = ""
    firm_name: str = "Demo Capital"
    firm_logo_url: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def approval_stages(self) -> List[str]:
        return [stage.strip() for stage in self.ic_approval_stages.split(",") if stage.strip()]

    @property
    def required_roles(self) -> List[str]:
        return [role.strip() for role in self.ic_required_roles.split(",") if role.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
