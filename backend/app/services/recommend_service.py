import math

from app.config import alias
from app.es import queries
from app.es.client import get_es
from app.models.dish import RecommendItem, RecommendResponse


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    return [x / norm for x in vec] if norm else vec


def build_profile(vectors: list[list[float]], ratings: list[int]) -> list[float]:
    dims = len(vectors[0])
    profile = [0.0] * dims
    for vec, rating in zip(vectors, ratings):
        weight = 1.0 if rating >= 5 else 0.6
        for i in range(dims):
            profile[i] += weight * vec[i]
    return _l2_normalize(profile)


def diversify(candidates: list[dict], k: int, per_cuisine: int = 2, preferred_countries: set[str] | None = None) -> list[dict]:
    if preferred_countries:
        candidates = sorted(
            candidates, key=lambda d: 0 if d.get("country") in preferred_countries else 1
        )
    counts: dict[str, int] = {}
    out = []
    for doc in candidates:
        cid = doc.get("cuisine_id", "")
        if counts.get(cid, 0) >= per_cuisine:
            continue
        counts[cid] = counts.get(cid, 0) + 1
        out.append(doc)
        if len(out) >= k:
            break
    return out


def build_reason(candidate: dict, anchor: dict, rating: int) -> str:
    common_flavors = [t for t in candidate.get("flavor_tags", []) if t in anchor.get("flavor_tags", [])]
    common_ings = [i for i in candidate.get("ingredients_main", []) if i in anchor.get("ingredients_main", [])]
    reason = f"因为你给「{anchor['name_zh']}」打了 {rating} 星"
    if common_flavors:
        reason += f"，它们都有{'、'.join(common_flavors[:3])}的口味"
    if common_ings:
        reason += f"，并且都用到{'、'.join(common_ings[:3])}"
    return reason


def _summary(doc: dict) -> dict:
    return {
        "dish_id": doc["dish_id"],
        "name_zh": doc["name_zh"],
        "name_en": doc.get("name_en", ""),
        "cuisine_id": doc["cuisine_id"],
        "cuisine_name": doc.get("cuisine_name", ""),
        "country": doc.get("country", ""),
        "country_en": doc.get("country_en", ""),
        "category": doc.get("category", ""),
        "flavor_tags": doc.get("flavor_tags", []),
        "difficulty": doc.get("difficulty"),
        "image_url": doc.get("image_url", ""),
        "source": doc.get("source", ""),
        "verified": doc.get("verified", False),
    }


async def recommend(k: int = 6, explore: bool = False) -> RecommendResponse:
    es = get_es()
    high = await es.search(index=alias("tastings"), body=queries.high_rated_tastings_body())
    records = [h["_source"] for h in high["hits"]["hits"]]
    tasted_resp = await es.search(index=alias("tastings"), body=queries.tasted_ids_body())
    tasted_ids = [b["key"] for b in tasted_resp["aggregations"]["dish_ids"]["buckets"]]

    if len(records) < 3:
        unlocked_resp = await es.search(index=alias("tastings"), body=queries.unlocked_cuisines_body())
        unlocked = {b["key"] for b in unlocked_resp["aggregations"]["cuisine_ids"]["buckets"]}
        cuisines_resp = await es.search(index=alias("cuisines"), body=queries.cuisine_list_body(None, None))
        locked_cuisines = [
            c["_source"]
            for c in cuisines_resp["hits"]["hits"]
            if c["_source"]["cuisine_id"] not in unlocked and c["_source"].get("dish_count", 0) > 0
        ]
        names = [n for c in locked_cuisines for n in c.get("signature_dishes", [])]
        items: list[RecommendItem] = []
        if names:
            resp = await es.search(
                index=alias("dishes"), body=queries.cold_start_dishes_body(names, tasted_ids, k * 3)
            )
            docs = diversify([h["_source"] for h in resp["hits"]["hits"]], k)
            for doc in docs:
                item = RecommendItem(**_summary(doc))
                item.reason = f"你还没解锁「{doc.get('cuisine_name', '')}」，尝尝它的代表菜吧"
                items.append(item)
        return RecommendResponse(strategy="cold_start", items=items)

    anchor_mget = await es.mget(
        index=alias("dishes"), body={"ids": [r["dish_id"] for r in records]}
    )
    anchors = {d["_id"]: d["_source"] for d in anchor_mget["docs"] if d.get("found")}
    vectors, ratings, anchor_ids = [], [], []
    for record in records:
        doc = anchors.get(record["dish_id"])
        if doc and doc.get("embedding"):
            vectors.append(doc["embedding"])
            ratings.append(record["rating"])
            anchor_ids.append(record["dish_id"])
    if not vectors:
        return RecommendResponse(strategy="cold_start", items=[])
    profile = build_profile(vectors, ratings)

    clause = {"filter": [], "must_not": [{"ids": {"values": tasted_ids}}]}
    knn_resp = await es.search(
        index=alias("dishes"), body=queries.knn_search_body(profile, clause, k=k * 3, num_candidates=200)
    )
    candidate_ids = [h["_id"] for h in knn_resp["hits"]["hits"]]
    if not candidate_ids:
        return RecommendResponse(strategy="profile", items=[])
    cand_mget = await es.mget(index=alias("dishes"), body={"ids": candidate_ids})
    candidates = [d["_source"] for d in cand_mget["docs"] if d.get("found")]

    preferred: set[str] | None = None
    if explore:
        countries_resp = await es.search(index=alias("tastings"), body=queries.unlocked_countries_body())
        unlocked_countries = {b["key"] for b in countries_resp["aggregations"]["countries"]["buckets"]}
        preferred = {c.get("country") for c in candidates if c.get("country") not in unlocked_countries}

    selected = diversify(candidates, k, preferred_countries=preferred)
    items = []
    for doc in selected:
        emb = doc.get("embedding") or []
        best_i, best_sim = 0, -1.0
        for i, avec in enumerate(vectors):
            sim = _cosine(emb, avec)
            if sim > best_sim:
                best_i, best_sim = i, sim
        anchor = anchors[anchor_ids[best_i]]
        item = RecommendItem(**_summary(doc))
        item.reason = build_reason(doc, anchor, ratings[best_i])
        item.anchor_dish_id = anchor["dish_id"]
        item.similarity = round(best_sim, 4)
        items.append(item)
    return RecommendResponse(strategy="profile", items=items)