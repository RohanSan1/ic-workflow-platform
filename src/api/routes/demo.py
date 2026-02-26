from __future__ import annotations

from fastapi import APIRouter

from src.schemas.demo import DemoUserRead
from src.services.demo_users import DEMO_USERS

router = APIRouter()


@router.get("/users", response_model=list[DemoUserRead])
async def list_demo_users() -> list[DemoUserRead]:
    return [
        DemoUserRead(role=user.role, display_name=user.display_name, email=user.email, x_user=user.x_user)
        for user in DEMO_USERS
    ]
