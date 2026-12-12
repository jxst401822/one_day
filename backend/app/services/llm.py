from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings


class LLMUnavailableError(Exception):
    pass


_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.dashscope_api_key, base_url=settings.dashscope_base_url)
    return _client


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
async def _chat(messages: list[dict], temperature: float = 0.3) -> str:
    resp = await _get_client().chat.completions.create(
        model=settings.llm_model, messages=messages, temperature=temperature
    )
    return resp.choices[0].message.content or ""


async def chat(messages: list[dict], temperature: float = 0.3) -> str:
    if not settings.llm_available:
        raise LLMUnavailableError("未配置百炼 LLM（DASHSCOPE_API_KEY / DASHSCOPE_BASE_URL / LLM_MODEL）")
    return await _chat(messages, temperature)