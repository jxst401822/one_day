from elasticsearch import AsyncElasticsearch

from app.config import alias, physical, settings
from app.es.local_engine import LocalEngine

_engine: AsyncElasticsearch | LocalEngine | None = None


def get_es() -> AsyncElasticsearch | LocalEngine:
    global _engine
    if _engine is None:
        if settings.local_es:
            _engine = LocalEngine(settings.local_es_path)
        else:
            _engine = AsyncElasticsearch(
                settings.es_url,
                basic_auth=(settings.es_username, settings.es_password),
                request_timeout=30,
                retry_on_timeout=True,
                max_retries=3,
            )
    return _engine


async def close_es() -> None:
    global _engine
    if _engine is not None:
        await _engine.close()
        _engine = None


__all__ = ["get_es", "close_es", "alias", "physical"]