<script setup lang="ts">
import { computed, ref } from 'vue'
import { fridgeCook } from '@/api/fridge'
import type { FridgeItem, FridgeResponse } from '@/types'
import IngredientTagInput from '@/components/IngredientTagInput.vue'
import DishCard from '@/components/DishCard.vue'
import StateBlock from '@/components/StateBlock.vue'

const ingredients = ref<string[]>([])
const maxMissing = ref(1)
const loading = ref(false)
const error = ref<string | null>(null)
const resp = ref<FridgeResponse | null>(null)
const searched = ref(false)

const canSubmit = computed(() => ingredients.value.length > 0)

/** 归一化对照：输入与 normalized_input 按位置配对（长度一致时） */
const normalizedPairs = computed(() => {
  if (!resp.value) return []
  const norm = resp.value.normalized_input ?? []
  return norm.map((n, i) => ({
    raw: ingredients.value[i] ?? n,
    normalized: n,
    changed: (ingredients.value[i] ?? n) !== n
  }))
})

const resultCards = computed(() =>
  (resp.value?.items ?? []).map((it: FridgeItem) => ({
    item: it,
    summary: {
      dish_id: it.dish_id,
      name_zh: it.name_zh,
      cuisine_name: it.cuisine_name,
      country: '',
      flavor_tags: [],
      difficulty: null,
      image_url: null
    }
  }))
)

