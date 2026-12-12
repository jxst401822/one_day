from pydantic import BaseModel, Field

from app.models.tasting import Tasting


class DishSummary(BaseModel):
    dish_id: str
    name_zh: str
    name_en: str = ""
    cuisine_id: str
    cuisine_name: str
    country: str
    country_en: str = ""
    category: str = ""
    flavor_tags: list[str] = Field(default_factory=list)
    difficulty: int | None = None
    image_url: str = ""
    source: str = ""
    verified: bool = False


class Dish(DishSummary):
    description_zh: str = ""
    ingredients_raw: list[str] = Field(default_factory=list)
    ingredients: list[str] = Field(default_factory=list)
    ingredients_main: list[str] = Field(default_factory=list)
    ingredient_count_main: int = 0
    steps: list[str] = Field(default_factory=list)
    source_url: str = ""


class DishDetail(Dish):
    tasted: bool = False
    my_tastings: list[Tasting] = Field(default_factory=list)


class SimilarDish(DishSummary):
    similarity: float = 0.0


class SimilarResponse(BaseModel):
    items: list[SimilarDish] = Field(default_factory=list)


class RecommendItem(DishSummary):
    reason: str = ""
    anchor_dish_id: str | None = None
    similarity: float | None = None


class RecommendResponse(BaseModel):
    strategy: str
    items: list[RecommendItem] = Field(default_factory=list)