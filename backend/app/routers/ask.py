from fastapi import APIRouter

from app.models.search import AskRequest, AskResponse
from app.services.ask_service import ask

router = APIRouter(tags=["ask"])


@router.post("/ask", response_model=AskResponse)
async def ask_question(req: AskRequest) -> AskResponse:
    return await ask(req.question)