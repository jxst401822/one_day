from pydantic import BaseModel, Field


class EightMajor(BaseModel):
    unlocked: list[str] = Field(default_factory=list)
    locked: list[str] = Field(default_factory=list)


class CountryStat(BaseModel):
    country: str
    country_en: str = ""
    count: int
    avg_rating: float | None = None


class CuisineStat(BaseModel):
    cuisine_id: str
    cuisine_name: str = ""
    count: int


class FlavorStat(BaseModel):
    flavor: str
    count: int


class MonthStat(BaseModel):
    month: str
    count: int


class TopRated(BaseModel):
    dish_name: str
    rating: int


class PassportStats(BaseModel):
    total_tastings: int = 0
    distinct_dishes: int = 0
    countries_unlocked: int = 0
    countries_total: int = 0
    cuisines_unlocked: int = 0
    cuisines_total: int = 0
    eight_major: EightMajor = Field(default_factory=EightMajor)
    by_country: list[CountryStat] = Field(default_factory=list)
    by_cuisine: list[CuisineStat] = Field(default_factory=list)
    by_flavor: list[FlavorStat] = Field(default_factory=list)
    by_month: list[MonthStat] = Field(default_factory=list)
    top_rated: list[TopRated] = Field(default_factory=list)