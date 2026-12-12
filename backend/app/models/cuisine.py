from pydantic import BaseModel, Field

from app.models.dish import DishSummary


class Location(BaseModel):
    lat: float
    lon: float


class Cuisine(BaseModel):
    cuisine_id: str
    name_zh: str
    name_en: str = ""
    country: str
    country_en: str = ""
    region: str = ""
    tags: list[str] = Field(default_factory=list)
    flavor_tags: list[str] = Field(default_factory=list)
    origin_story: str = ""
    signature_dishes: list[str] = Field(default_factory=list)
    location: Location | None = None
    dish_count: int = 0
    source: str = "llm_draft"
    verified: bool = False


class CuisineListItem(Cuisine):
    tasted: bool = False


class CuisineListResponse(BaseModel):
    items: list[CuisineListItem] = Field(default_factory=list)


class CuisineDetail(Cuisine):
    tasted: bool = False
    dishes: list[DishSummary] = Field(default_factory=list)