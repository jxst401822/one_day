<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import type { EChartsOption } from '@/utils/echarts'
import type { MonthStat } from '@/types'
import { formatMonthZh } from '@/utils/format'

const props = defineProps<{ byMonth: MonthStat[] }>()

const hasData = computed(() => props.byMonth.length > 0)

const option = computed<EChartsOption>(() => ({
  backgroundColor: 'transparent',
  tooltip: {
    trigger: 'axis',
    axisPointer: { type: 'shadow' },
    backgroundColor: '#fdf8ee',
    borderColor: '#cdbb9b',
    textStyle: { color: '#2a211c', fontSize: 12 },
    formatter: (params: unknown) => {
      const arr = params as { name: string; value: number }[]
      const p = arr[0]
      return `${p.name}<br/>打卡 <b style="color:#c73e1d">${p.value}</b> 次`
    }
  },
  grid: { left: 40, right: 18, top: 30, bottom: 34 },
  xAxis: {
    type: 'category',
    data: props.byMonth.map((m) => formatMonthZh(m.month, props.byMonth.length > 8)),
    axisLine: { lineStyle: { color: '#cdbb9b' } },
    axisTick: { show: false },
    axisLabel: { color: '#6f6156', fontSize: 11 }
  },
  yAxis: {
    type: 'value',
    minInterval: 1,
    splitLine: { lineStyle: { color: '#e2d5bd', type: 'dashed' } },
    axisLabel: { color: '#a2937f', fontSize: 11 }
  },
  series: [
    {
      type: 'bar',
      data: props.byMonth.map((m) => m.count),
      barMaxWidth: 34,
      itemStyle: {
        borderRadius: [6, 6, 0, 0],
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: '#e9a13b' },
            { offset: 1, color: '#c73e1d' }
          ]
        }
      },
      emphasis: {
        itemStyle: { color: '#9e2f14' }
      },
      label: { show: true, position: 'top', color: '#9e2f14', fontWeight: 700, fontSize: 11 }
    }
  ]
}))
</script>

<template>
  <div v-if="!hasData" class="state-block">
    <div class="stamp state-seal">月</div>
    <h3>还没有月度记录</h3>
    <p>每一次打卡，都会在这里留下一个月的脚印。</p>
  </div>
  <v-chart v-else class="bars" :option="option" autoresize />
</template>

<style scoped>
.bars {
  width: 100%;
  height: 280px;
}
</style>