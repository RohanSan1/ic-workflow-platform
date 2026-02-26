from __future__ import annotations

import asyncio

from src.database.base import Base
from src.database.session import engine


async def init_database() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


if __name__ == "__main__":
    asyncio.run(init_database())
    print("Database initialized successfully")
