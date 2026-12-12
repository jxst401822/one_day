"""离线本地引擎：在未配置阿里云 ES 时提供与 AsyncElasticsearch 相同调用面的内置实现。

仅实现本项目 queries.py 用到的 DSL 子集（bool/multi_match/terms/term/ids/range/exists、
knn、terms/avg/max/cardinality/date_histogram/filter 聚合、高亮、排序、分页）。
数据持久化在 LOCAL_ES_DIR 下的 JSON 文件中。配置 ES_URL 后自动切换真实 ES，本模块不参与。
"""

import copy
import json
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from elasticsearch import BadRequestError, NotFoundError

from app.domain.ingredients import apply_synonyms, tokenize


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _token_weight(tok: str) -> float:
    return 0.4 if len(tok) == 1 and "\u4e00" <= tok <= "\u9fff" else 1.0


def _field_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return " ".join(str(v) for v in value)
    return str(value)


def _field_value(source: dict, field: str):
    if field.endswith(".kw"):
        field = field[:-3]
    return source.get(field)


def _text_score(q: str, fields: list[str], source: dict) -> float | None:
    q_tokens = tokenize(q)
    if not q_tokens:
        return 1.0
    q_norm = re.sub(r"\s+", "", apply_synonyms(q.lower()))
    best = 0.0
    matched_any = False
    for spec in fields:
        name, _, boost_s = spec.partition("^")
        boost = float(boost_s) if boost_s else 1.0
        text = _field_text(_field_value(source, name))
        if not text:
            continue
        tf = Counter(tokenize(text))
        score = 0.0
        for tok in set(q_tokens):
            n = tf.get(tok, 0)
            if n:
                matched_any = True
                score += boost * _token_weight(tok) * (1 + 0.3 * min(n - 1, 4))
        text_norm = re.sub(r"\s+", "", apply_synonyms(text.lower()))
        if len(q_norm) >= 2 and q_norm in text_norm:
            score += 3.0 * boost
        best = max(best, score)
    return best if matched_any else None


def _range_match(value, cond: dict) -> bool:
    if value is None:
        return False
    for op, bound in cond.items():
        if op == "gte" and not value >= bound:
            return False
        if op == "gt" and not value > bound:
            return False
        if op == "lte" and not value <= bound:
            return False
        if op == "lt" and not value < bound:
            return False
    return True


def _score_doc(doc_id: str, source: dict, q: dict) -> float | None:
    if "match_all" in q:
        return 1.0
    if "bool" in q:
        b = q["bool"]
        for clause in b.get("must_not", []):
            if _score_doc(doc_id, source, clause) is not None:
                return None
        for clause in b.get("filter", []):
            if _score_doc(doc_id, source, clause) is None:
                return None
        score = 0.0
        must = b.get("must", [])
        for clause in must:
            s = _score_doc(doc_id, source, clause)
            if s is None:
                return None
            score += s
        should = b.get("should", [])
        should_scores = []
        for clause in should:
            s = _score_doc(doc_id, source, clause)
            if s is not None:
                should_scores.append(s)
        msm = b.get("minimum_should_match", 1 if not must and not b.get("filter") else 0)
        if should and len(should_scores) < msm:
            return None
        score += sum(should_scores)
        return score if (must or should) else 1.0
    if "multi_match" in q:
        mm = q["multi_match"]
        return _text_score(mm["query"], mm["fields"], source)
    if "match" in q:
        field, spec = next(iter(q["match"].items()))
        text = spec["query"] if isinstance(spec, dict) else spec
        return _text_score(text, [field], source)
    if "term" in q:
        field, spec = next(iter(q["term"].items()))
        expected = spec["value"] if isinstance(spec, dict) else spec
        value = _field_value(source, field)
        values = value if isinstance(value, list) else [value]
        return 1.0 if expected in values else None
    if "terms" in q:
        field, expected = next(iter(q["terms"].items()))
        value = _field_value(source, field)
        values = set(value if isinstance(value, list) else [value])
        return 1.0 if values.intersection(expected) else None
    if "ids" in q:
        return 1.0 if doc_id in q["ids"]["values"] else None
    if "range" in q:
        field, cond = next(iter(q["range"].items()))
        return 1.0 if _range_match(_field_value(source, field), cond) else None
    if "exists" in q:
        return 1.0 if _field_value(source, q["exists"]["field"]) is not None else None
    raise BadRequestError(f"local engine: unsupported query {list(q)}", None, {})


