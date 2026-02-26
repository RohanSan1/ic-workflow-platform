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
        response = client.get("/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] in {"ok", "degraded", "down"}
        assert "database" in payload["checks"]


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


def test_workflow_bootstrap_and_monitoring_endpoints() -> None:
    with TestClient(app) as client:
        create_response = client.post(
            "/api/v1/deals",
            json={
                "deal_name": "Monitoring Deal",
                "target_name": "Monitoring Target",
                "deal_type": "equity",
                "industry": "Software",
                "geography": "US",
            },
            headers={"X-User": "integration@test.local"},
        )
        assert create_response.status_code == 201
        deal = create_response.json()
        deal_id = deal["id"]

        bootstrap_response = client.post(
            f"/api/v1/workflows/deals/{deal_id}/bootstrap-dd",
            headers={"X-User": "integration@test.local"},
        )
        assert bootstrap_response.status_code == 201
        bootstrap_payload = bootstrap_response.json()
        assert bootstrap_payload["deal_id"] == deal_id
        assert bootstrap_payload["total_items"] >= 1

        dd_response = client.get(f"/api/v1/dd-items?deal_id={deal_id}")
        assert dd_response.status_code == 200
        dd_items = dd_response.json()
        assert len(dd_items) == bootstrap_payload["total_items"]

        deal_monitoring_response = client.get(f"/api/v1/monitoring/deals/{deal_id}")
        assert deal_monitoring_response.status_code == 200
        monitoring_payload = deal_monitoring_response.json()
        assert monitoring_payload["deal_id"] == deal_id
        assert monitoring_payload["dd_items"]["total"] == bootstrap_payload["total_items"]

        portfolio_monitoring_response = client.get("/api/v1/monitoring/portfolio")
        assert portfolio_monitoring_response.status_code == 200
        portfolio_payload = portfolio_monitoring_response.json()
        assert portfolio_payload["total_deals"] >= 1
        assert "task_health" in portfolio_payload

        package_response = client.get(f"/api/v1/workflows/deals/{deal_id}/package-monitoring")
        assert package_response.status_code == 200
        package_payload = package_response.json()
        assert "metrics" in package_payload
        assert package_payload["recommended_stage"] in {
            "submitted",
            "analyst_review",
            "risk_review",
            "legal_review",
            "ic_pending",
            "approved",
            "rejected",
            "on_hold",
        }


def test_ic_auto_decision_and_alert_scan_endpoint() -> None:
    with TestClient(app) as client:
        create_response = client.post(
            "/api/v1/deals",
            json={
                "deal_name": "IC Auto Deal",
                "target_name": "Auto Target",
                "deal_type": "equity",
                "industry": "Infra",
                "geography": "US",
            },
            headers={"X-User": "integration@test.local"},
        )
        assert create_response.status_code == 201
        deal_id = create_response.json()["id"]

        deferred_response = client.post(
            "/api/v1/ic-decisions",
            json={
                "deal_id": deal_id,
                "meeting_date": "2026-02-26T00:00:00Z",
                "meeting_attendees": ["a", "b"],
                "vote_results": {"a": "approve", "b": "approve"},
            },
            headers={"X-User": "integration@test.local"},
        )
        assert deferred_response.status_code == 201
        assert deferred_response.json()["decision"] == "deferred"

        approved_response = client.post(
            "/api/v1/ic-decisions",
            json={
                "deal_id": deal_id,
                "meeting_date": "2026-02-27T00:00:00Z",
                "meeting_attendees": ["a", "b", "c"],
                "vote_results": {"a": "approve", "b": "approve", "c": "approve"},
            },
            headers={"X-User": "integration@test.local"},
        )
        assert approved_response.status_code == 201
        assert approved_response.json()["decision"] == "approved"

        alerts_response = client.post("/api/v1/monitoring/alerts/run")
        assert alerts_response.status_code == 200
        payload = alerts_response.json()
        assert payload["queued"] is False
        assert "summary" in payload
