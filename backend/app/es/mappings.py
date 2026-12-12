from app.config import settings
from app.domain.ingredients import SYNONYM_MAP


def synonym_lines() -> list[str]:
    groups: dict[str, list[str]] = {}
    for variant, standard in SYNONYM_MAP.items():
        groups.setdefault(standard, [])
        if variant != standard.lower():
            groups[standard].append(variant)
    lines = []
    for standard, variants in groups.items():
        if variants:
            lines.append(", ".join([standard, *variants]))
    return lines


def common_analysis(synonyms: list[str]) -> dict:
    # Agent 引擎版（Serverless）会剥离内联 synonyms 且不支持 synonyms API，同义词扩展改在查询时完成
    if settings.es_slice:
        return {
            "analyzer": {
                "zh_index": {"type": "custom", "tokenizer": "ik_max_word"},
                "zh_search": {"type": "custom", "tokenizer": "ik_smart"},
            },
        }
    return {
        "filter": {
            "food_synonym": {"type": "synonym_graph", "synonyms": synonyms},
        },
        "analyzer": {
            "zh_index": {"type": "custom", "tokenizer": "ik_max_word"},
            "zh_search": {"type": "custom", "tokenizer": "ik_smart", "filter": ["food_synonym"]},
        },
    }


def common_settings(synonyms: list[str]) -> dict:
    if settings.es_slice:
        # Serverless 忽略 number_of_shards/number_of_replicas
        return {"analysis": common_analysis(synonyms)}
    return {
        "number_of_shards": 1,
        "number_of_replicas": 0,
        "analysis": common_analysis(synonyms),
    }


def dishes_index_body(synonyms: list[str]) -> dict:
    return {
        "settings": common_settings(synonyms),
        "mappings": {
            "dynamic": "strict",
            "properties": {
                "dish_id": {"type": "keyword"},
                "name_zh": {
                    "type": "text",
                    "analyzer": "zh_index",
                    "search_analyzer": "zh_search",
                    "fields": {"kw": {"type": "keyword"}},
                },
                "name_en": {"type": "text", "analyzer": "english"},
                "cuisine_id": {"type": "keyword"},
                "cuisine_name": {"type": "keyword"},
                "country": {"type": "keyword"},
                "country_en": {"type": "keyword"},
                "category": {"type": "keyword"},
                "description_zh": {"type": "text", "analyzer": "zh_index", "search_analyzer": "zh_search"},
                "ingredients_raw": {"type": "text", "analyzer": "zh_index", "search_analyzer": "zh_search"},
                "ingredients": {"type": "keyword"},
                "ingredients_main": {"type": "keyword"},
                "ingredient_count_main": {"type": "integer"},
                "steps": {"type": "text", "analyzer": "zh_index", "search_analyzer": "zh_search"},
                "flavor_tags": {"type": "keyword"},
                "difficulty": {"type": "integer"},
                "image_url": {"type": "keyword", "index": False},
                "source": {"type": "keyword"},
                "source_url": {"type": "keyword", "index": False},
                "verified": {"type": "boolean"},
                "embedding_text": {"type": "text", "index": False},
                "embedding": {"type": "dense_vector", "dims": 1024, "index": True, "similarity": "cosine"},
            },
        },
    }


def cuisines_index_body(synonyms: list[str]) -> dict:
    return {
        "settings": common_settings(synonyms),
        "mappings": {
            "dynamic": "strict",
            "properties": {
                "cuisine_id": {"type": "keyword"},
                "name_zh": {
                    "type": "text",
                    "analyzer": "zh_index",
                    "search_analyzer": "zh_search",
                    "fields": {"kw": {"type": "keyword"}},
                },
                "name_en": {"type": "text", "analyzer": "english"},
                "country": {"type": "keyword"},
                "country_en": {"type": "keyword"},
                "region": {"type": "keyword"},
                "tags": {"type": "keyword"},
                "flavor_tags": {"type": "keyword"},
                "origin_story": {"type": "text", "analyzer": "zh_index", "search_analyzer": "zh_search"},
                "signature_dishes": {"type": "keyword"},
                "location": {"type": "geo_point"},
                "dish_count": {"type": "integer"},
                "source": {"type": "keyword"},
                "verified": {"type": "boolean"},
                "embedding_text": {"type": "text", "index": False},
                "embedding": {"type": "dense_vector", "dims": 1024, "index": True, "similarity": "cosine"},
            },
        },
    }


def tastings_index_body(synonyms: list[str]) -> dict:
    return {
        "settings": common_settings(synonyms),
        "mappings": {
            "dynamic": "strict",
            "properties": {
                "tasting_id": {"type": "keyword"},
                "user_id": {"type": "keyword"},
                "dish_id": {"type": "keyword"},
                "dish_name": {"type": "keyword"},
                "cuisine_id": {"type": "keyword"},
                "cuisine_name": {"type": "keyword"},
                "country": {"type": "keyword"},
                "country_en": {"type": "keyword"},
                "flavor_tags": {"type": "keyword"},
                "eaten_at": {"type": "date", "format": "yyyy-MM-dd"},
                "city": {"type": "keyword"},
                "place": {"type": "keyword"},
                "rating": {"type": "integer"},
                "note": {"type": "text", "analyzer": "zh_index", "search_analyzer": "zh_search"},
                "is_custom": {"type": "boolean"},
                "created_at": {"type": "date"},
            },
        },
    }