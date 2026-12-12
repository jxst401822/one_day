<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import VChart from 'vue-echarts'
import echarts, { ensureWorldMap, type EChartsOption } from '@/utils/echarts'
import type { CountryStat } from '@/types'

const props = defineProps<{ byCountry: CountryStat[] }>()

const mapReady = ref(false)
const mapError = ref<string | null>(null)

async function load() {
  mapError.value = null
  try {
    await ensureWorldMap()
    mapReady.value = true
  } catch (e) {
    mapError.value = (e as Error).message ?? '世界地图加载失败'
  }
}
onMounted(load)

/** GeoJSON 使用「United States / Korea / Czech Rep.」等短名，做少量容错别名 */
const NAME_ALIASES: Record<string, string> = {
  USA: 'United States',
  'United States of America': 'United States',
  US: 'United States',
  UK: 'United Kingdom',
  'Great Britain': 'United Kingdom',
  England: 'United Kingdom',
  'South Korea': 'Korea',
  'Korea, South': 'Korea',
  'Republic of Korea': 'Korea',
  'North Korea': 'Dem. Rep. Korea',
  'Czech Republic': 'Czech Rep.',
  Czechia: 'Czech Rep.',
  Russia: 'Russia',
  'Russian Federation': 'Russia',
  Vietnam: 'Vietnam',
  'Viet Nam': 'Vietnam',
  Iran: 'Iran',
  Syria: 'Syria',
  Laos: 'Lao PDR',
  Brunei: 'Brunei',
  'Ivory Coast': "Côte d'Ivoire",
  'Cape Verde': 'Cape Verde',
  Macedonia: 'Macedonia',
  Moldova: 'Moldova',
  Tanzania: 'Tanzania',
  Congo: 'Congo',
  'DR Congo': 'Dem. Rep. Congo',
  Bolivia: 'Bolivia',
  Venezuela: 'Venezuela'
}

interface MapDatum {
  name: string
  value: number
  country: string
  avg_rating: number
}

const data = computed<MapDatum[]>(() =>
  props.byCountry.map((c) => ({
    name: NAME_ALIASES[c.country_en] ?? c.country_en,
    value: c.count,
    country: c.country,
    avg_rating: c.avg_rating
  }))
)

const maxCount = computed(() => Math.max(1, ...props.byCountry.map((c) => c.count)))

const option = computed<EChartsOption>(() => ({
  backgroundColor: 'transparent',
  tooltip: {
    trigger: 'item',
    backgroundColor: '#fdf8ee',
    borderColor: '#cdbb9b',
    textStyle: { color: '#2a211c', fontSize: 12 },
    formatter: (params: unknown) => {
      const p = params as { name?: string; data?: MapDatum }
      const d = p.data
      if (d && d.value > 0) {
        return `<b style="font-family:serif">${d.country}</b>（${p.name}）<br/>打卡 <b style="color:#c73e1d">${d.value}</b> 次 · 均分 <b style="color:#c07f1d">${d.avg_rating.toFixed(1)}</b>`
      }
      return `${p.name ?? ''}<br/><span style="color:#a2937f">还没有在这里吃过饭</span>`
    }
  },
  visualMap: {
    type: 'continuous',
    min: 0,
    max: maxCount.value,
    left: 18,
    bottom: 14,
    orient: 'horizontal',
    itemWidth: 12,
    itemHeight: 110,
    text: ['吃得多', '吃得少'],
    textStyle: { color: '#6f6156', fontSize: 11 },
    calculable: true,
    inRange: {
      color: ['#efe0bd', '#ecc987', '#e9a13b', '#d96c4f', '#c73e1d', '#8f2a10']
    },
    outOfRange: { color: ['#e9dfca'] }
  },
  series: [
    {
      type: 'map',
      map: 'world',
      roam: true,
      scaleLimit: { min: 1, max: 6 },
      zoom: 1.15,
      center: [12, 24],
      nameProperty: 'name',
      selectedMode: false,
      data: data.value as unknown as Record<string, unknown>[],
      itemStyle: {
        areaColor: '#e9dfca',
        borderColor: '#c9b99a',
        borderWidth: 0.6
      },
      emphasis: {
        label: { show: false },
        itemStyle: { areaColor: '#e9a13b', borderColor: '#9e2f14', borderWidth: 1 }
      },
      label: { show: false }
    }
  ]
}))

void echarts
</script>

<template>
  <div class="world-map">
    <div v-if="mapError" class="state-block">
      <div class="stamp state-seal">图</div>
      <h3>世界地图加载失败</h3>
      <p>{{ mapError }}</p>
      <el-button type="primary" plain @click="load">重试</el-button>
    </div>
    <el-skeleton v-else-if="!mapReady" :rows="6" animated class="map-skeleton" />
    <v-chart v-else class="chart" :option="option" autoresize />
    <p class="map-hint">滚轮缩放 · 拖拽平移 · 颜色越深，吃得越多</p>
  </div>
</template>

<style scoped>
.world-map {
  position: relative;
}
.chart {
  width: 100%;
  height: 470px;
}
.map-skeleton {
  padding: 24px;
}
.map-hint {
  margin: 6px 4px 0;
  font-size: 11px;
  letter-spacing: 0.08em;
  color: var(--ink-faint);
  text-align: right;
}
</style>