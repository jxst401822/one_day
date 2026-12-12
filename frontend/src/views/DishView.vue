<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchDish, fetchSimilarDishes } from '@/api/dishes'
import { useTastingsStore } from '@/stores/tastings'
import type { DishDetail, DishSummary, Tasting } from '@/types'
import { formatDateZh } from '@/utils/format'
import DishImage from '@/components/DishImage.vue'
import DishCard from '@/components/DishCard.vue'
import AiDraftBadge from '@/components/AiDraftBadge.vue'
import TastingForm from '@/components/TastingForm.vue'
import StateBlock from '@/components/StateBlock.vue'

const route = useRoute()
const tastings = useTastingsStore()

const dish = ref<DishDetail | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)

const similar = ref<DishSummary[]>([])
const similarLoading = ref(false)

const formVisible = ref(false)
const editing = ref<Tasting | null>(null)

async function load() {
  const id = String(route.params.id ?? '')
  if (!id) return
  loading.value = true
  error.value = null
  dish.value = null
  similar.value = []
  try {
    dish.value = await fetchDish(id)
    loadSimilar(id)
  } catch (e) {
    error.value = (e as Error).message ?? '菜品加载失败'
  } finally {
    loading.value = false
  }
}

async function loadSimilar(id: string) {
  similarLoading.value = true
  try {
    similar.value = await fetchSimilarDishes(id, 6)
  } catch {
    similar.value = []
  } finally {
    similarLoading.value = false
  }
}

function openCreate() {
  editing.value = null
  formVisible.value = true
}

function openEdit(t: Tasting) {
  editing.value = t
  formVisible.value = true
}

async function onSaved() {
  await load()
}

