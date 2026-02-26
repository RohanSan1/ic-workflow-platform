from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DemoUser:
    role: str
    display_name: str
    email: str
    x_user: str


DEMO_USERS: tuple[DemoUser, ...] = (
    DemoUser(role="Partner", display_name="Jordan Vale", email="partner.demo@firm.local", x_user="partner.demo@firm.local"),
    DemoUser(role="Analyst", display_name="Riley Chen", email="analyst.demo@firm.local", x_user="analyst.demo@firm.local"),
    DemoUser(
        role="Compliance",
        display_name="Morgan Patel",
        email="compliance.demo@firm.local",
        x_user="compliance.demo@firm.local",
    ),
)
