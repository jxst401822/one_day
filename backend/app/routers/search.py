from fastapi import APIRouter

from app.models.search import SearchRequest, SearchResponse
from app.services.search_service import search

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
async def search_dishes(req: SearchRequest) -> SearchResponse:
    return await search(req)