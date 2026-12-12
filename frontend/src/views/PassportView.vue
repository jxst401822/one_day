<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { usePassportStore } from '@/stores/passport'
import { useTastingsStore } from '@/stores/tastings'
import type { Tasting } from '@/types'
import { formatDateZh, THEME_CHART_COLORS } from '@/utils/format'
import WorldMap from '@/components/WorldMap.vue'
import EightMajorBadges from '@/components/EightMajorBadges.vue'
import FlavorRadar from '@/components/FlavorRadar.vue'
import MonthBars from '@/components/MonthBars.vue'
import TastingForm from '@/components/TastingForm.vue'
import StateBlock from '@/components/StateBlock.vue'

const passport = usePassportStore()
const tastings = useTastingsStore()

const formVisible = ref(false)
const editing = ref<Tasting | null>(null)

const stats = computed(() => passport.stats)

const maxCountry = computed(() => Math.max(1, ...(stats.value?.by_country ?? []).map((c) => c.count)))
const maxCuisine = computed(() => Math.max(1, ...(stats.value?.by_cuisine ?? []).map((c) => c.count)))

function openCustom() {
  editing.value = null
  formVisible.value = true
}
function openEdit(t: Tasting) {
  editing.value = t
  formVisible.value = true
}
async function removeTasting(t: Tasting) {
  try {
    await ElMessageBox.confirm(
      `删除「${t.dish_name}」在 ${formatDateZh(t.eaten_at)} 的打卡记录？`,
      '删除打卡',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  try {
    await tastings.remove(t.tasting_id)
    ElMessage.success('已删除，护照统计已更新')
  } catch {
    /* 拦截器已提示 */
  }
}

onMounted(() => {
  passport.ensureLoaded()
  tastings.fetchList({ page: 1, size: 50 })
})
</script>

<template>
  <div class="page passport-page">
    <!-- ============ 照头 ============ -->
    <header class="passport-head rise">
      <div class="ph-left">
        <p class="kicker">FOOD PASSPORT · HOLDER: ME</p>
        <h1>美食护照</h1>
        <p class="sub">每一枚印章，都是一次与世界的味觉握手。</p>
      </div>
      <el-button type="primary" size="large" round @click="openCustom">＋ 记一道菜</el-button>
    </header>

    <StateBlock
      :loading="passport.loading && !stats"
      :error="passport.error"
      :skeleton-rows="4"
      @retry="passport.refresh()"
    >
      <template v-if="stats">
        <!-- 大数字 -->
        <div class="big-numbers stagger">
          <div class="bn paper-card lift">
            <b>{{ stats.total_tastings }}</b>
            <i>总打卡</i>
            <span class="bn-seal stamp">次</span>
          </div>
          <div class="bn paper-card lift">
            <b>{{ stats.countries_unlocked }}<small>/{{ stats.countries_total }}</small></b>
            <i>国家解锁</i>
            <span class="bn-seal stamp">国</span>
          </div>
          <div class="bn paper-card lift">
            <b>{{ stats.cuisines_unlocked }}<small>/{{ stats.cuisines_total }}</small></b>
            <i>菜系解锁</i>
            <span class="bn-seal stamp">系</span>
          </div>
          <div class="bn paper-card lift">
            <b>{{ stats.distinct_dishes }}</b>
            <i>不同的菜</i>
            <span class="bn-seal stamp">道</span>
          </div>
        </div>

        <!-- 世界地图 -->
        <section>
          <div class="section-head">
            <span class="seal-square">图</span>
            <h2>味觉世界地图</h2>
            <span class="en">WORLD MAP</span>
          </div>
          <div class="paper-card map-card rise">
            <StateBlock
              :empty="stats.by_country.length === 0"
              empty-title="地图上还没有你的脚印"
              empty-hint="打卡不同国家的菜，这里会被辣椒红一点点染深。"
              seal-char="图"
            >
              <WorldMap :by-country="stats.by_country" />
            </StateBlock>
          </div>
        </section>

        <!-- 八大菜系徽章 -->
        <section>
          <div class="section-head">
            <span class="seal-square">八</span>
            <h2>八大菜系进度</h2>
            <span class="en">EIGHT MAJOR BADGES</span>
            <span class="spacer" />
            <span class="progress-note">{{ stats.eight_major.unlocked.length }} / 8 已解锁</span>
          </div>
          <EightMajorBadges :progress="stats.eight_major" />
        </section>

        <!-- 雷达 + 月度 -->
        <div class="charts-row">
          <section class="paper-card chart-card rise">
            <div class="section-head inline">
              <span class="seal-square">味</span>
              <h2>口味雷达</h2>
              <span class="en">FLAVOR PROFILE</span>
            </div>
            <FlavorRadar :by-flavor="stats.by_flavor" />
          </section>
          <section class="paper-card chart-card rise" style="animation-delay: 0.08s">
            <div class="section-head inline">
              <span class="seal-square">月</span>
              <h2>月度打卡</h2>
              <span class="en">MONTHLY STAMPS</span>
            </div>
            <MonthBars :by-month="stats.by_month" />
          </section>
        </div>

        <!-- 排行 -->
        <div class="ranks-row">
          <section class="paper-card rank-card rise">
            <div class="section-head inline">
              <span class="seal-square">国</span>
              <h2>国家排行</h2>
            </div>
            <div v-if="stats.by_country.length === 0" class="rank-empty">还没有数据</div>
            <div v-for="(c, i) in stats.by_country.slice(0, 8)" :key="c.country" class="rank-row">
              <span class="rank-no serif" :style="{ color: THEME_CHART_COLORS[i % THEME_CHART_COLORS.length] }">{{ i + 1 }}</span>
              <span class="rank-name">{{ c.country }}</span>
              <span class="rank-bar">
                <i :style="{ width: `${(c.count / maxCountry) * 100}%`, background: THEME_CHART_COLORS[i % THEME_CHART_COLORS.length] }" />
              </span>
              <span class="rank-count">{{ c.count }} 次</span>
              <span class="rank-rating">★ {{ c.avg_rating.toFixed(1) }}</span>
            </div>
          </section>

          <section class="paper-card rank-card rise" style="animation-delay: 0.06s">
            <div class="section-head inline">
              <span class="seal-square">系</span>
              <h2>菜系排行</h2>
            </div>
            <div v-if="stats.by_cuisine.length === 0" class="rank-empty">还没有数据</div>
            <div v-for="(c, i) in stats.by_cuisine.slice(0, 8)" :key="c.cuisine_id" class="rank-row">
              <span class="rank-no serif" :style="{ color: THEME_CHART_COLORS[i % THEME_CHART_COLORS.length] }">{{ i + 1 }}</span>
              <router-link class="rank-name link" :to="`/cuisines/${c.cuisine_id}`">{{ c.cuisine_name }}</router-link>
              <span class="rank-bar">
                <i :style="{ width: `${(c.count / maxCuisine) * 100}%`, background: THEME_CHART_COLORS[i % THEME_CHART_COLORS.length] }" />
              </span>
              <span class="rank-count">{{ c.count }} 次</span>
            </div>
          </section>

          <section class="paper-card rank-card rise" style="animation-delay: 0.12s">
            <div class="section-head inline">
              <span class="seal-square">赞</span>
              <h2>五星好评</h2>
            </div>
            <div v-if="stats.top_rated.length === 0" class="rank-empty">还没有评分记录</div>
            <div v-for="(t, i) in stats.top_rated.slice(0, 8)" :key="i" class="top-row">
              <span class="top-name serif">{{ t.dish_name }}</span>
              <span class="top-stars">{{ '★'.repeat(t.rating) }}<em>{{ '☆'.repeat(Math.max(0, 5 - t.rating)) }}</em></span>
            </div>
          </section>
        </div>
      </template>
    </StateBlock>

    <!-- ============ 打卡时间线 ============ -->
    <section class="timeline-section">
      <div class="section-head">
        <span class="seal-square">迹</span>
        <h2>打卡时间线</h2>
        <span class="en">TASTING TIMELINE</span>
        <span class="spacer" />
        <span v-if="tastings.loaded" class="progress-note">最近 {{ tastings.items.length }} 条</span>
      </div>

      <StateBlock
        :loading="tastings.loading && !tastings.loaded"
        :error="tastings.error"
        :empty="tastings.loaded && tastings.items.length === 0"
        empty-title="时间线还是一张白纸"
        empty-hint="点右上角「记一道菜」，落下第一枚印章。"
        seal-char="迹"
        :skeleton-rows="6"
        @retry="tastings.fetchList({ page: 1, size: 50 })"
      >
        <div class="timeline">
          <article v-for="t in tastings.items" :key="t.tasting_id" class="tl-item">
            <div class="tl-node">
              <span class="stamp tl-seal">{{ (t.dish_name || '菜').charAt(0) }}</span>
            </div>
            <div class="tl-body paper-card lift">
              <div class="tl-head">
                <span class="tl-date serif">{{ formatDateZh(t.eaten_at) }}</span>
                <router-link v-if="t.dish_id" :to="`/dishes/${t.dish_id}`" class="tl-dish serif">
                  {{ t.dish_name }}
                </router-link>
                <b v-else class="tl-dish serif">{{ t.dish_name }}</b>
                <span class="tl-cuisine">{{ t.cuisine_name }}</span>
                <span v-if="t.is_custom" class="tl-custom">自定义</span>
                <span class="spacer" />
                <el-rate :model-value="t.rating" disabled size="small" />
              </div>
              <p class="tl-meta">
                <template v-if="t.city">{{ t.city }}</template>
                <template v-if="t.place"> · {{ t.place }}</template>
                <template v-if="t.country"> · {{ t.country }}</template>
              </p>
              <p v-if="t.note" class="tl-note">{{ t.note }}</p>
              <div class="tl-ops">
                <el-button size="small" text type="primary" @click="openEdit(t)">编辑</el-button>
                <el-button size="small" text type="danger" @click="removeTasting(t)">删除</el-button>
              </div>
            </div>
          </article>
        </div>
      </StateBlock>
    </section>

    <TastingForm v-model="formVisible" :tasting="editing" @saved="formVisible = false" />
  </div>
</template>

<style scoped>
.passport-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
}
.kicker {
  margin: 0 0 8px;
  font-size: 11px;
  letter-spacing: 0.36em;
  color: var(--saffron-deep);
  font-weight: 700;
}
.passport-head h1 {
  margin: 0;
  font-size: 38px;
  font-weight: 900;
}
.sub {
  margin: 10px 0 0;
  font-size: 13.5px;
  color: var(--ink-soft);
}

/* ---- 大数字 ---- */
.big-numbers {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 18px;
  margin-top: 24px;
}
.bn {
  position: relative;
  padding: 22px 24px;
  overflow: hidden;
}
.bn b {
  display: block;
  font-family: var(--font-serif);
  font-size: 44px;
  font-weight: 900;
  color: var(--chili);
  line-height: 1.1;
}
.bn b small {
  font-size: 19px;
  color: var(--ink-faint);
  font-weight: 400;
}
.bn i {
  font-style: normal;
  font-size: 12px;
  letter-spacing: 0.2em;
  color: var(--ink-soft);
}
.bn-seal {
  position: absolute;
  right: -12px;
  top: -12px;
  width: 74px;
  height: 74px;
  font-size: 26px;
  opacity: 0.16;
  transform: rotate(12deg);
}
.bn:nth-child(2) b { color: var(--indigo); }
.bn:nth-child(3) b { color: var(--jade); }
.bn:nth-child(4) b { color: var(--saffron-deep); }

/* ---- 地图 ---- */
.map-card {
  padding: 14px 16px 10px;
}
.progress-note {
  font-size: 12.5px;
  color: var(--ink-soft);
  font-weight: 600;
}

/* ---- 图表 ---- */
.charts-row {
  display: grid;
  grid-template-columns: 1fr 1.3fr;
  gap: 18px;
  margin-top: 34px;
}
.chart-card {
  padding: 20px 22px;
}
.section-head.inline {
  margin: 0 0 8px;
}

/* ---- 排行 ---- */
.ranks-row {
  display: grid;
  grid-template-columns: 1.2fr 1.2fr 1fr;
  gap: 18px;
  margin-top: 18px;
}
.rank-card {
  padding: 20px 22px;
}
.rank-empty {
  font-size: 12.5px;
  color: var(--ink-faint);
  padding: 10px 0;
}
.rank-row {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 6px 0;
  font-size: 13px;
}
.rank-no {
  width: 20px;
  flex: none;
  font-weight: 900;
  font-size: 15px;
}
.rank-name {
  width: 88px;
  flex: none;
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rank-name.link:hover {
  color: var(--chili);
}
.rank-bar {
  flex: 1;
  height: 9px;
  background: var(--paper-deep);
  border-radius: 999px;
  overflow: hidden;
}
.rank-bar i {
  display: block;
  height: 100%;
  border-radius: 999px;
  transition: width 0.6s cubic-bezier(0.22, 1, 0.36, 1);
}
.rank-count {
  flex: none;
  width: 44px;
  text-align: right;
  color: var(--ink-soft);
  font-variant-numeric: tabular-nums;
  font-size: 12px;
}
.rank-rating {
  flex: none;
  width: 44px;
  text-align: right;
  color: var(--saffron-deep);
  font-size: 12px;
}
.top-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 7px 0;
  border-bottom: 1px dashed var(--line);
}
.top-row:last-child {
  border-bottom: none;
}
.top-name {
  font-size: 13.5px;
  font-weight: 700;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.top-stars {
  flex: none;
  color: var(--saffron);
  letter-spacing: 1px;
  font-size: 12px;
}
.top-stars em {
  font-style: normal;
  opacity: 0.4;
}

/* ---- 时间线 ---- */
.timeline-section {
  margin-top: 12px;
}
.timeline {
  position: relative;
  padding-left: 8px;
}
.timeline::before {
  content: '';
  position: absolute;
  left: 33px;
  top: 8px;
  bottom: 8px;
  border-left: 2px dashed var(--line-strong);
}
.tl-item {
  position: relative;
  display: flex;
  gap: 20px;
  padding: 9px 0;
}
.tl-node {
  flex: none;
  width: 52px;
  display: flex;
  justify-content: center;
  padding-top: 14px;
  z-index: 1;
}
.tl-seal {
  width: 44px;
  height: 44px;
  font-size: 18px;
  background: var(--paper-card);
  transform: rotate(-7deg);
}
.tl-body {
  flex: 1;
  padding: 14px 18px;
}
.tl-head {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.tl-date {
  font-size: 13px;
  color: var(--ink-faint);
  font-variant-numeric: tabular-nums;
}
.tl-dish {
  font-size: 17px;
  font-weight: 700;
  color: var(--ink);
}
a.tl-dish:hover {
  color: var(--chili);
}
.tl-cuisine {
  font-size: 11.5px;
  color: var(--indigo);
  background: var(--indigo-soft);
  padding: 2px 10px;
  border-radius: 999px;
}
.tl-custom {
  font-size: 10.5px;
  color: var(--purple);
  border: 1px dashed rgba(124, 77, 188, 0.5);
  padding: 1px 8px;
  border-radius: 999px;
}
.tl-head .spacer {
  flex: 1;
}
.tl-meta {
  margin: 6px 0 0;
  font-size: 12px;
  color: var(--ink-soft);
}
.tl-note {
  margin: 8px 0 0;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--ink-soft);
  background: var(--paper-overlay);
  border-left: 3px solid var(--saffron);
  padding: 6px 10px;
  border-radius: 0 6px 6px 0;
}
.tl-ops {
  display: flex;
  justify-content: flex-end;
  gap: 2px;
  margin-top: 4px;
}
</style>