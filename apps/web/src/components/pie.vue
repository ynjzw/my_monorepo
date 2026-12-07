<template>
  <div class="pie-chart" :style="{ height: props.height }">
    <div ref="chartElement" class="pie-chart__canvas"></div>
    <div v-if="props.loading" class="pie-chart__overlay">加载中...</div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  data: {
    type: Array,
    default: () => []
  },
  title: {
    type: String,
    default: ''
  },
  height: {
    type: String,
    default: '360px'
  },
  doughnut: {
    type: Boolean,
    default: false
  },
  showLegend: {
    type: Boolean,
    default: true
  },
  emptyText: {
    type: String,
    default: '暂无数据'
  },
  colors: {
    type: Array,
    default: () => [
      '#5470c6', '#91cc75', '#fac858', '#ee6666',
      '#73c0de', '#3ba272', '#fc8452', '#9a60b4'
    ]
  },
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['slice-click', 'ready'])
const chartElement = ref(null)
const hasData = computed(() => Array.isArray(props.data) && props.data.length > 0)
let chartInstance = null
let resizeObserver = null

const renderChart = () => {
  if (!chartInstance) return

  chartInstance.setOption({
    color: props.colors,
    title: props.title
      ? {
          text: props.title,
          left: 'center',
          top: 8,
          textStyle: { fontSize: 16, fontWeight: 'normal' }
        }
      : { show: false },
    tooltip: {
      trigger: 'item',
      formatter: '{b}<br/>{c} ({d}%)'
    },
    legend: {
      show: props.showLegend,
      type: 'scroll',
      bottom: 0,
      left: 'center'
    },
    graphic: hasData.value
      ? []
      : [{
          type: 'text',
          left: 'center',
          top: 'middle',
          style: {
            text: props.emptyText,
            fill: '#999',
            fontSize: 14
          }
        }],
    series: [{
      name: props.title || '饼图',
      type: 'pie',
      radius: props.doughnut ? ['40%', '68%'] : '68%',
      center: ['50%', props.showLegend ? '48%' : '52%'],
      avoidLabelOverlap: true,
      itemStyle: {
        borderColor: '#fff',
        borderWidth: 2
      },
      label: {
        formatter: '{b}: {d}%'
      },
      emphasis: {
        scale: true,
        scaleSize: 8,
        itemStyle: {
          shadowBlur: 10,
          shadowColor: 'rgba(0, 0, 0, 0.2)'
        }
      },
      data: props.data
    }]
  }, true)
}

const handleResize = () => chartInstance?.resize()

onMounted(() => {
  if (!chartElement.value) return

  chartInstance = echarts.init(chartElement.value)
  chartInstance.on('click', (params) => {
    if (params.seriesType === 'pie') {
      emit('slice-click', params.data)
    }
  })
  renderChart()
  emit('ready', chartInstance)

  window.addEventListener('resize', handleResize)
  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(handleResize)
    resizeObserver.observe(chartElement.value)
  }
})

watch(
  () => [props.data, props.title, props.doughnut, props.showLegend, props.emptyText, props.colors],
  renderChart,
  { deep: true }
)

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  resizeObserver?.disconnect()
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<style scoped>
.pie-chart {
  position: relative;
  width: 100%;
  min-height: 200px;
}

.pie-chart__canvas {
  width: 100%;
  height: 100%;
}

.pie-chart__overlay {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: #999;
  background: rgb(255 255 255 / 55%);
  pointer-events: none;
}
</style>
