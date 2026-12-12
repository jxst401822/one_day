import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from elasticsearch import NotFoundError

from app.config import alias, physical, settings
from app.es.client import AGENTIC_JSON_HEADERS, close_es, get_es
from app.es.mappings import cuisines_index_body, dishes_index_body, synonym_lines, tastings_index_body


async def ensure_collection(es, p: str, a: str, body: dict, recreate: bool) -> None:
    try:
        await es.perform_request("GET", f"/_slice_collection/{p}")
        exists = True
    except NotFoundError:
        exists = False
    if exists:
        if not recreate:
            print(f"{p} exists, skip (use --recreate)")
            return
        await es.perform_request("DELETE", f"/_slice_collection/{p}")
        print(f"deleted {p}")
    await es.perform_request(
        "PUT",
        f"/_slice_collection/{p}",
        body={**body, "aliases": {a: {}}},
        headers=AGENTIC_JSON_HEADERS,
    )
    await es.perform_request("PUT", f"/_slice_collection/{p}/slices/{settings.es_slice}")
    print(f"created collection {p} -> alias {a}, slice {settings.es_slice}")


async def main(recreate: bool) -> None:
    es = get_es()
    synonyms = synonym_lines()
    print(f"synonym groups: {len(synonyms)}")
    for name, builder in (
        ("cuisines", cuisines_index_body),
        ("dishes", dishes_index_body),
        ("tastings", tastings_index_body),
    ):
        p, a = physical(name), alias(name)
        if settings.es_slice:
            await ensure_collection(es, p, a, builder(synonyms), recreate)
            continue
        if await es.indices.exists(index=p):
            if recreate:
                await es.indices.delete(index=p)
                print(f"deleted {p}")
            else:
                print(f"{p} exists, skip (use --recreate)")
                continue
        await es.indices.create(index=p, body=builder(synonyms))
        await es.indices.put_alias(index=p, name=a)
        print(f"created {p} -> alias {a}")
    await close_es()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--recreate", action="store_true")
    args = parser.parse_args()
    asyncio.run(main(args.recreate))