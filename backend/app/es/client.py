from elasticsearch import AsyncElasticsearch

from app.config import alias, physical, settings
from app.es.local_engine import LocalEngine

# Agent 引擎版要求 Accept 与 Content-Type 的 compatible-with 版本一致
AGENTIC_JSON_HEADERS = {
    "Accept": "application/vnd.elasticsearch+json; compatible-with=8",
    "Content-Type": "application/vnd.elasticsearch+json; compatible-with=8",
}

_SLICE_SUFFIXES = (
    "/_search",
    "/_count",
    "/_mget",
    "/_bulk",
    "/_msearch",
    "/_update_by_query",
    "/_delete_by_query",
    "/_search/template",
    "/_async_search",
    "/_validate/query",
    "/_search_shards",
)
_SLICE_INFIXES = ("/_doc/", "/_create/", "/_update/", "/_source/", "/_explain/")


def _needs_slice(path: str) -> bool:
    return path.endswith(_SLICE_SUFFIXES) or any(s in path for s in _SLICE_INFIXES)


class AgenticElasticsearch(AsyncElasticsearch):
    """Agent 引擎版：Collection 的数据读写必须携带 _slice；管理与 _refresh 路径除外。"""

    async def perform_request(
        self,
        method: str,
        path: str,
        *,
        params=None,
        headers=None,
        body=None,
        endpoint_id=None,
        path_parts=None,
    ):
        if settings.es_slice and _needs_slice(path):
            params = {**(params or {}), "_slice": settings.es_slice}
        return await super().perform_request(
            method,
            path,
            params=params,
            headers=headers,
            body=body,
            endpoint_id=endpoint_id,
            path_parts=path_parts,
        )


_engine: AsyncElasticsearch | LocalEngine | None = None


def get_es() -> AsyncElasticsearch | LocalEngine:
    global _engine
    if _engine is None:
        if settings.local_es:
            _engine = LocalEngine(settings.local_es_path)
        else:
            cls = AgenticElasticsearch if settings.es_slice else AsyncElasticsearch
            _engine = cls(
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


__all__ = ["get_es", "close_es", "alias", "physical", "AgenticElasticsearch", "AGENTIC_JSON_HEADERS"]