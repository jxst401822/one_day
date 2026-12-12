import asyncio
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import BACKEND_ROOT, alias
from app.es import queries
from app.es.client import close_es, get_es


async def main() -> None:
    es = get_es()
    seed = json.loads((BACKEND_ROOT / "data" / "seed" / "tastings_seed.json").read_text(encoding="utf-8"))
    created = 0
    for entry in seed:
        resp = await es.search(index=alias("dishes"), body=queries.dishes_by_name_body([entry["dish_name"]], size=1))
        hits = resp["hits"]["hits"]
        if not hits:
            print(f"skip (dish not found): {entry['dish_name']}")
            continue
        dish = hits[0]["_source"]
        tasting_id = "seed_" + hashlib.md5((entry["dish_name"] + entry["eaten_at"]).encode()).hexdigest()[:12]
        doc = {
            "tasting_id": tasting_id,
            "user_id": "me",
            "dish_id": dish["dish_id"],
            "dish_name": dish["name_zh"],
            "cuisine_id": dish["cuisine_id"],
            "cuisine_name": dish["cuisine_name"],
            "country": dish["country"],
            "country_en": dish["country_en"],
            "flavor_tags": dish["flavor_tags"],
            "eaten_at": entry["eaten_at"],
            "city": entry.get("city", ""),
            "place": entry.get("place", ""),
            "rating": entry["rating"],
            "note": entry.get("note", ""),
            "is_custom": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await es.index(index=alias("tastings"), id=tasting_id, document=doc, refresh="wait_for")
        created += 1
    print(f"seeded {created} tastings")
    await close_es()


if __name__ == "__main__":
    asyncio.run(main())