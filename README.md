# One day 日食记 · 美食护照

告诉我你吃过什么，我告诉你世界上还有哪些菜在等你。

技术栈：Vue 3 + TypeScript + Element Plus + ECharts / FastAPI + Pydantic v2 / Elasticsearch 8.x / 阿里云百炼（Embedding + LLM）。完整规格见 [spec.txt](spec.txt)。

## 快速开始（离线演示模式，无需任何云凭证）

未配置 `ES_URL` 时后端自动使用内置本地引擎（`app/es/local_engine.py`，数据存于 `backend/data/local_es/`），
未配置 `DASHSCOPE_API_KEY` 时向量使用确定性哈希词袋兜底。全部功能（搜索/冰箱/打卡/护照/推荐）可端到端运行；
RAG 问答与查询理解需要百炼 Key。

```bash
# 后端（Python 3.11+）
cd backend
python -m venv .venv && .venv\Scripts\activate   # Windows；Linux/macOS 用 source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                            # 离线模式可保持默认（ES_URL 留空即可）

python scripts/create_indices.py --recreate
python scripts/fetch_themealdb.py                 # 已含 data/raw/themealdb.json 时可跳过
python scripts/parse_howtocook.py                 # 需要 data/raw/HowToCook（git clone --depth 1 https://github.com/Anduin2017/HowToCook）
python scripts/build_dishes.py
python scripts/embed_and_load.py
python scripts/seed_tastings.py

uvicorn app.main:app --port 8000
pytest                                            # 单元/自检

# 前端（Node 18+）
cd frontend
npm install
npm run dev                                       # http://localhost:5173，/api 代理到 8000
```

## 接入真实阿里云 ES + 百炼

编辑 `backend/.env`：

```
ES_URL=https://es-cn-xxxx.public.elasticsearch.aliyuncs.com:9200
ES_USERNAME=elastic
ES_PASSWORD=...
DASHSCOPE_API_KEY=sk-...
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-plus            # 百炼控制台可用的通义千问模型
ENABLE_QUERY_PARSER=true       # 可选：F9 查询理解
```

然后重跑 `create_indices.py --recreate` → `embed_and_load.py` → `seed_tastings.py`。
注意：ES 需 8.x + analysis-ik 插件；公网白名单加入本机出口 IP；向量固定 1024 维。

### 阿里云 ES Agent 引擎版（Serverless）

实例地址为 `*.agentic.elasticsearch.aliyuncs.com` 时，额外设置 `ES_SLICE=main`（业务 Slice 名）。
该形态以 Collection/Slice 管理数据：脚本会自动改走 `PUT /_slice_collection/{name}` 建 Collection、
注册 Slice 并创建别名；读写请求自动携带 `_slice`。差异点：

- 不支持内联 synonyms 过滤器（同义词扩展改为查询时完成，效果等价）；
- `number_of_shards`/`number_of_replicas` 由平台托管，设置会被忽略；
- IK 分词器内置可用；向量检索（kNN）、聚合、别名均支持。

现场网络兜底：仓库根 `docker-compose.yml` 可本地启动 ES 8.17 + IK（见 spec §10）。

## 功能

- F1/F2 菜系浏览与菜品详情（八大菜系 + 34 个国家/地区菜系，约 800 道菜）
- F3 混合搜索：BM25 + kNN + 后端 RRF 融合，解释面板展示两路排名
- F4 冰箱做菜：食材同义词归一化 + 覆盖率排序，调料不计缺失
- F5 品尝打卡：反范式写入，立即可见
- F6 美食护照：世界地图、八大菜系徽章、口味雷达、月度统计（一次聚合完成）
- F7 下一道吃什么：评分加权口味画像 + kNN + 多样性 + 确定性推荐理由
- F8/F9（P1）RAG 问答与查询理解（需百炼 Key）

AI 生成内容均带 `source` / `verified` 字段，前端对 `verified=false` 显示「AI 生成，待核对」角标。
过滤、RRF、食材匹配、统计、推荐排除与理由计算全部为确定性代码。