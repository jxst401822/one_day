import asyncio
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import BACKEND_ROOT, settings
from app.domain.ingredients import infer_flavor_tags, main_ingredients, normalize_ingredients

AREA_MAP = {
    "Algerian": "dz", "Australian": "au", "British": "gb", "Canadian": "ca",
    "Chinese": "cn_home", "Croatian": "hr", "Egyptian": "eg", "Filipino": "ph",
    "French": "fr", "Greek": "gr", "Indian": "in", "Irish": "ie", "Italian": "it",
    "Jamaican": "jm", "Japanese": "jp", "Kenyan": "ke", "Malaysian": "my",
    "Mexican": "mx", "Moroccan": "ma", "Polish": "pl", "Portuguese": "pt",
    "Russian": "ru", "Saudi Arabian": "sa", "Spanish": "es", "Syrian": "sy",
    "Thai": "th", "Tunisian": "tn", "Turkish": "tr", "Ukrainian": "ua",
    "Uruguayan": "uy", "Vietnamese": "vn", "American": "us", "German": "de",
    "Korean": "kr", "Dutch": "other", "Norwegian": "other", "New Zealand": "au",
}

CATEGORY_MAP = {
    "Beef": "荤菜", "Chicken": "荤菜", "Pork": "荤菜", "Lamb": "荤菜", "Goat": "荤菜",
    "Seafood": "水产", "Vegetarian": "素菜", "Vegan": "素菜", "Dessert": "甜品",
    "Breakfast": "早餐", "Starter": "前菜", "Side": "配菜", "Pasta": "主食",
    "Miscellaneous": "其他",
}

RAW = BACKEND_ROOT / "data" / "raw"
SEED = BACKEND_ROOT / "data" / "seed"
CACHE = BACKEND_ROOT / "data" / "cache" / "translate.json"
OUT = BACKEND_ROOT / "data" / "processed"


def htc_id(name: str) -> str:
    return "htc_" + hashlib.md5(name.encode("utf-8")).hexdigest()[:12]


def embedding_text(d: dict) -> str:
    return (
        f"{d['name_zh']}。菜系：{d['cuisine_name']}（{d['country']}）。"
        f"口味：{'、'.join(d['flavor_tags'])}。主要食材：{'、'.join(d['ingredients_main'])}。{d['description_zh']}"
    )


def finish(d: dict, cuisines: dict) -> dict:
    cuisine = cuisines[d["cuisine_id"]]
    d["cuisine_name"] = cuisine["name_zh"]
    d["country"] = cuisine["country"]
    d["country_en"] = cuisine["country_en"]
    d["ingredients"] = normalize_ingredients(d["ingredients_raw"])
    d["ingredients_main"] = main_ingredients(d["ingredients"])
    d["ingredient_count_main"] = len(d["ingredients_main"])
    d["flavor_tags"] = infer_flavor_tags(d["ingredients"], d["steps"], d.get("category"))
    desc = d["description_zh"]
    if d.get("category") == "汤" and "暖胃" not in desc and "冬天" not in desc:
        d["description_zh"] = (desc.rstrip("。") + "。冬天来上一碗，热乎暖胃。").lstrip("。")
    d["embedding_text"] = embedding_text(d)
    return d


async def translate_missing(meals: list[dict], cache: dict) -> None:
    missing = [m for m in meals if m["idMeal"] not in cache]
    if not missing or not settings.llm_available:
        return
    from app.services.llm import chat

    for meal in missing:
        prompt = (
            "把这道菜翻译成中文并写一句 30 字以内的中文介绍，只输出 JSON："
            '{"name_zh": str, "description_zh": str}。菜名：' + meal["strMeal"]
        )
        try:
            text = await chat([{"role": "user", "content": prompt}], temperature=0.2)
            text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
            cache[meal["idMeal"]] = json.loads(text)
        except Exception:
            continue
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


async def main() -> None:
    cuisines_list = json.loads((SEED / "cuisines_seed.json").read_text(encoding="utf-8"))
    cuisines = {c["cuisine_id"]: c for c in cuisines_list}
    signature_index: dict[str, str] = {}
    for c in cuisines_list:
        if c["country"] == "中国" and c["cuisine_id"] != "cn_home":
            for name in c["signature_dishes"]:
                signature_index.setdefault(name, c["cuisine_id"])

    dishes: list[dict] = []
    used_names: set[str] = set()

    htc = json.loads((RAW / "howtocook.json").read_text(encoding="utf-8"))
    for recipe in htc:
        name = recipe["name_zh"]
        if name in used_names:
            continue
        used_names.add(name)
        d = {
            "dish_id": htc_id(name),
            "name_zh": name,
            "name_en": "",
            "cuisine_id": signature_index.get(name, "cn_home"),
            "category": recipe["category"],
            "description_zh": recipe["description_zh"],
            "ingredients_raw": recipe["ingredients_raw"],
            "steps": recipe["steps"],
            "difficulty": recipe["difficulty"],
            "image_url": "",
            "source": "howtocook",
            "source_url": "https://github.com/Anduin2017/HowToCook/blob/master/dishes/" + recipe["source_path"],
            "verified": True,
        }
        dishes.append(finish(d, cuisines))

    raw_mdb = json.loads((RAW / "themealdb.json").read_text(encoding="utf-8"))
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    await translate_missing(raw_mdb["meals"], cache)
    skipped = 0
    for meal in raw_mdb["meals"]:
        tr = cache.get(meal["idMeal"], {})
        name_zh = tr.get("name_zh") or meal["strMeal"]
        if name_zh in used_names:
            skipped += 1
            continue
        used_names.add(name_zh)
        ingredients_raw = []
        for i in range(1, 21):
            ing = (meal.get(f"strIngredient{i}") or "").strip()
            measure = (meal.get(f"strMeasure{i}") or "").strip()
            if ing:
                ingredients_raw.append(f"{ing} {measure}".strip())
        steps = [s.strip() for s in re.split(r"\r?\n|(?<=\.)\s+", meal.get("strInstructions") or "") if len(s.strip()) > 3]
        d = {
            "dish_id": "mdb_" + meal["idMeal"],
            "name_zh": name_zh,
            "name_en": meal["strMeal"],
            "cuisine_id": AREA_MAP.get(meal.get("strArea", ""), "other"),
            "category": CATEGORY_MAP.get(meal.get("strCategory", ""), "其他"),
            "description_zh": tr.get("description_zh", ""),
            "ingredients_raw": ingredients_raw,
            "steps": steps,
            "difficulty": None,
            "image_url": meal.get("strMealThumb") or "",
            "source": "llm_translate" if tr else "themealdb",
            "source_url": f"https://www.themealdb.com/meal/{meal['idMeal']}",
            "verified": False,
        }
        dishes.append(finish(d, cuisines))

    counts: dict[str, int] = {}
    for d in dishes:
        counts[d["cuisine_id"]] = counts.get(d["cuisine_id"], 0) + 1

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "dishes.jsonl").open("w", encoding="utf-8") as f:
        for d in dishes:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    with (OUT / "cuisines.jsonl").open("w", encoding="utf-8") as f:
        for c in cuisines_list:
            c["dish_count"] = counts.get(c["cuisine_id"], 0)
            c["embedding_text"] = (
                f"{c['name_zh']}（{c['country']}）。{c['origin_story']}。代表菜：{'、'.join(c['signature_dishes'])}"
            )
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"dishes={len(dishes)} (htc={len(htc)}, mdb skipped dup={skipped}), cuisines={len(cuisines_list)}")


if __name__ == "__main__":
    asyncio.run(main())