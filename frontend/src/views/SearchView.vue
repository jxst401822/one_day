<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { searchDishes } from '@/api/search'
import { useCuisinesStore } from '@/stores/cuisines'
import { emptyFilters, type SearchMode, type SearchResponse } from '@/types'
import DishCard from '@/components/DishCard.vue'
import StateBlock from '@/components/StateBlock.vue'

const route = useRoute()
const router = useRouter()
const cuisines = useCuisinesStore()

const q = ref('')
const mode = ref<SearchMode>('hybrid')
const explain = ref(false)
const filters = reactive(emptyFilters())
const page = ref(1)
const size = 12

const loading = ref(false)
const error = ref<string | null>(null)
const resp = ref<SearchResponse | null>(null)
const searched = ref(false)
let lastUrlQ: string | null = null

const modes: { value: SearchMode; label: string; hint: string }[] = [
  { value: 'hybrid', label: '混合', hint: 'BM25 + 向量，RRF 融合' },
  { value: 'keyword', label: '关键词', hint: 'BM25 全文检索' },
  { value: 'semantic', label: '语义', hint: '向量相似度检索' }
]

const activeFilterCount = computed(
  () =>
    filters.country.length +
    filters.cuisine_id.length +
    filters.flavor_tags.length +
    filters.exclude_flavor_tags.length +
    (filters.max_difficulty != null ? 1 : 0) +
    (filters.only_untasted ? 1 : 0)
)

async function doSearch(resetPage = true) {
  const query = q.value.trim()
  if (!query) {
    resp.value = null
    searched.value = false
    return
  }
  if (resetPage) page.value = 1
  loading.value = true
  error.value = null
  searched.value = true
  try {
    resp.value = await searchDishes({
      q: query,
      mode: mode.value,
      filters: { ...filters },
      page: page.value,
      size,
      explain: explain.value
    })
  } catch (e) {
    error.value = (e as Error).message ?? '搜索失败'
    resp.value = null
  } finally {
    loading.value = false
  }
}

function submit() {
  const query = q.value.trim()
  lastUrlQ = query
  router.replace({ path: '/search', query: query ? { q: query } : {} })
  doSearch()
}

function toggle(arr: string[], key: string) {
  const i = arr.indexOf(key)
  if (i >= 0) arr.splice(i, 1)
  else arr.push(key)
  doSearch()
}

function toggleCuisineFacet(name: string) {
  const id = cuisines.idByName.get(name)
  if (!id) return
  toggle(filters.cuisine_id, id)
}

function isCuisineActive(name: string): boolean {
  const id = cuisines.idByName.get(name)
  return !!id && filters.cuisine_id.includes(id)
}

function clearFilters() {
  Object.assign(filters, emptyFilters())
  doSearch()
}

function setMode(m: SearchMode) {
  mode.value = m
  doSearch()
}

function onExplainChange(v: boolean) {
  explain.value = v
  if (searched.value) doSearch(false)
}

