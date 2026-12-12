from fastapi.testclient import TestClient

from app.domain.ingredients import normalize_ingredients
from app.main import app
from app.services.fridge_service import compute_matches

TOMATO_EGG = {
    "dish_id": "htc_test",
    "name_zh": "西红柿炒鸡蛋",
    "cuisine_name": "中国家常菜",
    "ingredients_raw": ["西红柿 2个", "鸡蛋 3个", "盐 适量", "油 适量", "葱 1根"],
    "ingredients_main": ["番茄", "鸡蛋", "葱"],
    "ingredient_count_main": 3,
}


def test_synonym_input_matches():
    normalized = normalize_ingredients(["西红柿", "鸡蛋"])
    assert normalized == ["番茄", "鸡蛋"]
    items = compute_matches([TOMATO_EGG], normalized, max_missing=1)
    assert len(items) == 1
    assert items[0]["matched"] == ["番茄", "鸡蛋"]
    assert items[0]["missing"] == ["葱"]
    assert abs(items[0]["coverage"] - 2 / 3) < 1e-3


def test_full_coverage_when_all_present():
    items = compute_matches([TOMATO_EGG], ["番茄", "鸡蛋", "葱"], max_missing=0)
    assert items[0]["missing"] == []
    assert items[0]["coverage"] == 1.0


def test_pantry_never_counts_as_missing():
    items = compute_matches([TOMATO_EGG], ["番茄", "鸡蛋", "葱"], max_missing=0)
    assert "盐" not in items[0]["missing"]
    assert "油" not in items[0]["missing"]


def test_max_missing_boundary():
    assert compute_matches([TOMATO_EGG], ["番茄"], max_missing=1) == []
    items = compute_matches([TOMATO_EGG], ["番茄"], max_missing=2)
    assert len(items) == 1
    assert items[0]["missing"] == ["鸡蛋", "葱"]


def test_sort_order_missing_then_coverage():
    other = {
        "dish_id": "x",
        "name_zh": "番茄蛋汤",
        "cuisine_name": "中国家常菜",
        "ingredients_main": ["番茄", "鸡蛋"],
        "ingredient_count_main": 2,
    }
    items = compute_matches([TOMATO_EGG, other], ["番茄", "鸡蛋"], max_missing=1)
    assert items[0]["dish_id"] == "x"
    assert items[1]["dish_id"] == "htc_test"


def test_empty_input_returns_422():
    client = TestClient(app)
    resp = client.post("/api/fridge", json={"ingredients": [], "max_missing": 1, "size": 20})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "empty_ingredients"
    resp2 = client.post("/api/fridge", json={"ingredients": ["  "], "max_missing": 1, "size": 20})
    assert resp2.status_code == 422