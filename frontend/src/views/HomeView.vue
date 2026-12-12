<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { usePassportStore } from '@/stores/passport'
import { fetchRecommend } from '@/api/recommend'
import type { RecommendItem, RecommendStrategy } from '@/types'
import DishCard from '@/components/DishCard.vue'
import StateBlock from '@/components/StateBlock.vue'

const router = useRouter()
const passport = usePassportStore()

const searchQ = ref('')
const examples = ['冬天暖胃不太辣的汤', '西红柿 鸡蛋', '不辣的川菜']

function goSearch(q?: string) {
  const query = (q ?? searchQ.value).trim()
  router.push({ path: '/search', query: query ? { q: query } : {} })
}

/* ---- 下一道吃什么 ---- */
const recLoading = ref(false)
const recError = ref<string | null>(null)
const recItems = ref<RecommendItem[]>([])
const recStrategy = ref<RecommendStrategy | null>(null)
const explore = ref(false)

async function loadRecommend() {
  recLoading.value = true
  recError.value = null
  try {
    const res = await fetchRecommend(6, explore.value)
    recItems.value = res.items ?? []
    recStrategy.value = res.strategy
  } catch (e) {
    recError.value = (e as Error).message ?? '推荐加载失败'
  } finally {
    recLoading.value = false
  }
}

function toggleExplore(v: boolean) {
  explore.value = v
  loadRecommend()
}

onMounted(() => {
  passport.ensureLoaded()
  loadRecommend()
})
</script>

<template>
  <div class="page home">
    <!-- ============ 首屏 ============ -->
    <section class="hero">
      <div class="hero-left">
        <p class="kicker rise" style="animation-delay: 0.02s">ONE DAY · 美食护照 · NO.0001</p>
        <h1 class="rise" style="animation-delay: 0.08s">
          告诉我你<span class="accent">吃过</span>什么，<br />
          我告诉你世界上还有哪些菜<span class="accent underline">在等你</span>。
        </h1>
        <p class="sub rise" style="animation-delay: 0.16s">
          一本盖满印章的味觉护照：搜索全世界的菜、用冰箱里的食材开火、
          打卡解锁八大菜系与未知的国度。
        </p>

        <div class="search-box rise" style="animation-delay: 0.24s">
          <svg class="s-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
            <circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.2" />
            <path d="M15.5 15.5 L21 21" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" />
          </svg>
          <input
            v-model="searchQ"
            placeholder="想吃什么？试试「冬天暖胃不太辣的汤」…"
            @keyup.enter="goSearch()"
          />
          <el-button type="primary" size="large" class="go" @click="goSearch()">出 发</el-button>
        </div>

        <div class="examples rise" style="animation-delay: 0.32s">
          <span class="ex-label">试试：</span>
          <button v-for="ex in examples" :key="ex" class="ex-chip" @click="goSearch(ex)">
            {{ ex }}
          </button>
        </div>
      </div>

      <!-- 护照印章装饰 -->
      <div class="hero-right rise" style="animation-delay: 0.3s" aria-hidden="true">
        <svg class="round-stamp" viewBox="0 0 220 220">
          <defs>
            <path id="stamp-circle" d="M110,110 m-78,0 a78,78 0 1,1 156,0 a78,78 0 1,1 -156,0" />
          </defs>
          <circle cx="110" cy="110" r="102" fill="none" stroke="currentColor" stroke-width="3" />
          <circle cx="110" cy="110" r="94" fill="none" stroke="currentColor" stroke-width="1.2" stroke-dasharray="4 4" />
          <circle cx="110" cy="110" r="60" fill="none" stroke="currentColor" stroke-width="1.6" />
          <text font-size="13.5" letter-spacing="3.5" fill="currentColor" font-weight="700">
            <textPath href="#stamp-circle" startOffset="0%">
              ONE DAY · FOOD PASSPORT · 日食记 · 味觉签证 ·
            </textPath>
          </text>
          <text x="110" y="128" text-anchor="middle" font-size="52" fill="currentColor"
            font-family="Noto Serif SC, STZhongsong, SimSun, serif" font-weight="700">食</text>
        </svg>
        <span class="rect-stamp r1">入境 · 川菜</span>
        <span class="rect-stamp r2">VISA · 深夜食堂</span>
        <span class="rect-stamp r3">已核验 · 好吃</span>
      </div>
    </section>

    <!-- ============ 护照摘要（登机牌） ============ -->
    <section class="summary-section">
      <div class="section-head">
        <span class="seal-square">照</span>
        <h2>我的护照</h2>
        <span class="en">PASSPORT SUMMARY</span>
        <span class="spacer" />
        <router-link to="/passport" class="more">打开护照 →</router-link>
      </div>

      <StateBlock
        :loading="passport.loading && !passport.stats"
        :error="passport.error"
        :skeleton-rows="3"
        @retry="passport.refresh()"
      >
        <div v-if="passport.stats" class="boarding-pass paper-card lift">
          <div class="bp-main">
            <div class="bp-stat">
              <b>{{ passport.stats.total_tastings }}</b>
              <i>次打卡</i>
            </div>
            <div class="bp-stat">
              <b>{{ passport.stats.countries_unlocked }}<small>/{{ passport.stats.countries_total }}</small></b>
              <i>国家解锁</i>
            </div>
            <div class="bp-stat">
              <b>{{ passport.stats.cuisines_unlocked }}<small>/{{ passport.stats.cuisines_total }}</small></b>
              <i>菜系解锁</i>
            </div>
            <div class="bp-stat eight">
              <b>{{ passport.eightUnlockedCount }}<small>/8</small></b>
              <i>八大菜系</i>
              <span class="dots">
                <i
                  v-for="n in 8"
                  :key="n"
                  class="dot"
                  :class="{ on: n <= passport.eightUnlockedCount }"
                />
              </span>
            </div>
          </div>
          <div class="bp-tear" aria-hidden="true" />
          <div class="bp-side">
            <span class="bp-label">HOLDER</span>
            <b class="serif">我 · me</b>
            <span class="bp-label">DISTINCT DISHES</span>
            <b>{{ passport.stats.distinct_dishes }} 道不同的菜</b>
            <span class="barcode" aria-hidden="true" />
          </div>
        </div>
        <div v-else class="state-block paper-card">
          <div class="stamp state-seal">照</div>
          <h3>护照还是空白的</h3>
          <p>去打卡第一道菜，开启你的味觉签证。</p>
        </div>
      </StateBlock>
    </section>

    <!-- ============ 下一道吃什么 ============ -->
    <section class="rec-section">
      <div class="section-head">
        <span class="seal-square">荐</span>
        <h2>下一道吃什么</h2>
        <span class="en">NEXT DISH</span>
        <span v-if="recStrategy" class="strategy-tag">
          {{ recStrategy === 'cold_start' ? '冷启动 · 从代表菜开始' : '基于你的口味画像' }}
        </span>
        <span class="spacer" />
        <span class="explore-ctl">
          探索未知国度
          <el-switch :model-value="explore" size="small" @change="toggleExplore(Boolean($event))" />
        </span>
        <el-button size="small" round :loading="recLoading" @click="loadRecommend">换一批</el-button>
      </div>

      <StateBlock
        :loading="recLoading"
        :error="recError"
        :empty="!recLoading && !recError && recItems.length === 0"
        empty-title="暂时没有可推荐的菜"
        empty-hint="先去打卡几道喜欢的菜（4 星以上），口味画像就会长出来。"
        seal-char="荐"
        :skeleton-rows="4"
        @retry="loadRecommend"
      >
        <div class="rec-scroll stagger">
          <DishCard
            v-for="item in recItems"
            :key="item.dish_id"
            :dish="item"
            :reason="item.reason"
            :strategy="recStrategy"
            class="rec-card"
          />
        </div>
      </StateBlock>
    </section>
  </div>
