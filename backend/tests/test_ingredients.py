from app.domain.ingredients import (
    main_ingredients,
    normalize,
    normalize_ingredients,
)


def test_synonym_normalization():
    assert normalize("西红柿") == "番茄"
    assert normalize("马铃薯") == "土豆"
    assert normalize("tomato") == "番茄"
    assert normalize("芫荽") == "香菜"


def test_quantity_and_modifier_stripping():
    assert normalize("西红柿 2个") == "番茄"
    assert normalize("土豆（去皮）300g") == "土豆"
    assert normalize("猪肉 200克 切丝") == "猪肉"
    assert normalize("盐 适量") == "盐"
    assert normalize("葱 少许") == "葱"


def test_pantry_excluded_from_main():
    ingredients = normalize_ingredients(["番茄 2个", "鸡蛋 3个", "盐 适量", "食用油 10ml", "葱 1根"])
    assert ingredients == ["番茄", "鸡蛋", "盐", "油", "葱"]
    main = main_ingredients(ingredients)
    assert main == ["番茄", "鸡蛋", "葱"]
    assert "盐" not in main and "油" not in main


def test_dedup_via_synonyms():
    assert normalize_ingredients(["西红柿", "番茄", "tomato"]) == ["番茄"]


def test_spice_names_not_broken_by_numeral_strip():
    assert normalize("八角 2个") == "八角"
    assert normalize("百合") == "百合"