from app.config import settings
from app.domain.ingredients import SYNONYM_MAP
from app.models.search import SearchFilters

DISH_SOURCE = {"excludes": ["embedding", "embedding_text"]}
CUISINE_SOURCE = {"excludes": ["embedding", "embedding_text"]}
KEYWORD_FIELDS = ["name_zh^4", "ingredients_raw^2", "description_zh^1.5", "steps^0.5", "name_en^2"]


def expand_synonyms(q: str) -> str:
    """Agent 引擎版不支持索引级同义词过滤器，在查询侧追加同组词保持召回。"""
    if not settings.es_slice:
        return q
    groups: dict[str, list[str]] = {}
    for variant, standard in SYNONYM_MAP.items():
        groups.setdefault(standard, []).append(variant)
    extra: dict[str, None] = {}
    for standard, variants in groups.items():
        terms = [standard, *variants]
        if any(t in q for t in terms):
            for t in terms:
                if t not in q:
                    extra.setdefault(t, None)
    return f"{q} {' '.join(extra)}" if extra else q


def filters_clause(filters: SearchFilters, tasted_ids: list[str] | None = None) -> dict:
    filter_: list[dict] = []
    must_not: list[dict] = []
    if filters.country:
        filter_.append({"terms": {"country": filters.country}})
    if filters.cuisine_id:
        filter_.append({"terms": {"cuisine_id": filters.cuisine_id}})
    if filters.flavor_tags:
        filter_.append({"terms": {"flavor_tags": filters.flavor_tags}})
    if filters.exclude_flavor_tags:
        must_not.append({"terms": {"flavor_tags": filters.exclude_flavor_tags}})
    if filters.max_difficulty is not None:
        filter_.append(
            {
                "bool": {
                    "should": [
                        {"range": {"difficulty": {"lte": filters.max_difficulty}}},
                        {"bool": {"must_not": [{"exists": {"field": "difficulty"}}]}},
                    ],
                    "minimum_should_match": 1,
                }
            }
        )
    if filters.only_untasted and tasted_ids:
        must_not.append({"ids": {"values": tasted_ids}})
    return {"filter": filter_, "must_not": must_not}


def keyword_search_body(
    q: str, clause: dict, size: int = 50, highlight: bool = True, facets: bool = False
) -> dict:
    body: dict = {
        "query": {
            "bool": {
                "must": [{"multi_match": {"query": expand_synonyms(q), "fields": KEYWORD_FIELDS, "type": "best_fields"}}],
                **clause,
            }
        },
        "size": size,
        "_source": DISH_SOURCE,
    }
    if highlight:
        body["highlight"] = {
            "pre_tags": ["<em>"],
            "post_tags": ["</em>"],
            "fields": {"name_zh": {}, "description_zh": {}},
        }
    if facets:
        body["aggs"] = {
            "country": {"terms": {"field": "country", "size": 50}},
            "cuisine_name": {"terms": {"field": "cuisine_name", "size": 50}},
            "flavor_tags": {"terms": {"field": "flavor_tags", "size": 30}},
        }
    return body


def knn_search_body(vector: list[float], clause: dict, k: int = 50, num_candidates: int = 200) -> dict:
    return {
        "knn": {
            "field": "embedding",
            "query_vector": vector,
            "k": k,
            "num_candidates": num_candidates,
            "filter": {"bool": clause},
        },
        "size": k,
        "_source": DISH_SOURCE,
    }


def native_rrf_body(q: str, vector: list[float], clause: dict, size: int) -> dict:
    return {
        "retriever": {
            "rrf": {
                "retrievers": [
                    {
                        "standard": {
                            "query": {
                                "bool": {
                                    "must": [
                                        {"multi_match": {"query": expand_synonyms(q), "fields": KEYWORD_FIELDS}}
                                    ],
                                    **clause,
                                }
                            }
                        }
                    },
                    {
                        "knn": {
                            "field": "embedding",
                            "query_vector": vector,
                            "k": 50,
                            "num_candidates": 200,
                            "filter": {"bool": clause},
                        }
                    },
                ],
                "rank_window_size": 100,
            }
        },
        "size": size,
        "_source": DISH_SOURCE,
    }


def similar_body(vector: list[float], exclude_id: str, k: int) -> dict:
    return {
        "knn": {
            "field": "embedding",
            "query_vector": vector,
            "k": k + 1,
            "num_candidates": 200,
            "filter": {"bool": {"must_not": [{"ids": {"values": [exclude_id]}}]}},
        },
        "size": k,
        "_source": DISH_SOURCE,
    }


def fridge_body(ingredients: list[str], size: int = 200) -> dict:
    return {
        "query": {"bool": {"should": [{"terms": {"ingredients_main": ingredients}}], "minimum_should_match": 1}},
        "size": size,
        "_source": DISH_SOURCE,
    }


def tastings_list_body(page: int, size: int, country: str | None, cuisine_id: str | None) -> dict:
    filter_: list[dict] = [{"term": {"user_id": "me"}}]
    if country:
        filter_.append({"term": {"country": country}})
    if cuisine_id:
        filter_.append({"term": {"cuisine_id": cuisine_id}})
    return {
        "query": {"bool": {"filter": filter_}},
        "sort": [{"eaten_at": "desc"}, {"created_at": "desc"}],
        "from": (page - 1) * size,
        "size": size,
    }


