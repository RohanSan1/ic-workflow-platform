from __future__ import annotations

from pydantic import BaseModel


class DemoUserRead(BaseModel):
    role: str
    display_name: str
    email: str
    x_user: str
