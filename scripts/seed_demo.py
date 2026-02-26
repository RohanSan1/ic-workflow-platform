from __future__ import annotations

import asyncio
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import AsyncSessionLocal
from src.models.database import DDItem, Deal, DealStatus, Task, TaskPriority


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        assert isinstance(db, AsyncSession)

        deal = Deal(
            deal_name="Acme Growth Equity",
            target_name="Acme Holdings",
            deal_type="equity",
            industry="Software",
            geography="North America",
            deal_size=15000000,
            valuation=120000000,
            source="proprietary",
            originator="analyst@firm.com",
            status=DealStatus.ANALYST_REVIEW,
            current_stage="analyst_review",
            priority=TaskPriority.HIGH,
            target_close_date=datetime.utcnow() + timedelta(days=75),
            created_by="analyst@firm.com",
        )
        db.add(deal)
        await db.flush()

        db.add(
            Task(
                deal_id=deal.id,
                task_type="document_review",
                task_name="Review uploaded financials",
                description="Validate 3-year historical statements and management adjustments.",
                assigned_to="analyst@firm.com",
                status="pending",
                priority=TaskPriority.HIGH,
                due_date=datetime.utcnow() + timedelta(hours=36),
            )
        )

        db.add(
            DDItem(
                deal_id=deal.id,
                category="Financial",
                item_name="Quality of earnings",
                description="Review non-recurring adjustments and revenue recognition policies.",
                is_mandatory=True,
                status="in_progress",
                completion_percentage=40,
                assigned_to="risk@firm.com",
                due_date=datetime.utcnow() + timedelta(days=2),
            )
        )

        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed())
    print("Demo data seeded")