def _highlight(value: str, q: str) -> str | None:
    terms: set[str] = set()
    for text in (q, apply_synonyms(q)):
        for run in re.findall(r"[\u4e00-\u9fff]+", text):
            if 2 <= len(run) <= 4:
                terms.add(run)
            terms.update(run[i : i + 2] for i in range(len(run) - 1))
        terms.update(w for w in re.findall(r"[a-zA-Z]{2,}", text))
    spans: list[tuple[int, int]] = []
    for term in terms:
        start = 0
        while True:
            idx = value.find(term, start)
            if idx < 0:
                break
            spans.append((idx, idx + len(term)))
            start = idx + 1
    if not spans:
        return None
    spans.sort()
    merged: list[list[int]] = []
    for s, e in spans:
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    out, last = [], 0
    for s, e in merged:
        out.append(value[last:s])
        out.append(f"<em>{value[s:e]}</em>")
        last = e
    out.append(value[last:])
    return "".join(out)


def _query_text(body: dict) -> str:
    q = body.get("query", {})
    bool_q = q.get("bool", {})
    for clause in bool_q.get("must", []):
        if "multi_match" in clause:
            return clause["multi_match"]["query"]
    if "multi_match" in q:
        return q["multi_match"]["query"]
    return ""


class _Indices:
    def __init__(self, engine: "LocalEngine"):
        self._e = engine

    async def exists(self, index: str) -> bool:
        return index in self._e._meta["indices"]

    async def create(self, index: str, body: dict | None = None, **kwargs) -> dict:
        if index in self._e._meta["indices"]:
            raise BadRequestError(f"index {index} already exists", None, {})
        body = body or {}
        self._e._meta["indices"][index] = {
            "settings": body.get("settings", {}),
            "mappings": body.get("mappings", {}),
        }
        self._e._docs[index] = {}
        self._e._save_meta()
        self._e._save_docs(index)
        return {"acknowledged": True}

    async def delete(self, index: str) -> dict:
        self._e._meta["indices"].pop(index, None)
        self._e._meta["aliases"] = {a: p for a, p in self._e._meta["aliases"].items() if p != index}
        self._e._docs.pop(index, None)
        path = self._e._docs_path(index)
        if path.exists():
            path.unlink()
        self._e._save_meta()
        return {"acknowledged": True}

    async def put_alias(self, index: str, name: str) -> dict:
        self._e._meta["aliases"][name] = index
        self._e._save_meta()
        return {"acknowledged": True}

    async def get_alias(self, index: str | None = None, name: str | None = None) -> dict:
        result: dict = {}
        for alias_name, physical_name in self._e._meta["aliases"].items():
            if name and alias_name != name:
                continue
            if index and physical_name != index:
                continue
            result.setdefault(physical_name, {"aliases": {}})["aliases"][alias_name] = {}
        return result

    async def refresh(self, index: str | None = None) -> dict:
        return {"_shards": {"total": 1, "successful": 1, "failed": 0}}


