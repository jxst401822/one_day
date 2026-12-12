import hashlib
import math

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.domain.ingredients import tokenize

_client: AsyncOpenAI | None = None
_query_cache: dict[str, list[float]] = {}


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.dashscope_api_key, base_url=settings.dashscope_base_url)
    return _client


def local_embedding(text: str, dims: int | None = None) -> list[float]:
    dims = dims or settings.embedding_dims
    vec = [0.0] * dims
    for tok in tokenize(text):
        weight = 0.4 if len(tok) == 1 else 1.0
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        vec[h % dims] += weight
        vec[(h // dims) % dims] += weight * 0.5
    norm = math.sqrt(sum(x * x for x in vec))
    if norm:
        vec = [round(x / norm, 6) for x in vec]
    return vec


@retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=1, max=10))
async def _embed_batch(texts: list[str], text_type: str) -> list[list[float]]:
    resp = await _get_client().embeddings.create(
        model=settings.embedding_model,
        input=texts,
        dimensions=settings.embedding_dims,
        extra_body={"text_type": text_type},
    )
    return [item.embedding for item in sorted(resp.data, key=lambda d: d.index)]


async def embed_texts(texts: list[str], text_type: str = "document") -> list[list[float]]:
    if not settings.embedding_available:
        return [local_embedding(t) for t in texts]
    out: list[list[float]] = []
    for i in range(0, len(texts), 10):
        out.extend(await _embed_batch(texts[i : i + 10], text_type))
    return out


async def embed_query(text: str) -> list[float]:
    if text in _query_cache:
        return _query_cache[text]
    vector = (await embed_texts([text], text_type="query"))[0]
    if len(_query_cache) > 512:
        _query_cache.clear()
    _query_cache[text] = vector
    return vector