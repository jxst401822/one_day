from typing import Literal

from pydantic import BaseModel, Field


class SearchFilters(BaseModel):
    country: list[str] = Field(default_factory=list)
    cuisine_id: list[str] = Field(default_factory=list)
    flavor_tags: list[str] = Field(default_factory=list)
    exclude_flavor_tags: list[str] = Field(default_factory=list)
    max_difficulty: int | None = None
    only_untasted: bool = False


class ParsedQuery(BaseModel):
    semantic_query: str
    flavor_tags: list[str] = Field(default_factory=list)
    exclude_flavor_tags: list[str] = Field(default_factory=list)
    country: list[str] = Field(default_factory=list)
    max_difficulty: int | None = None


class SearchRequest(BaseModel):
    q: str
    mode: Literal["hybrid", "keyword", "semantic"] = "hybrid"
    filters: SearchFilters = Field(default_factory=SearchFilters)
    page: int = Field(default=1, ge=1)
    size: int = Field(default=12, ge=1, le=50)
    explain: bool = False


class ExplainInfo(BaseModel):
    bm25_rank: int | None = None
    knn_rank: int | None = None
    rrf_score: float


class SearchHit(BaseModel):
    dish_id: str
    name_zh: str
    name_en: str = ""
    cuisine_name: str
    country: str
    flavor_tags: list[str] = Field(default_factory=list)
    difficulty: int | None = None
    image_url: str = ""
    tasted: bool = False
    highlight: dict[str, list[str]] = Field(default_factory=dict)
    score: float = 0.0
    explain: ExplainInfo | None = None


class FacetBucket(BaseModel):
    key: str
    count: int


class SearchResponse(BaseModel):
    total: int
    parsed_query: ParsedQuery | None = None
    items: list[SearchHit] = Field(default_factory=list)
    facets: dict[str, list[FacetBucket]] = Field(default_factory=dict)


class FridgeRequest(BaseModel):
    ingredients: list[str] = Field(default_factory=list)
    max_missing: int = Field(default=1, ge=0, le=3)
    size: int = Field(default=20, ge=1, le=50)


class FridgeItem(BaseModel):
    dish_id: str
    name_zh: str
    cuisine_name: str
    image_url: str = ""
    matched: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    coverage: float = 0.0


class FridgeResponse(BaseModel):
    normalized_input: list[str] = Field(default_factory=list)
    items: list[FridgeItem] = Field(default_factory=list)


class AskRequest(BaseModel):
    question: str


class AskSource(BaseModel):
    type: Literal["dish", "cuisine"]
    id: str
    title: str


class AskResponse(BaseModel):
    answer: str
    sources: list[AskSource] = Field(default_factory=list)