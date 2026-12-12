import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import alias, physical
from app.es.client import close_es, get_es
from app.es.mappings import cuisines_index_body, dishes_index_body, synonym_lines, tastings_index_body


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