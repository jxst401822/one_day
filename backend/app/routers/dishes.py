from elasticsearch import NotFoundError
from fastapi import APIRouter, Query

from app.config import alias
from app.errors import ApiError
from app.es import queries
from app.es.client import get_es
from app.models.dish import DishDetail, SimilarDish, SimilarResponse
from app.services.tasting_service import tastings_for_dish

router = APIRouter(prefix="/dishes", tags=["dishes"])


@router.get("/{dish_id}", response_model=DishDetail)
async def dish_detail(dish_id: str) -> DishDetail:
    es = get_es()
    try:
        src = (await es.get(index=alias("dishes"), id=dish_id))["_source"]
    except NotFoundError:
        raise ApiError("dish_not_found", f"菜品 {dish_id} 不存在", 404)
    my_tastings = await tastings_for_dish(dish_id)
    src.pop("embedding", None)
    src.pop("embedding_text", None)
    return DishDetail(**src, tasted=len(my_tastings) > 0, my_tastings=my_tastings)


@router.get("/{dish_id}/similar", response_model=SimilarResponse)
async def similar_dishes(dish_id: str, k: int = Query(6, ge=1, le=20)) -> SimilarResponse:
    es = get_es()
    try:
        src = (await es.get(index=alias("dishes"), id=dish_id))["_source"]
    except NotFoundError:
        raise ApiError("dish_not_found", f"菜品 {dish_id} 不存在", 404)
    vector = src.get("embedding")
    if not vector:
        return SimilarResponse(items=[])
    resp = await es.search(index=alias("dishes"), body=queries.similar_body(vector, dish_id, k))
    items = []
    for hit in resp["hits"]["hits"]:
        if hit["_id"] == dish_id:
            continue
        doc = hit["_source"]
        fields = {k: v for k, v in doc.items() if k in SimilarDish.model_fields and k != "similarity"}
        items.append(SimilarDish(**fields, similarity=round(hit["_score"], 4)))
    return SimilarResponse(items=items[:k])