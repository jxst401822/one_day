from fastapi import APIRouter

from app.models.passport import PassportStats
from app.services.passport_service import get_stats

router = APIRouter(tags=["passport"])


@router.get("/passport/stats", response_model=PassportStats)
async def passport_stats() -> PassportStats:
    return await get_stats()