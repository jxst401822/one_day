<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import type { EChartsOption } from '@/utils/echarts'
import type { FlavorStat } from '@/types'

const props = defineProps<{ byFlavor: FlavorStat[] }>()

const hasData = computed(() => props.byFlavor.length > 0)

const option = computed<EChartsOption>(() => {
  const max = Math.max(1, ...props.byFlavor.map((f) => f.count))
  return {
    backgroundColor: 'transparent',
    tooltip: {
      backgroundColor: '#fdf8ee',
      borderColor: '#cdbb9b',
      textStyle: { color: '#2a211c', fontSize: 12 }
    },
    radar: {
      indicator: props.byFlavor.map((f) => ({ name: f.flavor, max: Math.ceil(max * 1.15) })),
      radius: '66%',
      center: ['50%', '52%'],
      axisName: {
        color: '#4d4238',
        fontSize: 13,
        fontFamily: 'Noto Serif SC, STZhongsong, SimSun, serif',
        fontWeight: 700
      },
      splitLine: { lineStyle: { color: '#d8c9ae' } },
      axisLine: { lineStyle: { color: '#cdbb9b' } },
      splitArea: {
        areaStyle: { color: ['rgba(247,241,229,0.5)', 'rgba(239,229,209,0.5)'] }
      }
    },
    series: [
      {
        type: 'radar',
        data: [
          {
            name: '打卡次数',
            value: props.byFlavor.map((f) => f.count),
            symbol: 'circle',
            symbolSize: 6,
            lineStyle: { color: '#c73e1d', width: 2.5 },
            itemStyle: { color: '#e9a13b', borderColor: '#c73e1d', borderWidth: 1.5 },
            areaStyle: {
              color: {
                type: 'radial',
                x: 0.5,
                y: 0.5,
                r: 0.8,
                colorStops: [
                  { offset: 0, color: 'rgba(233,161,59,0.42)' },
                  { offset: 1, color: 'rgba(199,62,29,0.24)' }
                ]
              }
            },
            label: { show: true, color: '#9e2f14', fontSize: 11, fontWeight: 700 }
          }
        ]
      }
    ]
  }
})
</script>

<template>
  <div v-if="!hasData" class="state-block">
    <div class="stamp state-seal">味</div>
    <h3>口味画像尚未生成</h3>
    <p>去打卡几道菜，这里会长出你的口味雷达。</p>
  </div>
  <v-chart v-else class="radar" :option="option" autoresize />
</template>

<style scoped>
.radar {
  width: 100%;
  height: 320px;
}
</style>