from contextlib import asynccontextmanager

from elasticsearch import NotFoundError
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.errors import ApiError
from app.es.client import close_es
from app.routers import ask, cuisines, dishes, fridge, health, passport, recommend, search, tastings
from app.services.llm import LLMUnavailableError


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_es()


app = FastAPI(title="One day 日食记 · 美食护照", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error(code: str, message: str, status: int) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return _error(exc.code, exc.message, exc.status)


@app.exception_handler(LLMUnavailableError)
async def llm_unavailable_handler(request: Request, exc: LLMUnavailableError) -> JSONResponse:
    return _error("llm_unavailable", str(exc), 503)


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return _error("not_found", "资源不存在", 404)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    loc = ".".join(str(x) for x in first.get("loc", []))
    return _error("validation_error", f"参数校验失败：{loc} {first.get('msg', '')}", 422)


@app.exception_handler(Exception)
async def generic_handler(request: Request, exc: Exception) -> JSONResponse:
    return _error("internal_error", f"服务内部错误：{exc}", 500)


for router in (
    health.router,
    cuisines.router,
    dishes.router,
    search.router,
    fridge.router,
    tastings.router,
    passport.router,
    recommend.router,
    ask.router,
):
    app.include_router(router, prefix="/api")