from pydantic import BaseModel, Field


class Tasting(BaseModel):
    tasting_id: str
    user_id: str = "me"
    dish_id: str | None = None
    dish_name: str
    cuisine_id: str
    cuisine_name: str = ""
    country: str = ""
    country_en: str = ""
    flavor_tags: list[str] = Field(default_factory=list)
    eaten_at: str
    city: str = ""
    place: str = ""
    rating: int = Field(ge=1, le=5)
    note: str = ""
    is_custom: bool = False
    created_at: str = ""


class TastingCreate(BaseModel):
    dish_id: str | None = None
    dish_name: str | None = None
    cuisine_id: str | None = None
    eaten_at: str
    city: str = ""
    place: str = ""
    rating: int = Field(ge=1, le=5)
    note: str = ""


class TastingUpdate(BaseModel):
    eaten_at: str | None = None
    city: str | None = None
    place: str | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    note: str | None = None


class TastingListResponse(BaseModel):
    total: int
    items: list[Tasting] = Field(default_factory=list)