</template>

<style scoped>
.home {
  padding-top: calc(var(--nav-h) + 44px);
}

/* ---- 首屏 ---- */
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 40px;
  align-items: center;
  min-height: 380px;
}
.kicker {
  margin: 0 0 14px;
  font-size: 11px;
  letter-spacing: 0.4em;
  color: var(--saffron-deep);
  font-weight: 700;
}
.hero h1 {
  margin: 0;
  font-size: 44px;
  line-height: 1.32;
  font-weight: 900;
}
.accent {
  color: var(--chili);
}
.accent.underline {
  background: linear-gradient(180deg, transparent 68%, rgba(233, 161, 59, 0.55) 68%);
}
.sub {
  margin: 16px 0 26px;
  max-width: 560px;
  font-size: 14.5px;
  line-height: 1.9;
  color: var(--ink-soft);
}
.search-box {
  display: flex;
  align-items: center;
  gap: 10px;
  max-width: 640px;
  padding: 8px 8px 8px 18px;
  background: var(--paper-card);
  border: 2px solid var(--ink);
  border-radius: 14px;
  box-shadow: 5px 5px 0 rgba(199, 62, 29, 0.28);
  transition: box-shadow 0.25s, transform 0.25s;
}
.search-box:focus-within {
  box-shadow: 7px 7px 0 rgba(199, 62, 29, 0.4);
  transform: translate(-1px, -1px);
}
.s-icon {
  color: var(--chili);
  flex: none;
}
.search-box input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: 16px;
  color: var(--ink);
  font-family: var(--font-body);
  min-width: 0;
}
.search-box input::placeholder {
  color: var(--ink-faint);
}
.go {
  font-size: 15px;
  letter-spacing: 0.2em;
  padding: 12px 26px;
  height: auto;
}
.examples {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 9px;
  flex-wrap: wrap;
}
.ex-label {
  font-size: 12px;
  color: var(--ink-faint);
}
.ex-chip {
  border: 1.5px dashed var(--line-strong);
  background: var(--paper-overlay);
  color: var(--ink-soft);
  font-size: 12.5px;
  padding: 5px 14px;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.2s;
  font-family: var(--font-body);
}
.ex-chip:hover {
  border-color: var(--chili);
  border-style: solid;
  color: var(--chili);
  background: var(--chili-soft);
  transform: translateY(-2px) rotate(-1deg);
}

