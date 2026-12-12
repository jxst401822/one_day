import asyncio
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import BACKEND_ROOT

BASE = "https://www.themealdb.com/api/json/v1/1/"
OUT = BACKEND_ROOT / "data" / "raw" / "themealdb.json"


async def get_json(client: httpx.AsyncClient, path: str, tolerate: bool = False) -> dict | None:
    for attempt in range(5):
        try:
            resp = await client.get(BASE + path, timeout=30)
            return resp.json()
        except Exception:
            await asyncio.sleep(1 + attempt)
    if tolerate:
        return None
    raise RuntimeError(f"failed {path}")


async def main() -> None:
    async with httpx.AsyncClient() as client:
        areas = [m["strArea"] for m in (await get_json(client, "list.php?a=list"))["meals"]]
        sem = asyncio.Semaphore(4)

        async def fetch_area(area: str) -> list[str]:
            async with sem:
                data = await get_json(client, f"filter.php?a={area}", tolerate=True)
                return [m["idMeal"] for m in (data or {}).get("meals") or []]

        lists = await asyncio.gather(*(fetch_area(a) for a in areas))
        ids = list(dict.fromkeys(i for lst in lists for i in lst))
        print(f"areas={len(areas)} meals={len(ids)}")

        async def lookup(meal_id: str) -> dict | None:
            async with sem:
                data = await get_json(client, f"lookup.php?i={meal_id}", tolerate=True)
                meals = (data or {}).get("meals") or []
                return meals[0] if meals else None

        meals = [m for m in await asyncio.gather(*(lookup(i) for i in ids)) if m]
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps({"areas": areas, "meals": meals}, ensure_ascii=False), encoding="utf-8")
        print(f"saved {len(meals)} meals -> {OUT}")


if __name__ == "__main__":
    asyncio.run(main())