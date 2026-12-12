from app.domain.ingredients import normalize_ingredients
from app.es import queries
from app.es.client import get_es
from app.config import alias
from app.models.search import FridgeItem, FridgeRequest, FridgeResponse


def compute_matches(dishes: list[dict], normalized_input: list[str], max_missing: int) -> list[dict]:
    input_set = set(normalized_input)
    results = []
    for doc in dishes:
        main = doc.get("ingredients_main", [])
        count = doc.get("ingredient_count_main") or len(main)
        if count == 0:
            continue
        matched = [i for i in main if i in input_set]
        missing = [i for i in main if i not in input_set]
        if len(missing) > max_missing:
            continue
        results.append(
            {
                "dish_id": doc["dish_id"],
                "name_zh": doc["name_zh"],
                "cuisine_name": doc.get("cuisine_name", ""),
                "image_url": doc.get("image_url", ""),
                "matched": matched,
                "missing": missing,
                "coverage": round(len(matched) / count, 4),
            }
        )
    results.sort(key=lambda r: (len(r["missing"]), -r["coverage"], -len(r["matched"]), r["name_zh"]))
    return results


async def fridge(req: FridgeRequest) -> FridgeResponse:
    normalized = normalize_ingredients(req.ingredients)
    if not normalized:
        raise ValueError("ingredients empty")
    resp = await get_es().search(index=alias("dishes"), body=queries.fridge_body(normalized, size=200))
    dishes = [h["_source"] for h in resp["hits"]["hits"]]
    items = compute_matches(dishes, normalized, req.max_missing)[: req.size]
    return FridgeResponse(
        normalized_input=normalized, items=[FridgeItem(**item) for item in items]
    )