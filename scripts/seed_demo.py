from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.session import AsyncSessionLocal
from src.models.database import Comment, DDItem, Deal, DealStatus, ICDecision, MonitoringAlert, Task, TaskPriority
from src.services.demo_users import DEMO_USERS


def _demo_users() -> dict[str, str]:
    return {user.role.lower(): user.x_user for user in DEMO_USERS}


async def seed(reset: bool = True) -> None:
    users = _demo_users()

    async with AsyncSessionLocal() as db:
        assert isinstance(db, AsyncSession)

        if reset:
            await db.execute(delete(MonitoringAlert))
            await db.execute(delete(ICDecision))
            await db.execute(delete(Comment))
            await db.execute(delete(DDItem))
            await db.execute(delete(Task))
            await db.execute(delete(Deal))
            await db.commit()

        now = datetime.utcnow()

        deals = [
            Deal(
                deal_name="NorthBridge Data Platforms",
                target_name="NorthBridge Analytics Inc.",
                deal_type="growth_equity",
                industry="Enterprise Software",
                geography="North America",
                deal_size=22000000,
                valuation=185000000,
                source="proprietary",
                originator=users["analyst"],
                status=DealStatus.ANALYST_REVIEW,
                current_stage="analyst_review",
                priority=TaskPriority.HIGH,
                target_close_date=now + timedelta(days=60),
                created_by=users["analyst"],
            ),
            Deal(
                deal_name="Harbor Renewables Co-Invest",
                target_name="Harbor Renewables Holdings",
                deal_type="co_investment",
                industry="Energy Transition",
                geography="APAC",
                deal_size=35000000,
                valuation=410000000,
                source="gp_relationship",
                originator=users["partner"],
                status=DealStatus.RISK_REVIEW,
                current_stage="risk_review",
                priority=TaskPriority.HIGH,
                target_close_date=now + timedelta(days=42),
                created_by=users["partner"],
            ),
            Deal(
                deal_name="Praxis Credit Opportunities I",
                target_name="Praxis Credit Fund I",
                deal_type="fund_commitment",
                industry="Private Credit",
                geography="Europe",
                deal_size=50000000,
                valuation=0,
                source="referral",
                originator=users["partner"],
                status=DealStatus.LEGAL_REVIEW,
                current_stage="legal_review",
                priority=TaskPriority.MEDIUM,
                target_close_date=now + timedelta(days=30),
                created_by=users["partner"],
            ),
            Deal(
                deal_name="Lattice Cyber Defense",
                target_name="Lattice Cybersecurity Ltd.",
                deal_type="equity",
                industry="Cybersecurity",
                geography="North America",
                deal_size=18000000,
                valuation=140000000,
                source="broker",
                originator=users["analyst"],
                status=DealStatus.IC_PENDING,
                current_stage="ic_pending",
                priority=TaskPriority.URGENT,
                target_close_date=now + timedelta(days=14),
                created_by=users["analyst"],
            ),
            Deal(
                deal_name="Atlas HealthTech Series C",
                target_name="Atlas HealthTech",
                deal_type="equity",
                industry="Healthcare IT",
                geography="North America",
                deal_size=27000000,
                valuation=250000000,
                source="proprietary",
                originator=users["partner"],
                status=DealStatus.APPROVED,
                current_stage="approved",
                priority=TaskPriority.HIGH,
                target_close_date=now + timedelta(days=5),
                created_by=users["partner"],
            ),
        ]

        db.add_all(deals)
        await db.flush()

        tasks = [
            Task(
                deal_id=deals[0].id,
                task_type="market_validation",
                task_name="Validate sector growth assumptions",
                description="Cross-check TAM assumptions against independent datasets.",
                assigned_to=users["analyst"],
                status="in_progress",
                priority=TaskPriority.HIGH,
                due_date=now + timedelta(hours=18),
            ),
            Task(
                deal_id=deals[1].id,
                task_type="downside_case",
                task_name="Complete downside stress scenario",
                description="Model covenant headroom under recession case.",
                assigned_to=users["compliance"],
                status="pending",
                priority=TaskPriority.HIGH,
                due_date=now - timedelta(hours=10),
                is_overdue=True,
            ),
            Task(
                deal_id=deals[2].id,
                task_type="legal_review",
                task_name="Review side letter obligations",
                description="Confirm side letter obligations and MFN implications.",
                assigned_to=users["compliance"],
                status="in_progress",
                priority=TaskPriority.MEDIUM,
                due_date=now + timedelta(hours=36),
            ),
            Task(
                deal_id=deals[3].id,
                task_type="ic_pack",
                task_name="Finalize IC vote pack",
                description="Package recommendation, risks, and mitigation plan for IC vote.",
                assigned_to=users["analyst"],
                status="pending",
                priority=TaskPriority.URGENT,
                due_date=now - timedelta(hours=4),
                is_overdue=True,
            ),
            Task(
                deal_id=deals[4].id,
                task_type="post_close_monitoring",
                task_name="Kick off 100-day monitoring plan",
                description="Define KPI cadence and monthly supervisory reporting schedule.",
                assigned_to=users["partner"],
                status="pending",
                priority=TaskPriority.HIGH,
                due_date=now + timedelta(days=7),
            ),
        ]
        db.add_all(tasks)

        dd_items = [
            DDItem(
                deal_id=deals[0].id,
                category="Financial",
                item_name="Quality of earnings review",
                description="Review historical normalization adjustments.",
                is_mandatory=True,
                status="in_progress",
                completion_percentage=55,
                assigned_to=users["analyst"],
                due_date=now + timedelta(days=2),
            ),
            DDItem(
                deal_id=deals[1].id,
                category="Risk",
                item_name="Supply chain concentration",
                description="Identify counterparty concentration risk.",
                is_mandatory=True,
                status="not_started",
                completion_percentage=0,
                assigned_to=users["compliance"],
                due_date=now + timedelta(days=1),
            ),
            DDItem(
                deal_id=deals[3].id,
                category="Operational",
                item_name="Security architecture deep-dive",
                description="Validate SOC2 and incident response maturity.",
                is_mandatory=True,
                status="completed",
                completion_percentage=100,
                assigned_to=users["analyst"],
                completed_date=now - timedelta(days=1),
            ),
        ]
        db.add_all(dd_items)

        decisions = [
            ICDecision(
                deal_id=deals[4].id,
                meeting_date=now - timedelta(days=2),
                meeting_attendees=["Jordan Vale", "Morgan Patel", "Riley Chen"],
                decision="approved",
                vote_results={"partner": "approve", "analyst": "approve", "compliance": "approve"},
                approval_percentage=1.0,
                decision_rationale="Strong recurring revenue and favorable downside protection.",
                key_discussion_points=["Customer retention", "Regulatory posture"],
                conditions=["Monthly KPI report"],
                action_items=["Finalize term sheet"],
                recorded_by=users["partner"],
            ),
            ICDecision(
                deal_id=deals[1].id,
                meeting_date=now - timedelta(days=1),
                meeting_attendees=["Jordan Vale", "Morgan Patel"],
                decision="deferred",
                vote_results={"partner": "approve", "compliance": "approve"},
                approval_percentage=1.0,
                decision_rationale="Additional downside scenario work requested before final vote.",
                key_discussion_points=["Debt covenant stress", "FX exposure"],
                conditions=["Submit revised downside case"],
                action_items=["Risk team to refresh model"],
                recorded_by=users["compliance"],
            ),
        ]
        db.add_all(decisions)

        comments = [
            Comment(
                deal_id=deals[3].id,
                user=users["analyst"],
                comment_text="IC deck draft uploaded; waiting on legal carve-out language.",
                tagged_section="ic_memo",
            ),
            Comment(
                deal_id=deals[4].id,
                user=users["partner"],
                comment_text="Approved with KPI reporting covenant and board observer condition.",
                tagged_section="decision",
            ),
        ]
        db.add_all(comments)

        alerts = [
            MonitoringAlert(
                deal_id=deals[3].id,
                severity="high",
                title="Overdue IC package task",
                message="IC vote pack is overdue by >4 hours and close date is within 14 days.",
                source="seed_demo",
                status="open",
                details={"task": "Finalize IC vote pack", "hours_overdue": 4},
            ),
            MonitoringAlert(
                deal_id=None,
                severity="medium",
                title="Portfolio risk concentration",
                message="2 deals have overdue tasks, including one approved deal with pending monitoring setup.",
                source="seed_demo",
                status="open",
                details={"overdue_tasks": 2, "approved_deals_with_overdue": 1},
            ),
        ]
        db.add_all(alerts)

        await db.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed realistic demo data for live walkthroughs")
    parser.add_argument("--no-reset", action="store_true", help="Append to existing data instead of wiping tables")
    args = parser.parse_args()

    asyncio.run(seed(reset=not args.no_reset))
    print("Demo data seeded (5 deals, tasks, DD items, IC decisions, and monitoring alerts)")
