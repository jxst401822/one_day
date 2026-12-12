import json

from app.config import alias, settings
from app.domain.rrf import rrf
from app.errors import ApiError
from app.es import queries
from app.es.client import get_es
from app.models.search import (
    FacetBucket,
    ParsedQuery,
    SearchFilters,
    SearchHit,
    SearchRequest,
    SearchResponse,
    ExplainInfo,
)
from app.services import llm
from app.services.embedding import embed_query

_whitelist: dict[str, set[str]] | None = None


async def get_tasted_ids() -> set[str]:
    resp = await get_es().search(index=alias("tastings"), body=queries.tasted_ids_body())
    return {b["key"] for b in resp["aggregations"]["dish_ids"]["buckets"]}


async def _get_whitelist() -> dict[str, set[str]]:
    global _whitelist
    if _whitelist is None:
        resp = await get_es().search(index=alias("dishes"), body=queries.whitelist_aggs_body())
        aggs = resp["aggregations"]
        _whitelist = {
            "flavor_tags": {b["key"] for b in aggs["flavor_tags"]["buckets"]},
            "country": {b["key"] for b in aggs["country"]["buckets"]},
        }
    return _whitelist


async def parse_query(q: str) -> ParsedQuery | None:
    if not settings.llm_available:
        return None
    prompt = (
        "把用户的美食搜索解析为严格 JSON，不要输出其他文本。字段："
        '{"semantic_query": str, "flavor_tags": [], "exclude_flavor_tags": [], "country": [], "max_difficulty": int|null}。'
        "flavor_tags 可选值：辣、麻、甜、酸、鲜、咖喱、孜然、清淡。"
        "semantic_query 保留适合语义检索的描述。用户查询：" + q
    )
    try:
        text = await llm.chat([{"role": "user", "content": prompt}], temperature=0.0)
        text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = ParsedQuery.model_validate(json.loads(text))
        whitelist = await _get_whitelist()
        parsed.flavor_tags = [t for t in parsed.flavor_tags if t in whitelist["flavor_tags"]]
        parsed.exclude_flavor_tags = [t for t in parsed.exclude_flavor_tags if t in whitelist["flavor_tags"]]
        parsed.country = [c for c in parsed.country if c in whitelist["country"]]
        return parsed
    except Exception:
        return None


def _hit_from_doc(doc: dict, tasted: set[str], score: float) -> SearchHit:
    return SearchHit(
        dish_id=doc["dish_id"],
        name_zh=doc["name_zh"],
        name_en=doc.get("name_en", ""),
        cuisine_name=doc.get("cuisine_name", ""),
        country=doc.get("country", ""),
        flavor_tags=doc.get("flavor_tags", []),
        difficulty=doc.get("difficulty"),
        image_url=doc.get("image_url", ""),
        tasted=doc["dish_id"] in tasted,
        score=round(score, 6),
    )


