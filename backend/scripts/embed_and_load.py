import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import BACKEND_ROOT, alias
from app.es.client import close_es, get_es
from app.services.embedding import embed_texts

PROCESSED = BACKEND_ROOT / "data" / "processed"


async def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


async def main() -> None:
    es = get_es()
    dishes = await load_jsonl(PROCESSED / "dishes.jsonl")
    cuisines = await load_jsonl(PROCESSED / "cuisines.jsonl")

    print(f"embedding {len(dishes)} dishes ...")
    vectors = await embed_texts([d["embedding_text"] for d in dishes], text_type="document")
    for d, vec in zip(dishes, vectors):
        d["embedding"] = vec
        await es.index(index=alias("dishes"), id=d["dish_id"], document=d)
    print(f"embedded & indexed {len(dishes)} dishes")

    print(f"embedding {len(cuisines)} cuisines ...")
    cvecs = await embed_texts([c["embedding_text"] for c in cuisines], text_type="document")
    for c, vec in zip(cuisines, cvecs):
        c["embedding"] = vec
        await es.index(index=alias("cuisines"), id=c["cuisine_id"], document=c)

    agg = await es.search(
        index=alias("dishes"),
        body={"size": 0, "aggs": {"by_cuisine": {"terms": {"field": "cuisine_id", "size": 200}}}},
    )
    counts = {b["key"]: b["doc_count"] for b in agg["aggregations"]["by_cuisine"]["buckets"]}
    for c in cuisines:
        c["dish_count"] = counts.get(c["cuisine_id"], 0)
        await es.index(index=alias("cuisines"), id=c["cuisine_id"], document=c)

    for name in ("dishes", "cuisines"):
        await es.indices.refresh(index=alias(name))
    print(f"done: dishes={len(dishes)} cuisines={len(cuisines)}")
    await close_es()


if __name__ == "__main__":
    asyncio.run(main())