async function submit() {
  if (!canSubmit.value || loading.value) return
  loading.value = true
  error.value = null
  searched.value = true
  try {
    resp.value = await fridgeCook({
      ingredients: ingredients.value,
      max_missing: maxMissing.value,
      size: 20
    })
  } catch (e) {
    error.value = (e as Error).message ?? '冰箱匹配失败'
    resp.value = null
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="page fridge-page">
    <header class="page-head rise">
      <div>
        <p class="kicker">WHAT'S IN MY FRIDGE</p>
        <h1>冰箱做菜</h1>
        <p class="sub">报上你手头的食材，按覆盖率端出能做的菜——缺得越少，排得越前。</p>
      </div>
      <span class="head-stamp stamp" aria-hidden="true">鲜</span>
    </header>

    <div class="fridge-layout">
      <!-- 控制面板 -->
      <aside class="panel paper-card rise" style="animation-delay: 0.08s">
        <h3 class="serif">我的食材</h3>
        <IngredientTagInput v-model="ingredients" />

        <div class="missing-ctl">
          <div class="missing-head">
            <span>最多允许缺少</span>
            <b>{{ maxMissing }} 样</b>
          </div>
          <el-slider v-model="maxMissing" :min="0" :max="3" :step="1" show-stops :marks="{ 0: '0', 1: '1', 2: '2', 3: '3' }" />
          <p class="missing-hint">0 = 食材必须全齐；放宽到 3 可以看到更多「差一点就能做」的菜。</p>
        </div>

        <el-tooltip content="请先添加至少一样食材" :disabled="canSubmit" placement="top">
          <span class="submit-wrap">
            <el-button
              type="primary"
              size="large"
              class="submit-btn"
              :disabled="!canSubmit"
              :loading="loading"
              @click="submit"
            >
              开火做菜
            </el-button>
          </span>
        </el-tooltip>

        <div v-if="resp && normalizedPairs.length" class="normalized">
          <p class="norm-label">归一化结果</p>
          <div class="norm-chips">
            <span v-for="(p, i) in normalizedPairs" :key="i" class="norm-chip" :class="{ changed: p.changed }">
              <template v-if="p.changed">{{ p.raw }} → <b>{{ p.normalized }}</b></template>
              <template v-else>{{ p.normalized }}</template>
            </span>
          </div>
          <p class="norm-hint">同义词已归一（西红柿→番茄），盐油等调料不计入缺失。</p>
        </div>
      </aside>

      <!-- 结果 -->
      <section class="results">
        <div v-if="searched && !loading && !error && resp" class="result-meta rise">
          <span>能做 <b>{{ resp.items.length }}</b> 道菜</span>
          <span class="meta-note">按 缺少食材 ↑ · 覆盖率 ↓ 排序</span>
        </div>

        <StateBlock
          :loading="loading"
          :error="error"
          :empty="searched && !loading && !error && (!resp || resp.items.length === 0)"
          empty-title="这些食材还做不出库里的菜"
          empty-hint="试着放宽「最多允许缺少」，或者再加几样常见食材。"
          seal-char="锅"
          :skeleton-rows="8"
          @retry="submit"
        >
          <template v-if="!searched">
            <div class="state-block paper-card">
              <div class="stamp state-seal">锅</div>
              <h3>冰箱里有什么？</h3>
              <p>在左侧输入食材（回车添加），比如「西红柿、鸡蛋、葱」，然后点「开火做菜」。番茄炒蛋正在等你。</p>
            </div>
          </template>
          <template v-else>
            <div class="grid stagger">
              <DishCard
                v-for="r in resultCards"
                :key="r.item.dish_id"
                :dish="r.summary"
                :matched="r.item.matched"
                :missing="r.item.missing"
                :coverage="r.item.coverage"
              />
            </div>
          </template>
        </StateBlock>
      </section>
    </div>
  </div>
</template>

<style scoped>
.page-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
}
.kicker {
  margin: 0 0 8px;
  font-size: 11px;
  letter-spacing: 0.36em;
  color: var(--jade);
  font-weight: 700;
}
.page-head h1 {
  margin: 0;
  font-size: 36px;
  font-weight: 900;
}
.sub {
  margin: 10px 0 0;
  font-size: 13.5px;
  color: var(--ink-soft);
  line-height: 1.8;
}
.head-stamp {
  width: 84px;
  height: 84px;
  font-size: 36px;
  color: var(--jade);
  transform: rotate(8deg);
  opacity: 0.8;
  flex: none;
  margin-top: 8px;
}
.fridge-layout {
  display: grid;
  grid-template-columns: 380px minmax(0, 1fr);
  gap: 22px;
  margin-top: 24px;
  align-items: start;
}
.panel {
  position: sticky;
  top: calc(var(--nav-h) + 18px);
  padding: 22px 22px 24px;
}
.panel h3 {
  margin: 0 0 14px;
  font-size: 18px;
}
.missing-ctl {
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px dashed var(--line-strong);
}
.missing-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: 13px;
  color: var(--ink-soft);
  margin-bottom: 4px;
}
.missing-head b {
  color: var(--chili);
  font-size: 15px;
  font-family: var(--font-serif);
}
.missing-hint {
  margin: 14px 0 0;
  font-size: 11.5px;
  line-height: 1.7;
  color: var(--ink-faint);
}
.submit-wrap {
  display: block;
  margin-top: 20px;
}
.submit-btn {
  width: 100%;
  font-size: 15px;
  letter-spacing: 0.24em;
  height: auto;
  padding: 13px 0;
}
.normalized {
  margin-top: 20px;
  padding: 12px 14px;
  border: 1px dashed rgba(46, 125, 91, 0.45);
  border-radius: 9px;
  background: var(--jade-soft);
}
.norm-label {
  margin: 0 0 8px;
  font-size: 11px;
  letter-spacing: 0.2em;
  color: var(--jade);
  font-weight: 700;
}
.norm-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.norm-chip {
  font-size: 12px;
  padding: 2px 10px;
  border-radius: 999px;
  background: var(--paper-card);
  border: 1px solid rgba(46, 125, 91, 0.35);
  color: var(--ink-soft);
}
.norm-chip.changed b {
  color: var(--jade);
}
.norm-hint {
  margin: 8px 0 0;
  font-size: 11px;
  color: var(--ink-faint);
  line-height: 1.6;
}
.result-meta {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 14px;
  font-size: 13.5px;
  color: var(--ink-soft);
}
.result-meta b {
  color: var(--jade);
  font-size: 17px;
  font-family: var(--font-serif);
}
.meta-note {
  font-size: 11px;
  color: var(--ink-faint);
}
.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
</style>