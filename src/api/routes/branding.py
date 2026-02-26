from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from src.core.config import get_settings
from src.schemas.branding import BrandingRead

router = APIRouter()
settings = get_settings()

BRANDING_DIR = Path("data/branding")
BRANDING_DIR.mkdir(parents=True, exist_ok=True)


@router.get("", response_model=BrandingRead)
async def get_branding() -> BrandingRead:
    logo_url = settings.firm_logo_url.strip() if settings.firm_logo_url else ""
    if not logo_url:
        candidates = sorted(BRANDING_DIR.glob("logo.*"))
        if candidates:
            logo_url = f"/assets/branding/{candidates[0].name}"

    return BrandingRead(firm_name=settings.firm_name, firm_logo_url=logo_url or None)


@router.post("/logo", response_model=BrandingRead, status_code=status.HTTP_201_CREATED)
async def upload_logo(file: UploadFile = File(...)) -> BrandingRead:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".svg", ".webp"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Logo must be png, jpg, jpeg, svg, or webp")

    target = BRANDING_DIR / f"logo{suffix}"
    data = await file.read()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty logo file")

    for existing in BRANDING_DIR.glob("logo.*"):
        if existing.name != target.name:
            existing.unlink(missing_ok=True)

    target.write_bytes(data)
    return BrandingRead(firm_name=settings.firm_name, firm_logo_url=f"/assets/branding/{target.name}")
