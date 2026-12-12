from fastapi import APIRouter, Query

from app.models.tasting import Tasting, TastingCreate, TastingListResponse, TastingUpdate
from app.services import tasting_service

router = APIRouter(prefix="/tastings", tags=["tastings"])


@router.post("", response_model=Tasting)
async def create_tasting(payload: TastingCreate) -> Tasting:
    return await tasting_service.create_tasting(payload)


@router.get("", response_model=TastingListResponse)
async def list_tastings(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    country: str | None = Query(None),
    cuisine_id: str | None = Query(None),
) -> TastingListResponse:
    return await tasting_service.list_tastings(page, size, country, cuisine_id)


@router.put("/{tasting_id}", response_model=Tasting)
async def update_tasting(tasting_id: str, payload: TastingUpdate) -> Tasting:
    return await tasting_service.update_tasting(tasting_id, payload)


@router.delete("/{tasting_id}")
async def delete_tasting(tasting_id: str) -> dict:
    await tasting_service.delete_tasting(tasting_id)
    return {"deleted": tasting_id}