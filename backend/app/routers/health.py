from fastapi import APIRouter

from app.config import alias, settings
from app.es.client import get_es

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    es = get_es()
    info = await es.info()
    indices: dict[str, int] = {}
    for name in ("dishes", "cuisines", "tastings"):
        try:
            indices[alias(name)] = (await es.count(index=alias(name)))["count"]
        except Exception:
            indices[alias(name)] = -1
    return {
        "es": "ok",
        "es_version": info["version"]["number"],
        "indices": indices,
        "embedding": "ok" if settings.embedding_available else "local_fallback",
    }