from __future__ import annotations

from fastapi import Header


async def get_actor(x_user: str | None = Header(default=None)) -> str:
    return x_user or "system@platform.local"


async def get_actor_role(x_user_role: str | None = Header(default=None)) -> str | None:
    return x_user_role