class LocalEngine:
    def __init__(self, directory: Path):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._meta_path = self.dir / "meta.json"
        self._meta = (
            json.loads(self._meta_path.read_text(encoding="utf-8"))
            if self._meta_path.exists()
            else {"aliases": {}, "indices": {}}
        )
        self._docs: dict[str, dict[str, dict]] = {}
        self.indices = _Indices(self)

    def _docs_path(self, physical: str) -> Path:
        return self.dir / f"{physical}.json"

    def _save_meta(self) -> None:
        self._meta_path.write_text(json.dumps(self._meta, ensure_ascii=False), encoding="utf-8")

    def _save_docs(self, physical: str) -> None:
        self._docs_path(physical).write_text(
            json.dumps(self._docs.get(physical, {}), ensure_ascii=False), encoding="utf-8"
        )

    def _resolve(self, index: str) -> str:
        return self._meta["aliases"].get(index, index)

    def _load(self, physical: str) -> dict[str, dict]:
        if physical not in self._docs:
            path = self._docs_path(physical)
            self._docs[physical] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        return self._docs[physical]

    async def info(self) -> dict:
        return {"version": {"number": "8.17.0-local"}, "cluster_name": "food-passport-local"}

    async def close(self) -> None:
        return None

    async def index(self, index: str, document: dict, id: str | None = None, refresh=None, **kwargs) -> dict:
        physical = self._resolve(index)
        docs = self._load(physical)
        doc_id = id or document.get("dish_id") or document.get("cuisine_id") or document.get("tasting_id")
        if doc_id is None:
            raise BadRequestError("local engine: id required", None, {})
        docs[str(doc_id)] = document
        self._save_docs(physical)
        return {"_id": str(doc_id), "result": "created"}

    async def get(self, index: str, id: str, **kwargs) -> dict:
        docs = self._load(self._resolve(index))
        if id not in docs:
            raise NotFoundError("not_found", None, {"found": False})
        return {"_id": id, "_source": copy.deepcopy(docs[id]), "found": True}

    async def delete(self, index: str, id: str, refresh=None, **kwargs) -> dict:
        physical = self._resolve(index)
        docs = self._load(physical)
        if id not in docs:
            raise NotFoundError("not_found", None, {"found": False})
        del docs[id]
        self._save_docs(physical)
        return {"result": "deleted"}

    async def mget(self, index: str, body: dict, **kwargs) -> dict:
        docs = self._load(self._resolve(index))
        out = []
        for doc_id in body.get("ids", []):
            if doc_id in docs:
                out.append({"_id": doc_id, "_source": copy.deepcopy(docs[doc_id]), "found": True})
            else:
                out.append({"_id": doc_id, "found": False})
        return {"docs": out}

    async def count(self, index: str, body: dict | None = None, **kwargs) -> dict:
        docs = self._load(self._resolve(index))
        q = (body or {}).get("query", {"match_all": {}})
        n = sum(1 for doc_id, src in docs.items() if _score_doc(doc_id, src, q) is not None)
        return {"count": n}

    async def search(self, index: str, body: dict | None = None, **kwargs) -> dict:
        body = body or {}
        docs = self._load(self._resolve(index))
        knn = body.get("knn")
        scored: list[tuple[str, dict, float]] = []
        if knn:
            clause = knn.get("filter", {"match_all": {}})
            vector = knn["query_vector"]
            for doc_id, src in docs.items():
                if _score_doc(doc_id, src, clause) is None:
                    continue
                emb = src.get(knn.get("field", "embedding"))
                if not emb:
                    continue
                scored.append((doc_id, src, (1 + _cosine(vector, emb)) / 2))
            scored.sort(key=lambda t: -t[2])
            scored = scored[: knn.get("k", 10)]
        else:
            q = body.get("query", {"match_all": {}})
            for doc_id, src in docs.items():
                s = _score_doc(doc_id, src, q)
                if s is not None:
                    scored.append((doc_id, src, s))
            sort_spec = body.get("sort")
            if sort_spec:
                for entry in reversed(sort_spec):
                    field, spec = next(iter(entry.items()))
                    desc = (spec if isinstance(spec, str) else spec.get("order", "asc")) == "desc"
                    scored.sort(
                        key=lambda t: (
                            t[2] if field == "_score" else (t[1].get(field) is None, t[1].get(field) or "")
                        ),
                        reverse=desc,
                    )
            else:
                scored.sort(key=lambda t: (-t[2], t[0]))

        total = len(scored)
        aggregations = self._compute_aggs([s for _, s, _ in scored], body.get("aggs", {}))
        start = body.get("from", 0)
        size = body.get("size", 10)
        page = scored[start : start + size]
        q_text = _query_text(body)
        hl_fields = list(body.get("highlight", {}).get("fields", {}))
        source_spec = body.get("_source")
        hits = []
        for doc_id, src, score in page:
            out_src = copy.deepcopy(src)
            if isinstance(source_spec, dict) and "excludes" in source_spec:
                out_src = {k: v for k, v in src.items() if k not in source_spec["excludes"]}
            elif isinstance(source_spec, list):
                out_src = {k: v for k, v in src.items() if k in source_spec}
            hit: dict = {"_index": self._resolve(index), "_id": doc_id, "_score": score, "_source": out_src}
            if hl_fields and q_text:
                hl = {}
                for field in hl_fields:
                    text = _field_text(src.get(field))
                    marked = _highlight(text, q_text)
                    if marked:
                        hl[field] = [marked]
                if hl:
                    hit["highlight"] = hl
            hits.append(hit)
        return {
            "hits": {"total": {"value": total, "relation": "eq"}, "hits": hits},
            "aggregations": aggregations,
        }

    def _compute_aggs(self, sources: list[dict], aggs: dict) -> dict:
        result: dict = {}
        for name, spec in aggs.items():
            if "terms" in spec:
                t = spec["terms"]
                field, size = t["field"], t.get("size", 10)
                groups: dict[str, list[dict]] = {}
                for src in sources:
                    value = _field_value(src, field)
                    values = value if isinstance(value, list) else [value]
                    for v in values:
                        if v is None or v == "":
                            continue
                        groups.setdefault(str(v), []).append(src)
                buckets = []
                for key, group in groups.items():
                    bucket: dict = {"key": key, "doc_count": len(group)}
                    bucket.update(self._compute_aggs(group, spec.get("aggs", {})))
                    buckets.append(bucket)
                order = t.get("order", {"_count": "desc"})
                if isinstance(order, dict):
                    ok, ov = next(iter(order.items()))

                    def order_val(b: dict) -> float:
                        if ok == "_count":
                            return b["doc_count"]
                        v = b.get(ok)
                        if isinstance(v, dict):
                            v = v.get("value")
                        return v if isinstance(v, (int, float)) else 0

                    buckets.sort(key=lambda b: (order_val(b), b["key"]), reverse=ov == "desc")
                result[name] = {"buckets": buckets[:size]}
            elif "avg" in spec:
                values = [v for s in sources if isinstance(v := _field_value(s, spec["avg"]["field"]), (int, float))]
                result[name] = {"value": sum(values) / len(values) if values else None}
            elif "max" in spec:
                values = [v for s in sources if isinstance(v := _field_value(s, spec["max"]["field"]), (int, float))]
                result[name] = {"value": max(values) if values else None}
            elif "cardinality" in spec:
                values = set()
                for s in sources:
                    v = _field_value(s, spec["cardinality"]["field"])
                    if v is not None:
                        values.update(v if isinstance(v, list) else [v])
                result[name] = {"value": len(values)}
            elif "date_histogram" in spec:
                dh = spec["date_histogram"]
                field, fmt = dh["field"], dh.get("format", "yyyy-MM")
                groups: dict[str, int] = {}
                for s in sources:
                    v = _field_value(s, field)
                    if not v:
                        continue
                    month = str(v)[:7]
                    groups[month] = groups.get(month, 0) + 1
                buckets = []
                for month in sorted(groups):
                    if groups[month] < dh.get("min_doc_count", 0):
                        continue
                    dt = datetime.strptime(month, "%Y-%m").replace(tzinfo=timezone.utc)
                    buckets.append(
                        {"key_as_string": month if fmt == "yyyy-MM" else str(month), "key": int(dt.timestamp() * 1000), "doc_count": groups[month]}
                    )
                result[name] = {"buckets": buckets}
            elif "filter" in spec:
                matched = [s for s in sources if _score_doc("", s, spec["filter"]) is not None]
                result[name] = {"doc_count": len(matched), **self._compute_aggs(matched, spec.get("aggs", {}))}
        return result