async def search(req: SearchRequest) -> SearchResponse:
    es = get_es()
    tasted = await get_tasted_ids()
    q = req.q
    filters = req.filters
    parsed: ParsedQuery | None = None
    if settings.enable_query_parser:
        parsed = await parse_query(q)
        if parsed:
            filters = SearchFilters(
                country=[*filters.country, *parsed.country],
                cuisine_id=filters.cuisine_id,
                flavor_tags=[*filters.flavor_tags, *parsed.flavor_tags],
                exclude_flavor_tags=[*filters.exclude_flavor_tags, *parsed.exclude_flavor_tags],
                max_difficulty=parsed.max_difficulty if parsed.max_difficulty is not None else filters.max_difficulty,
                only_untasted=filters.only_untasted,
            )
            if parsed.semantic_query:
                q = parsed.semantic_query

    clause = queries.filters_clause(filters, sorted(tasted))
    kw_resp = await es.search(
        index=alias("dishes"), body=queries.keyword_search_body(q, clause, size=50, facets=True)
    )
    kw_hits = kw_resp["hits"]["hits"]
    highlights = {h["_id"]: h.get("highlight", {}) for h in kw_hits}
    facets = {
        name: [FacetBucket(key=b["key"], count=b["doc_count"]) for b in agg["buckets"]]
        for name, agg in kw_resp.get("aggregations", {}).items()
    }

    bm25_ids = [h["_id"] for h in kw_hits]
    knn_ids: list[str] = []
    native_fused: list[tuple[str, float]] | None = None
    if req.mode in ("hybrid", "semantic"):
        vector = await embed_query(q)
        if req.mode == "hybrid" and settings.use_es_native_rrf and not settings.local_es:
            native_resp = await es.search(
                index=alias("dishes"),
                body=queries.native_rrf_body(q, vector, clause, size=req.page * req.size),
            )
            native_fused = [(h["_id"], h["_score"]) for h in native_resp["hits"]["hits"]]
        else:
            knn_resp = await es.search(
                index=alias("dishes"), body=queries.knn_search_body(vector, clause, k=50, num_candidates=200)
            )
            knn_ids = [h["_id"] for h in knn_resp["hits"]["hits"]]

    bm25_rank = {doc_id: i for i, doc_id in enumerate(bm25_ids, start=1)}
    knn_rank = {doc_id: i for i, doc_id in enumerate(knn_ids, start=1)}

    if native_fused is not None:
        fused = native_fused
        total = len(native_fused)
    elif req.mode == "hybrid":
        fused = rrf([bm25_ids, knn_ids])
        total = len(fused)
    elif req.mode == "keyword":
        fused = [(h["_id"], h["_score"]) for h in kw_hits]
        total = kw_resp["hits"]["total"]["value"]
    else:
        knn_scores = {h["_id"]: h["_score"] for h in knn_resp["hits"]["hits"]}
        fused = [(doc_id, knn_scores[doc_id]) for doc_id in knn_ids]
        total = len(fused)

    start = (req.page - 1) * req.size
    page_ids = [doc_id for doc_id, _ in fused[start : start + req.size]]
    docs: dict[str, dict] = {}
    if page_ids:
        mget = await es.mget(index=alias("dishes"), body={"ids": page_ids})
        docs = {d["_id"]: d["_source"] for d in mget["docs"] if d.get("found")}

    items: list[SearchHit] = []
    for doc_id, score in fused[start : start + req.size]:
        if doc_id not in docs:
            continue
        hit = _hit_from_doc(docs[doc_id], tasted, score)
        hit.highlight = highlights.get(doc_id, {})
        if req.explain:
            hit.explain = ExplainInfo(
                bm25_rank=bm25_rank.get(doc_id) if req.mode != "semantic" else None,
                knn_rank=knn_rank.get(doc_id) if req.mode != "keyword" else None,
                rrf_score=round(score, 6),
            )
        items.append(hit)

    return SearchResponse(total=total, parsed_query=parsed, items=items, facets=facets)


async def hybrid_top(q: str, index: str, k: int = 4) -> list[dict]:
    es = get_es()
    clause = {"filter": [], "must_not": []}
    if index == alias("dishes"):
        kw_body = queries.keyword_search_body(q, clause, size=20, highlight=False)
    else:
        kw_body = queries.cuisine_keyword_body(q, size=20)
    kw_resp = await es.search(index=index, body=kw_body)
    vector = await embed_query(q)
    knn_resp = await es.search(
        index=index, body=queries.knn_search_body(vector, clause, k=20, num_candidates=100)
    )
    fused = rrf([[h["_id"] for h in kw_resp["hits"]["hits"]], [h["_id"] for h in knn_resp["hits"]["hits"]]])
    ids = [doc_id for doc_id, _ in fused[:k]]
    if not ids:
        return []
    mget = await es.mget(index=index, body={"ids": ids})
    return [d["_source"] for d in mget["docs"] if d.get("found")]