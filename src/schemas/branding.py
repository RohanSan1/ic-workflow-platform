from __future__ import annotations

from pydantic import BaseModel


class BrandingRead(BaseModel):
    firm_name: str
    firm_logo_url: str | None = None
