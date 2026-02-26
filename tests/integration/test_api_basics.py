from __future__ import annotations

import importlib
import os
from pathlib import Path

from fastapi.testclient import TestClient


TEST_DB = Path("./test_ic_workflow.db")
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_ic_workflow.db"
os.environ["AI_PROVIDER"] = "heuristic"

from src.core.config import get_settings

get_settings.cache_clear()

import src.database.session as session_module
import src.main as main_module

importlib.reload(session_module)
importlib.reload(main_module)

app = main_module.app


def setup_module() -> None:
    if TEST_DB.exists():
        TEST_DB.unlink()


def teardown_module() -> None:
    if TEST_DB.exists():
        TEST_DB.unlink()


def test_health_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"


def test_create_and_list_deals() -> None:
    with TestClient(app) as client:
        create_response = client.post(
            "/api/v1/deals",
            json={
                "deal_name": "Integration Deal",
                "target_name": "Integration Target",
                "deal_type": "equity",
                "industry": "Fintech",
                "geography": "US",
                "deal_size": 2500000,
                "valuation": 20000000,
                "currency": "USD",
            },
            headers={"X-User": "integration@test.local"},
        )
        assert create_response.status_code == 201
        deal = create_response.json()
        assert deal["deal_name"] == "Integration Deal"

        list_response = client.get("/api/v1/deals")
        assert list_response.status_code == 200
        deals = list_response.json()
        assert any(item["id"] == deal["id"] for item in deals)