async function removeTasting(t: Tasting) {
  try {
    await ElMessageBox.confirm(
      `删除「${t.dish_name}」在 ${formatDateZh(t.eaten_at)} 的打卡记录？护照统计会随之更新。`,
      '删除打卡',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  try {
    await tastings.remove(t.tasting_id)
    ElMessage.success('打卡记录已删除')
    await load()
  } catch {
    /* 拦截器已提示 */
  }
}

watch(() => route.params.id, load, { immediate: true })
</script>

<template>
  <div class="page dish-page">
    <StateBlock
      :loading="loading"
      :error="error"
      :empty="!loading && !error && !dish"
      empty-title="没有找到这道菜"
      seal-char="菜"
      :skeleton-rows="9"
      @retry="load"
    >
      <template v-if="dish">
        <!-- ============ 头部 ============ -->
        <header class="hero rise">
          <div class="hero-img paper-card">
            <DishImage :src="dish.image_url" :name="dish.name_zh" :seed="dish.cuisine_name" rounded="9px" />
            <span v-if="dish.tasted" class="stamp hero-stamp stamp-slam">已尝</span>
          </div>
          <div class="hero-info">
            <p class="crumb">
              <router-link to="/cuisines">菜系版图</router-link>
              <span> / </span>
              <router-link :to="`/cuisines/${dish.cuisine_id}`">{{ dish.cuisine_name }}</router-link>
              <span> / {{ dish.country }}</span>
            </p>
            <h1 class="serif">{{ dish.name_zh }}</h1>
            <p v-if="dish.name_en" class="en-name">{{ dish.name_en }}</p>

            <div class="chips">
              <span v-if="dish.category" class="chip cat">{{ dish.category }}</span>
              <span v-for="f in dish.flavor_tags" :key="f" class="chip flavor">{{ f }}</span>
              <span v-if="dish.difficulty != null" class="chip difficulty">
                难度
                <i class="stars">{{ '★'.repeat(dish.difficulty) }}<em>{{ '☆'.repeat(5 - dish.difficulty) }}</em></i>
              </span>
            </div>

            <div class="desc-block">
              <p class="desc">{{ dish.description_zh || '这道菜还没有简介。' }}</p>
              <AiDraftBadge v-if="!dish.verified" />
            </div>

            <div class="actions">
              <el-button type="primary" size="large" class="tasted-btn" @click="openCreate">
                {{ dish.tasted ? '再吃一次 · 打卡' : '我吃过 · 盖章打卡' }}
              </el-button>
              <span v-if="dish.tasted" class="tasted-note">
                已打卡 {{ dish.my_tastings.length }} 次
              </span>
              <a
                v-if="dish.source_url"
                class="src-link"
                :href="dish.source_url"
                target="_blank"
                rel="noopener"
              >
                原始菜谱 ↗
              </a>
            </div>
          </div>
        </header>

        <!-- ============ 食材 & 步骤 ============ -->
        <div class="cook-grid">
          <section class="ingredients paper-card rise" style="animation-delay: 0.08s">
            <div class="section-head inline">
              <span class="seal-square">料</span>
              <h2>食材清单</h2>
            </div>
            <div v-if="dish.ingredients_main?.length" class="main-tags">
              <span v-for="i in dish.ingredients_main" :key="i" class="main-tag">{{ i }}</span>
            </div>
            <p class="raw-label">原文</p>
            <ul class="raw-list">
              <li v-for="(raw, i) in dish.ingredients_raw" :key="i">{{ raw }}</li>
            </ul>
            <p v-if="!dish.ingredients_raw?.length" class="none">暂无食材信息</p>
          </section>

          <section class="steps paper-card rise" style="animation-delay: 0.14s">
            <div class="section-head inline">
              <span class="seal-square">法</span>
              <h2>做法步骤</h2>
              <span class="en">{{ dish.steps?.length ?? 0 }} STEPS</span>
            </div>
            <ol class="step-list">
              <li v-for="(s, i) in dish.steps" :key="i">
                <span class="step-no serif">{{ i + 1 }}</span>
                <p>{{ s }}</p>
              </li>
            </ol>
            <p v-if="!dish.steps?.length" class="none">暂无步骤信息</p>
          </section>
        </div>

        <!-- ============ 我的打卡 ============ -->
        <section v-if="dish.my_tastings?.length" class="my-tastings">
          <div class="section-head">
            <span class="seal-square">迹</span>
            <h2>我的打卡记录</h2>
            <span class="en">MY TASTINGS</span>
          </div>
          <div class="tasting-list stagger">
            <article v-for="t in dish.my_tastings" :key="t.tasting_id" class="tasting paper-card lift">
              <div class="t-date">
                <b class="serif">{{ formatDateZh(t.eaten_at) }}</b>
                <i>{{ t.city || '未知城市' }}<template v-if="t.place"> · {{ t.place }}</template></i>
              </div>
              <div class="t-rating">
                <el-rate :model-value="t.rating" disabled size="small" />
              </div>
              <p v-if="t.note" class="t-note">{{ t.note }}</p>
              <div class="t-ops">
                <el-button size="small" text type="primary" @click="openEdit(t)">编辑</el-button>
                <el-button size="small" text type="danger" @click="removeTasting(t)">删除</el-button>
              </div>
            </article>
          </div>
        </section>

        <!-- ============ 相似菜 ============ -->
        <section class="similar">
          <div class="section-head">
            <span class="seal-square">似</span>
            <h2>相似菜</h2>
            <span class="en">SIMILAR DISHES · 向量推荐</span>
          </div>
          <StateBlock
            :loading="similarLoading"
            :empty="!similarLoading && similar.length === 0"
            empty-title="暂时没有相似菜"
            empty-hint="向量索引建好后，这里会端上和它气味相投的菜。"
            seal-char="似"
            :skeleton-rows="3"
          >
            <div class="similar-grid stagger">
              <DishCard v-for="d in similar" :key="d.dish_id" :dish="d" />
            </div>
          </StateBlock>
        </section>

        <!-- 打卡表单 -->
        <TastingForm
          v-model="formVisible"
          :dish="{ dish_id: dish.dish_id, name_zh: dish.name_zh, cuisine_name: dish.cuisine_name }"
          :tasting="editing"
          @saved="onSaved"
        />
      </template>
    </StateBlock>
  </div>
</template>

<style scoped>
.hero {
  display: grid;
  grid-template-columns: 430px minmax(0, 1fr);
  gap: 32px;
  align-items: stretch;
}
.hero-img {
  position: relative;
  height: 320px;
  overflow: hidden;
  padding: 0;
}
.hero-stamp {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 66px;
  height: 66px;
  font-size: 20px;
  color: #fdf3e3;
  background: rgba(199, 62, 29, 0.9);
  border-color: rgba(253, 243, 227, 0.9);
  box-shadow: inset 0 0 0 2px rgba(199, 62, 29, 0.9), inset 0 0 0 3px rgba(253, 243, 227, 0.85);
  letter-spacing: 0.1em;
}
.hero-stamp::after {
  border-color: rgba(253, 243, 227, 0.75);
}
.crumb {
  margin: 4px 0 10px;
  font-size: 12.5px;
  color: var(--ink-faint);
}
.hero-info h1 {
  margin: 0;
  font-size: 38px;
  font-weight: 900;
  line-height: 1.2;
}
.en-name {
  margin: 6px 0 0;
  font-size: 13px;
  letter-spacing: 0.1em;
  color: var(--ink-faint);
  text-transform: uppercase;
}
.chips {
  margin-top: 14px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.chip {
  font-size: 12px;
  padding: 3px 12px;
  border-radius: 999px;
  border: 1px solid;
}
.chip.cat {
  color: var(--indigo);
  background: var(--indigo-soft);
  border-color: rgba(58, 91, 160, 0.35);
}
.chip.flavor {
  color: var(--chili);
  background: var(--chili-soft);
  border-color: rgba(199, 62, 29, 0.3);
}
.chip.difficulty {
  color: var(--saffron-deep);
  background: var(--saffron-soft);
  border-color: rgba(192, 127, 29, 0.4);
}
.stars {
  font-style: normal;
  letter-spacing: 1px;
  margin-left: 4px;
}
.stars em {
  font-style: normal;
  opacity: 0.45;
}
.desc-block {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}
.desc {
  margin: 0;
  font-size: 14px;
  line-height: 1.95;
  color: var(--ink-soft);
  max-width: 640px;
}
.actions {
  margin-top: 22px;
  display: flex;
  align-items: center;
  gap: 16px;
}
.tasted-btn {
  font-size: 15px;
  letter-spacing: 0.06em;
  padding: 14px 28px;
  height: auto;
}
.tasted-note {
  font-size: 12.5px;
  color: var(--jade);
  font-weight: 700;
}
.src-link {
  font-size: 12.5px;
  color: var(--ink-faint);
}
.src-link:hover {
  color: var(--chili);
}

/* ---- 食材 & 步骤 ---- */
.cook-grid {
  display: grid;
  grid-template-columns: 380px minmax(0, 1fr);
  gap: 20px;
  margin-top: 26px;
  align-items: start;
}
.ingredients,
.steps {
  padding: 22px 26px;
}
.section-head.inline {
  margin: 0 0 14px;
}
.main-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-bottom: 14px;
}
.main-tag {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--jade);
  background: var(--jade-soft);
  border: 1px solid rgba(46, 125, 91, 0.35);
  padding: 3px 12px;
  border-radius: 999px;
}
.raw-label {
  margin: 0 0 6px;
  font-size: 11px;
  letter-spacing: 0.2em;
  color: var(--ink-faint);
}
.raw-list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.raw-list li {
  position: relative;
  padding: 6px 0 6px 18px;
  font-size: 13px;
  color: var(--ink-soft);
  border-bottom: 1px dashed var(--line);
  line-height: 1.6;
}
.raw-list li::before {
  content: '';
  position: absolute;
  left: 2px;
  top: 13px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--saffron);
}
.raw-list li:last-child {
  border-bottom: none;
}
.step-list {
  margin: 0;
  padding: 0;
  list-style: none;
  counter-reset: step;
}
.step-list li {
  display: flex;
  gap: 14px;
  padding: 11px 0;
  border-bottom: 1px dashed var(--line);
}
.step-list li:last-child {
  border-bottom: none;
}
.step-no {
  flex: none;
  width: 30px;
  height: 30px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1.5px solid var(--chili);
  color: var(--chili);
  border-radius: 50%;
  font-size: 14px;
  font-weight: 700;
  transform: rotate(-4deg);
  background: rgba(255, 251, 242, 0.7);
}
.step-list p {
  margin: 3px 0 0;
  font-size: 13.5px;
  line-height: 1.85;
  color: var(--ink);
}
.none {
  font-size: 13px;
  color: var(--ink-faint);
}

/* ---- 我的打卡 ---- */
.tasting-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}
.tasting {
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.t-date b {
  display: block;
  font-size: 15px;
  color: var(--ink);
}
.t-date i {
  font-style: normal;
  font-size: 12px;
  color: var(--ink-soft);
}
.t-note {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--ink-soft);
  background: var(--paper-overlay);
  border-left: 3px solid var(--saffron);
  padding: 6px 10px;
  border-radius: 0 6px 6px 0;
}
.t-ops {
  margin-top: auto;
  display: flex;
  gap: 4px;
  justify-content: flex-end;
}

/* ---- 相似菜 ---- */
.similar-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
</style>