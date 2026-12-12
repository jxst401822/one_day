import pytest

from app.es.local_engine import LocalEngine
from app.services import recommend_service


def _dish(i, cuisine_id, cuisine_name, country, embedding):
    return {
        "dish_id": f"d{i}",
        "name_zh": f"菜{i}",
        "name_en": "",
        "cuisine_id": cuisine_id,
        "cuisine_name": cuisine_name,
        "country": country,
        "country_en": "",
        "category": "荤菜",
        "flavor_tags": ["辣"],
        "difficulty": 2,
        "image_url": "",
        "ingredients_main": ["辣椒"],
        "source": "test",
        "verified": True,
        "embedding": embedding,
    }


@pytest.fixture
async def engine(tmp_path, monkeypatch):
    eng = LocalEngine(tmp_path / "es")
    await eng.indices.create(index="fp_dishes_v1", body={})
    await eng.indices.put_alias(index="fp_dishes_v1", name="fp_dishes")
    await eng.indices.create(index="fp_cuisines_v1", body={})
    await eng.indices.put_alias(index="fp_cuisines_v1", name="fp_cuisines")
    await eng.indices.create(index="fp_tastings_v1", body={})
    await eng.indices.put_alias(index="fp_tastings_v1", name="fp_tastings")
    monkeypatch.setattr(recommend_service, "get_es", lambda: eng)
    return eng


async def _load_cuisines(eng):
    for cid, name, country, sig in [
        ("cn_sichuan", "川菜", "中国", ["菜0"]),
        ("cn_shandong", "鲁菜", "中国", ["菜1"]),
        ("jp", "日本料理", "日本", ["菜2"]),
    ]:
        await eng.index(
            index="fp_cuisines",
            id=cid,
            document={
                "cuisine_id": cid,
                "name_zh": name,
                "country": country,
                "country_en": "",
                "tags": [],
                "signature_dishes": sig,
                "dish_count": 1,
            },
        )


async def _load_dishes(eng):
    vecs = [[1.0, 0.0], [0.9, 0.1], [0.0, 1.0]]
    meta = [("cn_sichuan", "川菜", "中国"), ("cn_shandong", "鲁菜", "中国"), ("jp", "日本料理", "日本")]
    for i, (cid, cname, country) in enumerate(meta):
        await eng.index(index="fp_dishes", id=f"d{i}", document=_dish(i, cid, cname, country, vecs[i]))


async def _taste(eng, i, rating, dish_id, cuisine_id, cuisine_name, country):
    await eng.index(
        index="fp_tastings",
        id=f"t{i}",
        document={
            "tasting_id": f"t{i}",
            "user_id": "me",
            "dish_id": dish_id,
            "dish_name": f"菜{i}",
            "cuisine_id": cuisine_id,
            "cuisine_name": cuisine_name,
            "country": country,
            "country_en": "",
            "flavor_tags": ["辣"],
            "eaten_at": "2026-01-01",
            "rating": rating,
            "is_custom": False,
            "created_at": "2026-01-01T00:00:00Z",
        },
    )


async def test_cold_start(engine):
    await _load_cuisines(engine)
    await _load_dishes(engine)
    await _taste(engine, 0, 5, "d0", "cn_sichuan", "川菜", "中国")
    resp = await recommend_service.recommend(k=6)
    assert resp.strategy == "cold_start"
    assert resp.items
    assert all("解锁" in it.reason for it in resp.items)
    assert all(it.dish_id != "d0" for it in resp.items)


async def test_profile_excludes_tasted(engine):
    await _load_cuisines(engine)
    await _load_dishes(engine)
    await _taste(engine, 0, 5, "d0", "cn_sichuan", "川菜", "中国")
    await _taste(engine, 1, 5, "d0", "cn_sichuan", "川菜", "中国")
    await _taste(engine, 2, 4, "d0", "cn_sichuan", "川菜", "中国")
    resp = await recommend_service.recommend(k=6)
    assert resp.strategy == "profile"
    assert resp.items
    assert all(it.dish_id != "d0" for it in resp.items)
    assert all(it.reason.startswith("因为你给") for it in resp.items)
    assert all(it.similarity is not None for it in resp.items)