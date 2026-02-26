from __future__ import annotations

from fastapi import Header


async def get_actor(x_user: str | None = Header(default=None)) -> str:
    return x_user or "system@platform.local"
