import uuid
from datetime import datetime, timezone

from elasticsearch import NotFoundError

from app.config import alias
from app.errors import ApiError
from app.es import queries
from app.es.client import get_es
from app.models.tasting import Tasting, TastingCreate, TastingListResponse, TastingUpdate


async def _denormalize(payload: TastingCreate) -> dict:
    es = get_es()
    if payload.dish_id:
        try:
            dish = (await es.get(index=alias("dishes"), id=payload.dish_id))["_source"]
        except NotFoundError:
            raise ApiError("dish_not_found", f"菜品 {payload.dish_id} 不存在", 404)
        return {
            "dish_id": dish["dish_id"],
            "dish_name": dish["name_zh"],
            "cuisine_id": dish["cuisine_id"],
            "cuisine_name": dish.get("cuisine_name", ""),
            "country": dish.get("country", ""),
            "country_en": dish.get("country_en", ""),
            "flavor_tags": dish.get("flavor_tags", []),
            "is_custom": False,
        }
    if not payload.dish_name or not payload.cuisine_id:
        raise ApiError("invalid_tasting", "自定义打卡必须填写 dish_name 和 cuisine_id", 422)
    try:
        cuisine = (await es.get(index=alias("cuisines"), id=payload.cuisine_id))["_source"]
    except NotFoundError:
        raise ApiError("cuisine_not_found", f"菜系 {payload.cuisine_id} 不存在", 404)
    return {
        "dish_id": None,
        "dish_name": payload.dish_name,
        "cuisine_id": cuisine["cuisine_id"],
        "cuisine_name": cuisine["name_zh"],
        "country": cuisine.get("country", ""),
        "country_en": cuisine.get("country_en", ""),
        "flavor_tags": cuisine.get("flavor_tags", []),
        "is_custom": True,
    }


async def create_tasting(payload: TastingCreate) -> Tasting:
    base = await _denormalize(payload)
    doc = {
        "tasting_id": uuid.uuid4().hex,
        "user_id": "me",
        **base,
        "eaten_at": payload.eaten_at,
        "city": payload.city,
        "place": payload.place,
        "rating": payload.rating,
        "note": payload.note,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await get_es().index(index=alias("tastings"), id=doc["tasting_id"], document=doc, refresh="wait_for")
    return Tasting(**doc)


async def list_tastings(page: int, size: int, country: str | None, cuisine_id: str | None) -> TastingListResponse:
    resp = await get_es().search(
        index=alias("tastings"), body=queries.tastings_list_body(page, size, country, cuisine_id)
    )
    return TastingListResponse(
        total=resp["hits"]["total"]["value"],
        items=[Tasting(**h["_source"]) for h in resp["hits"]["hits"]],
    )


async def get_tasting(tasting_id: str) -> dict:
    try:
        return (await get_es().get(index=alias("tastings"), id=tasting_id))["_source"]
    except NotFoundError:
        raise ApiError("tasting_not_found", f"打卡记录 {tasting_id} 不存在", 404)


async def update_tasting(tasting_id: str, payload: TastingUpdate) -> Tasting:
    doc = await get_tasting(tasting_id)
    for field, value in payload.model_dump(exclude_none=True).items():
        doc[field] = value
    await get_es().index(index=alias("tastings"), id=tasting_id, document=doc, refresh="wait_for")
    return Tasting(**doc)


async def delete_tasting(tasting_id: str) -> None:
    await get_tasting(tasting_id)
    await get_es().delete(index=alias("tastings"), id=tasting_id, refresh="wait_for")


async def tastings_for_dish(dish_id: str) -> list[Tasting]:
    resp = await get_es().search(index=alias("tastings"), body=queries.tastings_for_dish_body(dish_id))
    return [Tasting(**h["_source"]) for h in resp["hits"]["hits"]]