function onPage(p: number) {
  page.value = p
  doSearch(false)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

/* ---- parsed_query 可删除标签 ---- */
interface ParsedTag {
  key: string
  label: string
  kind: 'country' | 'flavor_tags' | 'exclude_flavor_tags' | 'max_difficulty'
  value: string | number
}
const suppressedParsed = ref<Set<string>>(new Set())

const parsedTags = computed<ParsedTag[]>(() => {
  const pq = resp.value?.parsed_query
  if (!pq) return []
  const tags: ParsedTag[] = []
  for (const c of pq.country ?? []) tags.push({ key: `country:${c}`, label: `国家 · ${c}`, kind: 'country', value: c })
  for (const f of pq.flavor_tags ?? []) tags.push({ key: `flavor:${f}`, label: `口味 · ${f}`, kind: 'flavor_tags', value: f })
  for (const f of pq.exclude_flavor_tags ?? [])
    tags.push({ key: `exclude:${f}`, label: `不要 · ${f}`, kind: 'exclude_flavor_tags', value: f })
  if (pq.max_difficulty != null)
    tags.push({ key: 'difficulty', label: `难度 ≤ ${pq.max_difficulty}`, kind: 'max_difficulty', value: pq.max_difficulty })
  return tags.filter((t) => !suppressedParsed.value.has(t.key))
})

function removeParsedTag(tag: ParsedTag) {
  suppressedParsed.value.add(tag.key)
  if (tag.kind === 'max_difficulty') {
    filters.max_difficulty = null
  } else {
    const arr = filters[tag.kind]
    const i = arr.indexOf(String(tag.value))
    if (i >= 0) arr.splice(i, 1)
  }
  doSearch()
}

/* ---- URL 同步：从首页示例标签跳转 ---- */
watch(
  () => route.query.q,
  (urlQ) => {
    const v = typeof urlQ === 'string' ? urlQ : ''
    if (v === lastUrlQ && searched.value) return
    lastUrlQ = v
    q.value = v
    suppressedParsed.value = new Set()
    doSearch()
  },
  { immediate: true }
)

cuisines.ensureLoaded()
</script>

<template>
  <div class="page search-page">
    <!-- 顶部搜索条 -->
    <div class="search-bar paper-card rise">
      <div class="bar-input">
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
          <circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.2" />
          <path d="M15.5 15.5 L21 21" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" />
        </svg>
        <input v-model="q" placeholder="自然语言找菜：「冬天暖胃不太辣的汤」…" @keyup.enter="submit" />
        <el-button type="primary" @click="submit">搜索</el-button>
      </div>
      <div class="bar-controls">
        <div class="mode-switch" role="tablist">
          <el-tooltip v-for="m in modes" :key="m.value" :content="m.hint" placement="bottom">
            <button
              class="mode-btn"
              :class="{ on: mode === m.value }"
              role="tab"
              :aria-selected="mode === m.value"
              @click="setMode(m.value)"
            >
              {{ m.label }}
            </button>
          </el-tooltip>
        </div>
        <label class="explain-ctl">
          <el-switch :model-value="explain" size="small" @change="onExplainChange(Boolean($event))" />
          解释
          <span class="explain-hint">BM25 / KNN / RRF</span>
        </label>
      </div>
    </div>

    <!-- 查询理解标签 -->
    <div v-if="parsedTags.length || resp?.parsed_query?.semantic_query" class="parsed-row rise">
      <span class="parsed-label">查询理解：</span>
      <span v-if="resp?.parsed_query?.semantic_query" class="semantic-chip">
        语义检索「{{ resp.parsed_query.semantic_query }}」
      </span>
      <transition-group name="tag-pop">
        <span v-for="tag in parsedTags" :key="tag.key" class="parsed-tag">
          {{ tag.label }}
          <button class="x" aria-label="移除该过滤条件" @click="removeParsedTag(tag)">×</button>
        </span>
      </transition-group>
    </div>

    <div class="search-layout">
      <!-- ============ 左侧分面 ============ -->
      <aside class="facets paper-card rise" style="animation-delay: 0.08s">
        <div class="facet-head">
          <b class="serif">过滤</b>
          <span v-if="activeFilterCount" class="count-badge">{{ activeFilterCount }}</span>
          <button v-if="activeFilterCount" class="clear" @click="clearFilters">清空</button>
        </div>

        <div class="facet-group">
          <h4>国家 / 地区</h4>
          <div v-if="!resp?.facets?.country?.length" class="facet-empty">搜索后显示</div>
          <button
            v-for="b in resp?.facets?.country ?? []"
            :key="b.key"
            class="facet-item"
            :class="{ on: filters.country.includes(b.key) }"
            @click="toggle(filters.country, b.key)"
          >
            <span class="fi-key">{{ b.key }}</span>
            <span class="fi-count">{{ b.count }}</span>
          </button>
        </div>

        <div class="facet-group">
          <h4>菜系</h4>
          <div v-if="!resp?.facets?.cuisine_name?.length" class="facet-empty">搜索后显示</div>
          <button
            v-for="b in resp?.facets?.cuisine_name ?? []"
            :key="b.key"
            class="facet-item"
            :class="{ on: isCuisineActive(b.key) }"
            @click="toggleCuisineFacet(b.key)"
          >
            <span class="fi-key">{{ b.key }}</span>
            <span class="fi-count">{{ b.count }}</span>
          </button>
        </div>

        <div class="facet-group">
          <h4>口味</h4>
          <div v-if="!resp?.facets?.flavor_tags?.length" class="facet-empty">搜索后显示</div>
          <div class="flavor-chips">
            <button
              v-for="b in resp?.facets?.flavor_tags ?? []"
              :key="b.key"
              class="flavor-chip"
              :class="{ on: filters.flavor_tags.includes(b.key) }"
              @click="toggle(filters.flavor_tags, b.key)"
            >
              {{ b.key }} <i>{{ b.count }}</i>
            </button>
          </div>
        </div>

        <div class="facet-group">
          <h4>排除口味</h4>
          <div class="flavor-chips">
            <button
              v-for="b in resp?.facets?.flavor_tags ?? []"
              :key="`ex-${b.key}`"
              class="flavor-chip exclude"
              :class="{ on: filters.exclude_flavor_tags.includes(b.key) }"
              @click="toggle(filters.exclude_flavor_tags, b.key)"
            >
              ✕ {{ b.key }}
            </button>
          </div>
          <div v-if="!resp?.facets?.flavor_tags?.length" class="facet-empty">搜索后显示</div>
        </div>

        <div class="facet-group">
          <h4>最高难度</h4>
          <el-select
            :model-value="filters.max_difficulty"
            placeholder="不限"
            clearable
            size="small"
            style="width: 100%"
            @update:model-value="filters.max_difficulty = typeof $event === 'number' ? $event : null; doSearch()"
          >
            <el-option v-for="d in 5" :key="d" :label="'★'.repeat(d) + ' 以内'" :value="d" />
          </el-select>
        </div>

        <div class="facet-group switch-row">
          <span>只看没吃过的</span>
          <el-switch
            :model-value="filters.only_untasted"
            size="small"
            @change="filters.only_untasted = Boolean($event); doSearch()"
          />
        </div>
      </aside>

      <!-- ============ 右侧结果 ============ -->
      <section class="results">
        <div v-if="searched && !loading && !error && resp" class="result-meta rise">
          <span>
            找到 <b>{{ resp.total }}</b> 道菜
            <template v-if="q.trim()"> · 「{{ q.trim() }}」</template>
          </span>
          <span class="mode-note">
            {{ modes.find((m) => m.value === mode)?.hint }}
          </span>
        </div>

        <StateBlock
          :loading="loading"
          :error="error"
          :empty="searched && !loading && !error && (!resp || resp.items.length === 0)"
          empty-title="没有找到相关菜"
          empty-hint="换个说法试试，或切换「语义」模式让向量帮你找；也可以放宽左侧过滤条件。"
          seal-char="寻"
          :skeleton-rows="8"
          @retry="doSearch(false)"
        >
          <template v-if="!searched && !loading">
            <div class="state-block paper-card">
              <div class="stamp state-seal">寻</div>
              <h3>想去哪里吃？</h3>
              <p>输入一句自然语言，比如「冬天暖胃不太辣的汤」「不辣的川菜」，混合检索会同时用关键词与语义帮你找菜。</p>
            </div>
          </template>
          <template v-else>
            <div class="grid stagger">
              <DishCard
                v-for="item in resp?.items ?? []"
                :key="item.dish_id"
                :dish="item"
                :highlight="item.highlight"
                :explain="explain ? item.explain ?? null : null"
              />
            </div>
            <div v-if="(resp?.total ?? 0) > size" class="pager">
              <el-pagination
                background
                layout="prev, pager, next, total"
                :total="resp?.total ?? 0"
                :page-size="size"
                :current-page="page"
                @current-change="onPage"
              />
            </div>
          </template>
        </StateBlock>
      </section>
    </div>
  </div>
</template>

<style scoped>
.search-page {
  padding-top: calc(var(--nav-h) + 26px);
}

/* ---- 搜索条 ---- */
.search-bar {
  padding: 14px 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.bar-input {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--chili);
}
.bar-input input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: 16px;
  color: var(--ink);
  padding: 8px 4px;
  border-bottom: 2px solid var(--line);
  transition: border-color 0.2s;
  font-family: var(--font-body);
}
.bar-input input:focus {
  border-color: var(--chili);
}
.bar-controls {
  display: flex;
  align-items: center;
  gap: 22px;
}
.mode-switch {
  display: inline-flex;
  border: 1.5px solid var(--line-strong);
  border-radius: 9px;
  overflow: hidden;
  background: var(--paper-overlay);
}
.mode-btn {
  border: none;
  background: transparent;
  padding: 6px 20px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-soft);
  cursor: pointer;
  transition: all 0.18s;
  font-family: var(--font-body);
}
.mode-btn + .mode-btn {
  border-left: 1.5px solid var(--line-strong);
}
.mode-btn.on {
  background: var(--chili);
  color: #fdf3e3;
}
.explain-ctl {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-soft);
  cursor: pointer;
}
.explain-hint {
  font-size: 10.5px;
  color: var(--ink-faint);
  letter-spacing: 0.06em;
}

