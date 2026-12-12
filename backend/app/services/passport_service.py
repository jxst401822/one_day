from app.config import alias
from app.es import queries
from app.es.client import get_es
from app.models.passport import (
    CountryStat,
    CuisineStat,
    EightMajor,
    FlavorStat,
    MonthStat,
    PassportStats,
    TopRated,
)

EIGHT_MAJOR_ORDER = ["鲁菜", "川菜", "粤菜", "苏菜", "闽菜", "浙菜", "湘菜", "徽菜"]


async def get_stats() -> PassportStats:
    es = get_es()
    resp = await es.search(index=alias("tastings"), body=queries.passport_aggs_body())
    totals_resp = await es.search(index=alias("cuisines"), body=queries.cuisines_totals_body())
    aggs = resp["aggregations"]
    totals = totals_resp["aggregations"]

    tasted_cuisine_names = {b["key"] for b in aggs["tasted_cuisine_names"]["buckets"]}
    eight_names = [b["key"] for b in totals["eight_major"]["names"]["buckets"]]
    eight_names = [n for n in EIGHT_MAJOR_ORDER if n in eight_names] or eight_names
    unlocked = [n for n in eight_names if n in tasted_cuisine_names]
    locked = [n for n in eight_names if n not in tasted_cuisine_names]

    by_country = []
    for b in aggs["by_country"]["buckets"]:
        en_buckets = b.get("country_en", {}).get("buckets", [])
        avg = b.get("avg_rating", {}).get("value")
        by_country.append(
            CountryStat(
                country=b["key"],
                country_en=en_buckets[0]["key"] if en_buckets else "",
                count=b["doc_count"],
                avg_rating=round(avg, 1) if avg is not None else None,
            )
        )
    by_cuisine = []
    for b in aggs["by_cuisine"]["buckets"]:
        name_buckets = b.get("cuisine_name", {}).get("buckets", [])
        by_cuisine.append(
            CuisineStat(
                cuisine_id=b["key"],
                cuisine_name=name_buckets[0]["key"] if name_buckets else "",
                count=b["doc_count"],
            )
        )

    return PassportStats(
        total_tastings=resp["hits"]["total"]["value"],
        distinct_dishes=aggs["distinct_dishes"]["value"],
        countries_unlocked=aggs["countries_unlocked"]["value"],
        countries_total=totals["countries_total"]["value"],
        cuisines_unlocked=aggs["cuisines_unlocked"]["value"],
        cuisines_total=totals_resp["hits"]["total"]["value"],
        eight_major=EightMajor(unlocked=unlocked, locked=locked),
        by_country=by_country,
        by_cuisine=by_cuisine,
        by_flavor=[FlavorStat(flavor=b["key"], count=b["doc_count"]) for b in aggs["by_flavor"]["buckets"]],
        by_month=[MonthStat(month=b["key_as_string"], count=b["doc_count"]) for b in aggs["by_month"]["buckets"]],
        top_rated=[
            TopRated(dish_name=b["key"], rating=int(b["max_rating"]["value"]))
            for b in aggs["top_rated"]["buckets"]
        ],
    )