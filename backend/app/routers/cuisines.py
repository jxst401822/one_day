from elasticsearch import NotFoundError
from fastapi import APIRouter, Query

from app.config import alias
from app.errors import ApiError
from app.es import queries
from app.es.client import get_es
from app.models.cuisine import CuisineDetail, CuisineListItem, CuisineListResponse
from app.models.dish import DishSummary

router = APIRouter(prefix="/cuisines", tags=["cuisines"])


@router.get("", response_model=CuisineListResponse)
async def list_cuisines(country: str | None = Query(None), tag: str | None = Query(None)) -> CuisineListResponse:
    es = get_es()
    resp = await es.search(index=alias("cuisines"), body=queries.cuisine_list_body(country, tag))
    tasted_resp = await es.search(index=alias("tastings"), body=queries.unlocked_cuisines_body())
    tasted = {b["key"] for b in tasted_resp["aggregations"]["cuisine_ids"]["buckets"]}
    items = []
    for hit in resp["hits"]["hits"]:
        src = hit["_source"]
        items.append(CuisineListItem(**src, tasted=src["cuisine_id"] in tasted))
    return CuisineListResponse(items=items)


@router.get("/{cuisine_id}", response_model=CuisineDetail)
async def cuisine_detail(cuisine_id: str) -> CuisineDetail:
    es = get_es()
    try:
        src = (await es.get(index=alias("cuisines"), id=cuisine_id))["_source"]
    except NotFoundError:
        raise ApiError("cuisine_not_found", f"菜系 {cuisine_id} 不存在", 404)
    dishes_resp = await es.search(index=alias("dishes"), body=queries.cuisine_dishes_body(cuisine_id))
    signature = set(src.get("signature_dishes", []))
    docs = [h["_source"] for h in dishes_resp["hits"]["hits"]]
    docs.sort(key=lambda d: (0 if d["name_zh"] in signature else 1, d["name_zh"]))
    tasted_resp = await es.search(
        index=alias("tastings"), body=queries.tastings_list_body(1, 1, None, cuisine_id)
    )
    return CuisineDetail(
        **src,
        tasted=tasted_resp["hits"]["total"]["value"] > 0,
        dishes=[DishSummary(**d) for d in docs[:12]],
    )