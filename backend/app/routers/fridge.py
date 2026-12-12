from fastapi import APIRouter

from app.errors import ApiError
from app.models.search import FridgeRequest, FridgeResponse
from app.services.fridge_service import fridge

router = APIRouter(tags=["fridge"])


@router.post("/fridge", response_model=FridgeResponse)
async def fridge_dishes(req: FridgeRequest) -> FridgeResponse:
    if not [i for i in req.ingredients if i.strip()]:
        raise ApiError("empty_ingredients", "请至少输入一种食材", 422)
    try:
        return await fridge(req)
    except ValueError:
        raise ApiError("empty_ingredients", "请至少输入一种有效食材", 422)