from fastapi import APIRouter, Query

from app.models.dish import RecommendResponse
from app.services.recommend_service import recommend

router = APIRouter(tags=["recommend"])


@router.get("/recommend", response_model=RecommendResponse)
async def recommend_dishes(k: int = Query(6, ge=1, le=20), explore: bool = Query(False)) -> RecommendResponse:
    return await recommend(k, explore)