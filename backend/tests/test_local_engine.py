import pytest

from app.es.local_engine import LocalEngine


@pytest.fixture
async def engine(tmp_path):
    e = LocalEngine(tmp_path / "es")
    await e.indices.create(index="fp_dishes_v1", body={"settings": {}, "mappings": {}})
    await e.indices.put_alias(index="fp_dishes_v1", name="fp_dishes")
    docs = [
        {"dish_id": "d1", "name_zh": "番茄炒蛋", "ingredients_main": ["番茄", "鸡蛋"], "country": "中国", "rating": 5, "eaten_at": "2026-10-05", "embedding": [1.0, 0.0]},
        {"dish_id": "d2", "name_zh": "土豆炖牛肉", "ingredients_main": ["土豆", "牛肉"], "country": "中国", "rating": 4, "eaten_at": "2026-11-11", "embedding": [0.0, 1.0]},
        {"dish_id": "d3", "name_zh": "冬阴功汤", "ingredients_main": ["虾", "香茅"], "country": "泰国", "rating": 5, "eaten_at": "2026-10-20", "embedding": [0.7, 0.7]},
    ]
    for d in docs:
        await e.index(index="fp_dishes", id=d["dish_id"], document=d)
    return e


async def test_terms_and_synonym_search(engine):
    resp = await engine.search(index="fp_dishes", body={"query": {"terms": {"ingredients_main": ["番茄"]}}})
    assert [h["_id"] for h in resp["hits"]["hits"]] == ["d1"]
    resp = await engine.search(
        index="fp_dishes",
        body={"query": {"multi_match": {"query": "西红柿", "fields": ["name_zh^4", "ingredients_main^2"]}}},
    )
    assert resp["hits"]["hits"][0]["_id"] == "d1"


async def test_knn_ordering(engine):
    resp = await engine.search(
        index="fp_dishes",
        body={"knn": {"field": "embedding", "query_vector": [1.0, 0.0], "k": 2, "num_candidates": 10}},
    )
    assert [h["_id"] for h in resp["hits"]["hits"]] == ["d1", "d3"]


async def test_bool_filter_and_must_not(engine):
    body = {
        "query": {
            "bool": {
                "filter": [{"term": {"country": "中国"}}],
                "must_not": [{"ids": {"values": ["d1"]}}],
            }
        }
    }
    resp = await engine.search(index="fp_dishes", body=body)
    assert [h["_id"] for h in resp["hits"]["hits"]] == ["d2"]


async def test_aggregations(engine):
    body = {
        "size": 0,
        "aggs": {
            "by_country": {
                "terms": {"field": "country", "size": 10},
                "aggs": {"avg_rating": {"avg": {"field": "rating"}}},
            },
            "distinct": {"cardinality": {"field": "dish_id"}},
            "by_month": {"date_histogram": {"field": "eaten_at", "calendar_interval": "month", "format": "yyyy-MM"}},
        },
    }
    resp = await engine.search(index="fp_dishes", body=body)
    aggs = resp["aggregations"]
    buckets = {b["key"]: b for b in aggs["by_country"]["buckets"]}
    assert buckets["中国"]["doc_count"] == 2
    assert buckets["中国"]["avg_rating"]["value"] == 4.5
    assert aggs["distinct"]["value"] == 3
    months = {b["key_as_string"]: b["doc_count"] for b in aggs["by_month"]["buckets"]}
    assert months == {"2026-10": 2, "2026-11": 1}


async def test_highlight_wraps_em(engine):
    resp = await engine.search(
        index="fp_dishes",
        body={
            "query": {"multi_match": {"query": "番茄", "fields": ["name_zh"]}},
            "highlight": {"fields": {"name_zh": {}}},
        },
    )
    assert "<em>番茄</em>" in resp["hits"]["hits"][0]["highlight"]["name_zh"][0]


async def test_mget_and_delete(engine):
    resp = await engine.mget(index="fp_dishes", body={"ids": ["d1", "nope"]})
    assert resp["docs"][0]["found"] is True
    assert resp["docs"][1]["found"] is False
    await engine.delete(index="fp_dishes", id="d1")
    assert (await engine.count(index="fp_dishes"))["count"] == 2


async def test_persistence_across_instances(tmp_path):
    e1 = LocalEngine(tmp_path / "es2")
    await e1.indices.create(index="idx_v1", body={})
    await e1.indices.put_alias(index="idx_v1", name="idx")
    await e1.index(index="idx", id="a", document={"name_zh": "测试"})
    e2 = LocalEngine(tmp_path / "es2")
    resp = await e2.search(index="idx", body={"query": {"match_all": {}}})
    assert resp["hits"]["total"]["value"] == 1


async def test_returned_docs_are_isolated_copies(engine):
    src = (await engine.get(index="fp_dishes", id="d1"))["_source"]
    src.pop("embedding", None)
    src["ingredients_main"].append("污染")
    again = (await engine.get(index="fp_dishes", id="d1"))["_source"]
    assert again.get("embedding") == [1.0, 0.0]
    assert again["ingredients_main"] == ["番茄", "鸡蛋"]
    mget = await engine.mget(index="fp_dishes", body={"ids": ["d1"]})
    assert mget["docs"][0]["_source"].get("embedding") == [1.0, 0.0]
    hit = (await engine.search(index="fp_dishes", body={"query": {"term": {"dish_id": "d1"}}}))["hits"]["hits"][0]
    hit["_source"]["name_zh"] = "改"
    assert (await engine.get(index="fp_dishes", id="d1"))["_source"]["name_zh"] == "番茄炒蛋"