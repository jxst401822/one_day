import re
from functools import lru_cache

from app.config import BACKEND_ROOT

_SEED = BACKEND_ROOT / "data" / "seed"

_CLEAN_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"[（(][^）)]*[）)]"),
    re.compile(r"\d+(\.\d+)?\s*(g|kg|ml|l|克|千克|公斤|斤|两|毫升|升|个|只|根|瓣|片|块|条|颗|粒|勺|汤匙|茶匙|大匙|小匙|杯|碗|把|张|份|滴|适量|少许)?", re.I),
    re.compile(r"(半|一|二|三|四|五|六|七|八|九|十)(个|只|根|瓣|片|块|条|颗|粒|勺|杯|碗|把|张|份|汤匙|茶匙|克|斤|两)"),
    re.compile(r"(适量|少许|若干|切丁|切丝|切片|切块|切段|切碎|剁碎|去皮|去籽|去核|洗净|清洗|泡发|焯水|打散|搅散|解冻|沥干|控干|备用|新鲜|中等大小|大号|小号)"),
    re.compile(r"[\s·・/\\\-—~～]+"),
]

FLAVOR_RULES: dict[str, list[str]] = {
    "辣": ["辣椒", "干辣椒", "小米辣", "辣椒粉", "豆瓣酱", "辣酱", "chili", "cayenne"],
    "麻": ["花椒", "麻椒", "sichuan pepper"],
    "甜": ["糖", "冰糖", "蜂蜜", "红糖", "sugar", "honey"],
    "酸": ["醋", "柠檬", "酸菜", "vinegar", "lemon"],
    "鲜": ["虾", "鱼", "蚝油", "鸡精", "高汤", "香菇", "海带", "扇贝", "seafood"],
    "咖喱": ["咖喱", "curry"],
    "孜然": ["孜然", "cumin"],
}


def _load_synonyms() -> dict[str, str]:
    mapping: dict[str, str] = {}
    path = _SEED / "ingredient_synonyms.txt"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = [p.strip() for p in line.split(",") if p.strip()]
            if not parts:
                continue
            standard = parts[0]
            for variant in parts:
                mapping[variant.lower()] = standard
    return mapping


def _load_pantry() -> set[str]:
    path = _SEED / "pantry_staples.txt"
    if not path.exists():
        return set()
    return {ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()}


SYNONYM_MAP = _load_synonyms()
PANTRY_STAPLES = _load_pantry()

_VARIANTS = sorted((v for v, s in SYNONYM_MAP.items() if v != s), key=len, reverse=True)
_SYNONYM_RE = re.compile("|".join(re.escape(v) for v in _VARIANTS), re.I) if _VARIANTS else None


def normalize(raw: str) -> str:
    text = raw.strip()
    for pattern in _CLEAN_PATTERNS:
        text = pattern.sub("", text)
    text = text.strip(" ，,。.、;；:：")
    if not text:
        return ""
    return SYNONYM_MAP.get(text.lower(), text)


def normalize_ingredients(raws: list[str]) -> list[str]:
    seen: dict[str, None] = {}
    for raw in raws:
        name = normalize(raw)
        if name:
            seen.setdefault(name, None)
    return list(seen)


def main_ingredients(ingredients: list[str]) -> list[str]:
    return [i for i in ingredients if i not in PANTRY_STAPLES]


def apply_synonyms(text: str) -> str:
    if _SYNONYM_RE is None:
        return text
    return _SYNONYM_RE.sub(lambda m: SYNONYM_MAP[m.group(0).lower()], text)


def infer_flavor_tags(ingredients: list[str], steps: list[str], category: str | None = None) -> list[str]:
    haystack = " ".join(ingredients) + " " + " ".join(steps)
    tags: list[str] = []
    for tag, keywords in FLAVOR_RULES.items():
        if any(kw in haystack for kw in keywords):
            tags.append(tag)
    if "辣" not in tags and "麻" not in tags and category in ("汤", "素菜", "soup", "vegetable"):
        tags.append("清淡")
    return tags


_STOP_CHARS = set("\u7684\u4e86\u548c\u4e0e\u53ca\u6216\u7b49\u4e4b\u5176\u6b64\u8be5\u5404\u6bcf\u4e8e\u4e3a\u4ee5")


@lru_cache(maxsize=4096)
def tokenize(text: str) -> tuple[str, ...]:
    text = apply_synonyms(text.lower())
    tokens: list[str] = []
    for word in re.findall(r"[a-z0-9]+", text):
        tokens.append(word)
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        tokens.extend(c for c in run if c not in _STOP_CHARS)
        if len(run) >= 2:
            tokens.extend(
                run[i : i + 2]
                for i in range(len(run) - 1)
                if not (_STOP_CHARS & set(run[i : i + 2]))
            )
        if 2 <= len(run) <= 4 and not (_STOP_CHARS & set(run)):
            tokens.append(run)
    return tuple(tokens)