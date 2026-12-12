from app.config import alias
from app.models.search import AskResponse, AskSource
from app.services import llm
from app.services.search_service import hybrid_top

SYSTEM_PROMPT = (
    "你是「日食记」美食资料库的问答助手。只能根据提供的上下文回答；"
    "上下文中没有的内容必须明确回答「资料库中没有相关信息」，不要编造。"
    "每个结论后用方括号附上来源标识，如 [dish:xxx] 或 [cuisine:xxx]。回答用中文，简洁准确。"
)


def _cuisine_context(doc: dict) -> str:
    return (
        f"[cuisine:{doc['cuisine_id']}] {doc['name_zh']}（{doc.get('country', '')}）\n"
        f"由来：{doc.get('origin_story', '')}\n代表菜：{'、'.join(doc.get('signature_dishes', []))}"
    )


def _dish_context(doc: dict) -> str:
    steps = " ".join(doc.get("steps", [])[:6])
    return (
        f"[dish:{doc['dish_id']}] {doc['name_zh']}（{doc.get('cuisine_name', '')}，{doc.get('country', '')}）\n"
        f"介绍：{doc.get('description_zh', '')}\n食材：{'、'.join(doc.get('ingredients', []))}\n做法摘要：{steps[:400]}"
    )


async def ask(question: str) -> AskResponse:
    cuisines = await hybrid_top(question, alias("cuisines"), k=4)
    dishes = await hybrid_top(question, alias("dishes"), k=4)
    context = "\n\n".join([_cuisine_context(c) for c in cuisines] + [_dish_context(d) for d in dishes])
    answer = await llm.chat(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"上下文：\n{context}\n\n问题：{question}"},
        ]
    )
    sources = [AskSource(type="cuisine", id=c["cuisine_id"], title=c["name_zh"]) for c in cuisines]
    sources += [AskSource(type="dish", id=d["dish_id"], title=d["name_zh"]) for d in dishes]
    return AskResponse(answer=answer, sources=sources)