/* ---- parsed_query ---- */
.parsed-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
  padding: 10px 14px;
  border: 1px dashed rgba(124, 77, 188, 0.45);
  border-radius: 9px;
  background: var(--ai-soft);
}
.parsed-label {
  font-size: 12px;
  font-weight: 700;
  color: var(--purple);
}
.semantic-chip {
  font-size: 12px;
  color: var(--ink-soft);
}
.parsed-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--purple);
  background: var(--paper-card);
  border: 1px solid rgba(124, 77, 188, 0.4);
  padding: 3px 6px 3px 11px;
  border-radius: 999px;
}
.parsed-tag .x {
  border: none;
  background: rgba(124, 77, 188, 0.14);
  color: var(--purple);
  width: 16px;
  height: 16px;
  border-radius: 50%;
  cursor: pointer;
  font-size: 11px;
  line-height: 1;
}
.parsed-tag .x:hover {
  background: var(--danger);
  color: #fff;
}
.tag-pop-enter-active,
.tag-pop-leave-active {
  transition: all 0.2s ease;
}
.tag-pop-enter-from,
.tag-pop-leave-to {
  opacity: 0;
  transform: scale(0.7);
}

/* ---- 布局 ---- */
.search-layout {
  display: grid;
  grid-template-columns: 262px minmax(0, 1fr);
  gap: 22px;
  margin-top: 20px;
  align-items: start;
}
.facets {
  position: sticky;
  top: calc(var(--nav-h) + 18px);
  max-height: calc(100vh - var(--nav-h) - 40px);
  overflow-y: auto;
  padding: 16px 16px 20px;
}
.facet-head {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 10px;
  border-bottom: 2px dashed var(--line-strong);
}
.facet-head b {
  font-size: 16px;
}
.count-badge {
  background: var(--chili);
  color: #fdf3e3;
  font-size: 11px;
  font-weight: 700;
  border-radius: 999px;
  padding: 1px 8px;
}
.clear {
  margin-left: auto;
  border: none;
  background: none;
  color: var(--ink-faint);
  font-size: 12px;
  cursor: pointer;
}
.clear:hover {
  color: var(--danger);
}
.facet-group {
  margin-top: 16px;
}
.facet-group h4 {
  margin: 0 0 8px;
  font-size: 12px;
  letter-spacing: 0.18em;
  color: var(--ink-faint);
  font-family: var(--font-body);
  font-weight: 700;
}
.facet-empty {
  font-size: 12px;
  color: var(--ink-faint);
  padding: 2px 0;
}
.facet-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  border: 1px solid transparent;
  background: transparent;
  padding: 5px 9px;
  border-radius: 7px;
  cursor: pointer;
  font-size: 13px;
  color: var(--ink-soft);
  transition: all 0.15s;
  text-align: left;
  font-family: var(--font-body);
}
.facet-item:hover {
  background: var(--paper-deep);
  color: var(--ink);
}
.facet-item.on {
  background: var(--chili-soft);
  border-color: rgba(199, 62, 29, 0.4);
  color: var(--chili);
  font-weight: 700;
}
.fi-count {
  font-size: 11px;
  color: var(--ink-faint);
  font-variant-numeric: tabular-nums;
}
.facet-item.on .fi-count {
  color: var(--chili);
}
.flavor-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.flavor-chip {
  border: 1px solid var(--line-strong);
  background: var(--paper-overlay);
  color: var(--ink-soft);
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.15s;
  font-family: var(--font-body);
}
.flavor-chip i {
  font-style: normal;
  font-size: 10px;
  opacity: 0.7;
}
.flavor-chip:hover {
  border-color: var(--jade);
  color: var(--jade);
}
.flavor-chip.on {
  background: var(--jade);
  border-color: var(--jade);
  color: #f2f8f4;
  font-weight: 700;
}
.flavor-chip.exclude:hover {
  border-color: var(--saffron-deep);
  color: var(--saffron-deep);
}
.flavor-chip.exclude.on {
  background: var(--saffron-deep);
  border-color: var(--saffron-deep);
  color: #fdf6e8;
}
.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  color: var(--ink-soft);
  padding-top: 14px;
  border-top: 1px dashed var(--line);
}

/* ---- 结果 ---- */
.result-meta {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 14px;
  font-size: 13.5px;
  color: var(--ink-soft);
}
.result-meta b {
  color: var(--chili);
  font-size: 17px;
  font-family: var(--font-serif);
}
.mode-note {
  font-size: 11px;
  color: var(--ink-faint);
  letter-spacing: 0.05em;
}
.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.pager {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}
</style>