def tasted_ids_body() -> dict:
    return {
        "size": 0,
        "query": {"bool": {"filter": [{"term": {"user_id": "me"}}, {"exists": {"field": "dish_id"}}]}},
        "aggs": {"dish_ids": {"terms": {"field": "dish_id", "size": 10000}}},
    }


def passport_aggs_body() -> dict:
    return {
        "size": 0,
        "query": {"bool": {"filter": [{"term": {"user_id": "me"}}]}},
        "aggs": {
            "distinct_dishes": {"cardinality": {"field": "dish_id"}},
            "countries_unlocked": {"cardinality": {"field": "country"}},
            "cuisines_unlocked": {"cardinality": {"field": "cuisine_id"}},
            "by_country": {
                "terms": {"field": "country", "size": 100},
                "aggs": {
                    "avg_rating": {"avg": {"field": "rating"}},
                    "country_en": {"terms": {"field": "country_en", "size": 1}},
                },
            },
            "by_cuisine": {
                "terms": {"field": "cuisine_id", "size": 200},
                "aggs": {"cuisine_name": {"terms": {"field": "cuisine_name", "size": 1}}},
            },
            "by_flavor": {"terms": {"field": "flavor_tags", "size": 30}},
            "by_month": {
                "date_histogram": {
                    "field": "eaten_at",
                    "calendar_interval": "month",
                    "format": "yyyy-MM",
                    "min_doc_count": 1,
                }
            },
            "top_rated": {
                "terms": {"field": "dish_name", "size": 5, "order": {"max_rating": "desc"}},
                "aggs": {"max_rating": {"max": {"field": "rating"}}},
            },
            "tasted_cuisine_names": {"terms": {"field": "cuisine_name", "size": 200}},
        },
    }


def cuisines_totals_body() -> dict:
    return {
        "size": 0,
        "aggs": {
            "countries_total": {"cardinality": {"field": "country"}},
            "eight_major": {
                "filter": {"term": {"tags": "八大菜系"}},
                "aggs": {"names": {"terms": {"field": "name_zh.kw", "size": 8}}},
            },
        },
    }


def cuisine_list_body(country: str | None, tag: str | None) -> dict:
    filter_: list[dict] = []
    if country:
        filter_.append({"term": {"country": country}})
    if tag:
        filter_.append({"term": {"tags": tag}})
    return {
        "query": {"bool": {"filter": filter_}},
        "size": 200,
        "sort": [{"cuisine_id": "asc"}],
        "_source": CUISINE_SOURCE,
    }


def cuisine_dishes_body(cuisine_id: str, size: int = 100) -> dict:
    return {
        "query": {"term": {"cuisine_id": cuisine_id}},
        "size": size,
        "_source": DISH_SOURCE,
    }


def high_rated_tastings_body() -> dict:
    return {
        "query": {
            "bool": {
                "filter": [
                    {"term": {"user_id": "me"}},
                    {"range": {"rating": {"gte": 4}}},
                    {"exists": {"field": "dish_id"}},
                ]
            }
        },
        "size": 200,
    }


def unlocked_cuisines_body() -> dict:
    return {
        "size": 0,
        "query": {"bool": {"filter": [{"term": {"user_id": "me"}}]}},
        "aggs": {"cuisine_ids": {"terms": {"field": "cuisine_id", "size": 200}}},
    }


def cold_start_dishes_body(signature_names: list[str], tasted_ids: list[str], size: int) -> dict:
    return {
        "query": {
            "bool": {
                "filter": [{"terms": {"name_zh.kw": signature_names}}],
                "must_not": [{"ids": {"values": tasted_ids}}] if tasted_ids else [],
            }
        },
        "size": size,
        "_source": DISH_SOURCE,
    }


def dishes_by_name_body(names: list[str], size: int = 50) -> dict:
    return {"query": {"terms": {"name_zh.kw": names}}, "size": size, "_source": DISH_SOURCE}


def whitelist_aggs_body() -> dict:
    return {
        "size": 0,
        "aggs": {
            "flavor_tags": {"terms": {"field": "flavor_tags", "size": 100}},
            "country": {"terms": {"field": "country", "size": 200}},
        },
    }


def tastings_for_dish_body(dish_id: str) -> dict:
    return {
        "query": {"bool": {"filter": [{"term": {"user_id": "me"}}, {"term": {"dish_id": dish_id}}]}},
        "sort": [{"eaten_at": "desc"}],
        "size": 100,
    }


def cuisine_keyword_body(q: str, size: int = 20) -> dict:
    return {
        "query": {
            "bool": {
                "must": [
                    {
                        "multi_match": {
                            "query": expand_synonyms(q),
                            "fields": ["name_zh^3", "origin_story^1.5", "signature_dishes^2", "name_en^2"],
                        }
                    }
                ]
            }
        },
        "size": size,
        "_source": CUISINE_SOURCE,
    }


def unlocked_countries_body() -> dict:
    return {
        "size": 0,
        "query": {"bool": {"filter": [{"term": {"user_id": "me"}}]}},
        "aggs": {"countries": {"terms": {"field": "country", "size": 200}}},
    }