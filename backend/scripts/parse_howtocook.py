import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import BACKEND_ROOT

CATEGORY_MAP = {
    "meat_dish": "荤菜",
    "vegetable_dish": "素菜",
    "aquatic": "水产",
    "soup": "汤",
    "staple": "主食",
    "breakfast": "早餐",
    "dessert": "甜品",
    "drink": "饮品",
}
SKIP_DIRS = {"template", "condiment", "semi-finished"}


def clean_inline(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[`*_]", "", text)
    return text.strip()


def extract_section(text: str, header: str) -> str:
    m = re.search(rf"^##\s*{re.escape(header)}[^\n]*\n(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def parse_recipe(path: Path, dishes_root: Path) -> dict | None:
    rel = path.relative_to(dishes_root)
    top = rel.parts[0]
    if top in SKIP_DIRS:
        return None
    category = CATEGORY_MAP.get(top, "其他")
    text = path.read_text(encoding="utf-8")
    title_m = re.search(r"^#\s+(.+)$", text, re.M)
    if not title_m:
        return None
    name = clean_inline(title_m.group(1)).removesuffix("的做法").strip()

    description = ""
    for line in text[title_m.end():].splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("预估"):
            continue
        description = clean_inline(line)
        break

    stars = re.findall(r"★+", text)
    difficulty = max((len(s) for s in stars), default=0) or None

    ingredients_raw = [
        clean_inline(m.group(1))
        for m in re.finditer(r"^[*\-]\s+(.+)$", extract_section(text, "必备原料和工具"), re.M)
    ]

    steps: list[str] = []
    for line in extract_section(text, "操作").splitlines():
        numbered = re.match(r"^\s*\d+[\.、]\s*(.*)$", line)
        bullet = re.match(r"^\s+[*\-]\s+(.*)$", line)
        if numbered:
            content = clean_inline(numbered.group(1))
            if content:
                steps.append(content)
        elif bullet and steps:
            content = clean_inline(bullet.group(1))
            if content:
                steps[-1] += "；" + content
        elif line.strip() and steps and not line.startswith("#"):
            steps[-1] += " " + clean_inline(line)

    return {
        "name_zh": name,
        "category": category,
        "description_zh": description,
        "ingredients_raw": ingredients_raw,
        "steps": steps,
        "difficulty": difficulty,
        "source_path": str(rel).replace("\\", "/"),
    }


def main() -> None:
    repo = Path(sys.argv[1]) if len(sys.argv) > 1 else BACKEND_ROOT / "data" / "raw" / "HowToCook"
    dishes_root = repo / "dishes"
    recipes = []
    for path in sorted(dishes_root.rglob("*.md")):
        parsed = parse_recipe(path, dishes_root)
        if parsed and parsed["ingredients_raw"]:
            recipes.append(parsed)
    out = BACKEND_ROOT / "data" / "raw" / "howtocook.json"
    out.write_text(json.dumps(recipes, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"parsed {len(recipes)} recipes -> {out}")


if __name__ == "__main__":
    main()