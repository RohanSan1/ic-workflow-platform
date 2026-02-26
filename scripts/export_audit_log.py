from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from src.models.database import AuditLog


def sync_db_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///./ic_workflow.db")
    if url.startswith("postgresql+asyncpg"):
        return url.replace("+asyncpg", "")
    if url.startswith("sqlite+aiosqlite"):
        return url.replace("+aiosqlite", "")
    return url


def export_audit_log(
    output_path: Path,
    entity_type: str | None = None,
    entity_id: int | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> int:
    engine = create_engine(sync_db_url())
    statement = select(AuditLog).order_by(AuditLog.timestamp.desc())

    if entity_type:
        statement = statement.where(AuditLog.entity_type == entity_type)
    if entity_id is not None:
        statement = statement.where(AuditLog.entity_id == entity_id)
    if start is not None:
        statement = statement.where(AuditLog.timestamp >= start)
    if end is not None:
        statement = statement.where(AuditLog.timestamp <= end)

    with Session(engine) as session:
        rows = list(session.execute(statement).scalars())

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "id",
                "timestamp",
                "entity_type",
                "entity_id",
                "action",
                "user",
                "user_role",
                "before_state",
                "after_state",
                "ip_address",
                "user_agent",
            ],
        )
        writer.writeheader()

        for item in rows:
            writer.writerow(
                {
                    "id": item.id,
                    "timestamp": item.timestamp.isoformat() if item.timestamp else "",
                    "entity_type": item.entity_type,
                    "entity_id": item.entity_id,
                    "action": item.action,
                    "user": item.user,
                    "user_role": item.user_role,
                    "before_state": json.dumps(item.before_state or {}, ensure_ascii=True),
                    "after_state": json.dumps(item.after_state or {}, ensure_ascii=True),
                    "ip_address": item.ip_address,
                    "user_agent": item.user_agent,
                }
            )

    return len(rows)


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export audit log to CSV")
    parser.add_argument("--output", default="data/processed/audit_log_export.csv", help="Output CSV path")
    parser.add_argument("--entity-type", default=None, help="Filter by entity type")
    parser.add_argument("--entity-id", default=None, type=int, help="Filter by entity id")
    parser.add_argument("--start", default=None, help="Start datetime (ISO-8601)")
    parser.add_argument("--end", default=None, help="End datetime (ISO-8601)")
    args = parser.parse_args()

    total = export_audit_log(
        output_path=Path(args.output),
        entity_type=args.entity_type,
        entity_id=args.entity_id,
        start=parse_dt(args.start),
        end=parse_dt(args.end),
    )
    print(f"Exported {total} audit records to {args.output}")