/* ---- 印章装饰 ---- */
.hero-right {
  position: relative;
  height: 320px;
  color: var(--chili);
}
.round-stamp {
  position: absolute;
  top: 12px;
  left: 30px;
  width: 230px;
  height: 230px;
  opacity: 0.72;
  transform: rotate(-10deg);
  animation: stamp-float 7s ease-in-out infinite alternate;
}
@keyframes stamp-float {
  from { transform: rotate(-10deg) translateY(0); }
  to { transform: rotate(-6deg) translateY(-10px); }
}
.rect-stamp {
  position: absolute;
  padding: 6px 14px;
  border: 2.5px solid currentColor;
  border-radius: 6px;
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: 13px;
  letter-spacing: 0.14em;
  opacity: 0.68;
  background: rgba(255, 251, 242, 0.4);
  box-shadow: inset 0 0 0 1.5px rgba(255, 251, 242, 0.6);
}
.r1 { top: 6px; right: 4px; color: var(--jade); transform: rotate(7deg); }
.r2 { bottom: 44px; left: 0; color: var(--indigo); transform: rotate(-6deg); }
.r3 { bottom: 4px; right: 22px; color: var(--saffron-deep); transform: rotate(4deg); }

/* ---- 登机牌摘要 ---- */
.more {
  font-size: 13px;
  font-weight: 600;
}
.boarding-pass {
  display: flex;
  overflow: hidden;
  background:
    radial-gradient(420px 200px at 0% 0%, rgba(233, 161, 59, 0.12), transparent 65%),
    var(--paper-card);
}
.bp-main {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  padding: 26px 30px;
}
.bp-stat b {
  display: block;
  font-family: var(--font-serif);
  font-size: 38px;
  font-weight: 900;
  color: var(--chili);
  line-height: 1.1;
}
.bp-stat b small {
  font-size: 17px;
  color: var(--ink-faint);
  font-weight: 400;
}
.bp-stat i {
  font-style: normal;
  font-size: 12px;
  letter-spacing: 0.16em;
  color: var(--ink-soft);
}
.bp-stat.eight b {
  color: var(--saffron-deep);
}
.dots {
  display: flex;
  gap: 4px;
  margin-top: 7px;
}
.dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  border: 1.5px solid var(--line-strong);
  background: transparent;
}
.dot.on {
  background: var(--chili);
  border-color: var(--chili);
}
.bp-tear {
  width: 0;
  border-left: 2px dashed var(--line-strong);
  position: relative;
  margin: 10px 0;
}
.bp-tear::before,
.bp-tear::after {
  content: '';
  position: absolute;
  left: -11px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--paper);
  border: 1px solid var(--line);
}
.bp-tear::before { top: -20px; }
.bp-tear::after { bottom: -20px; }
.bp-side {
  width: 250px;
  flex: none;
  padding: 22px 26px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  background:
    repeating-linear-gradient(-45deg, rgba(58, 91, 160, 0.045) 0 12px, transparent 12px 24px),
    var(--paper-overlay);
}
.bp-label {
  font-size: 9px;
  letter-spacing: 0.3em;
  color: var(--ink-faint);
  margin-top: 8px;
}
.bp-side b {
  font-size: 15px;
  color: var(--ink);
}
.barcode {
  margin-top: auto;
  height: 34px;
  background: repeating-linear-gradient(
    90deg,
    var(--ink) 0 2px, transparent 2px 4px,
    var(--ink) 4px 7px, transparent 7px 9px,
    var(--ink) 9px 10px, transparent 10px 14px
  );
  opacity: 0.75;
  border-radius: 2px;
}

/* ---- 推荐 ---- */
.strategy-tag {
  font-size: 11px;
  color: var(--purple);
  background: var(--ai-soft);
  border: 1px dashed rgba(124, 77, 188, 0.45);
  padding: 2px 10px;
  border-radius: 999px;
}
.explore-ctl {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  color: var(--ink-soft);
  margin-right: 10px;
}
.rec-scroll {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 292px;
  gap: 18px;
  overflow-x: auto;
  padding: 6px 4px 18px;
  scroll-snap-type: x proximity;
}
.rec-card {
  scroll-snap-align: start;
}
</style>