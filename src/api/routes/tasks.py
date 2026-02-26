from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_actor, get_actor_role
from src.database.session import get_db
from src.models.database import Task
from src.schemas.task import TaskCreate, TaskRead, TaskUpdate
from src.services.audit_service import log_audit_event

router = APIRouter()


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> Task:
    task = Task(**payload.model_dump())
    db.add(task)
    await db.commit()
    await db.refresh(task)

    await log_audit_event(
        db,
        entity_type="task",
        entity_id=task.id,
        action="created",
        user=actor,
        user_role=actor_role,
        after_state={"task_name": task.task_name, "status": task.status},
    )
    return task


@router.get("", response_model=list[TaskRead])
async def list_tasks(
    deal_id: int | None = Query(default=None),
    assigned_to: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[Task]:
    statement = select(Task)
    if deal_id is not None:
        statement = statement.where(Task.deal_id == deal_id)
    if assigned_to is not None:
        statement = statement.where(Task.assigned_to == assigned_to)
    statement = statement.order_by(desc(Task.created_at))
    result = await db.execute(statement)
    return list(result.scalars().all())


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    actor: str = Depends(get_actor),
    actor_role: str | None = Depends(get_actor_role),
) -> Task:
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)

    await log_audit_event(
        db,
        entity_type="task",
        entity_id=task.id,
        action="updated",
        user=actor,
        user_role=actor_role,
        after_state={"status": task.status, "is_overdue": task.is_overdue},
    )
    return task
