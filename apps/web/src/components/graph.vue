<script setup>
import { computed, onMounted, onBeforeUnmount, ref, watch, nextTick } from 'vue';
import * as echarts from 'echarts';
import { createImageExportFeature } from '@/util/chartImageExport'

const sampleNodes = [
  { name: '需求分析', value: 28, symbolSize: 64, itemStyle: { color: '#5470c6' } },
  { name: '产品设计', value: 24, symbolSize: 58, itemStyle: { color: '#91cc75' } },
  { name: '研发实现', value: 36, symbolSize: 72, itemStyle: { color: '#fac858' } },
  { name: '质量验证', value: 20, symbolSize: 52, itemStyle: { color: '#ee6666' } },
  { name: '上线运营', value: 30, symbolSize: 62, itemStyle: { color: '#73c0de' } }
];
const sampleLinks = [
  { source: '需求分析', target: '产品设计', value: 8 },
  { source: '产品设计', target: '研发实现', value: 10 },
  { source: '研发实现', target: '质量验证', value: 7 },
  { source: '质量验证', target: '上线运营', value: 6 },
  { source: '上线运营', target: '需求分析', value: 4 },
  { source: '产品设计', target: '质量验证', value: 3 }
];

const escapeTooltipText = (value) => String(value ?? '').replace(/[&<>"']/g, (character) => ({
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;'
})[character])

const props = defineProps({
  data: {
    type: Array,
    default: () => []  // 提供默认值
  },
  link: {
    type: Array,
    default: () => []  // 提供默认值
  },
  layout: {
    type: String,
    default: 'none'
  },
  title: {
    type: String,
    default: '组件关系图'
  }
})

const usingSampleData = computed(() => (
  props.data.length === 0 && props.link.length === 0
));
const chartData = computed(() => (
  usingSampleData.value ? sampleNodes : props.data
));
const chartLinks = computed(() => (
  usingSampleData.value ? sampleLinks : props.link
));

const emit = defineEmits([
  'chart-ready',
  'error'
])
const seriesData = ref([])
const chartContainer = ref(null)
let myChart = null
const loading = ref(false)
const error = ref(null)

// 检查容器尺寸
const checkContainerSize = () => {
  if (!chartContainer.value) return false
  
  const { clientWidth, clientHeight } = chartContainer.value
  // console.log('容器尺寸:', clientWidth, clientHeight) // 调试用
  
  return clientWidth > 0 && clientHeight > 0
}

// 初始化图表
const initChart = async () => {
  if (!chartContainer.value) return
  
  try {
    // 等待DOM完全渲染
    await nextTick()
    
    // 检查容器尺寸，如果为0则等待一段时间再试
    if (!checkContainerSize()) {
      console.log('容器尺寸为0，等待重试...')
      setTimeout(initChart, 100) // 100ms后重试
      return
    }
    
    // 如果已存在图表实例，先销毁
    if (myChart) {
      myChart.dispose()
    }
    
    // 创建新图表实例
    myChart = echarts.init(chartContainer.value)
    
    // 设置基本选项
    await updateChartOptions()
    
    // 监听窗口大小变化
    window.addEventListener('resize', handleResize)
    
    emit('chart-ready', myChart)
    
  } catch (err) {
    console.error('图表初始化失败:', err)
    error.value = '图表初始化失败'
    emit('error', err)
  }
}

// 更新图表选项
const updateChartOptions = async () => {
  if (!myChart) return
  
  // 确保容器有尺寸
  if (!checkContainerSize()) {
    console.warn('容器尺寸为0，无法更新图表')
    return
  }
  
  const option = {
    title: {
      text: props.title,
      left: 'center',
      top: 10,
      textStyle: {
        fontSize: 14,
        fontWeight: 'normal'
      }
    },
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        if (params.dataType === 'node') {
          return escapeTooltipText(params.name);
        }
        if (params.dataType === 'edge') {
          return `${escapeTooltipText(params.data.source)} → ${escapeTooltipText(params.data.target)}`;
        }
        return '';
      }
    },
    toolbox: {
      top: 10,
      left: 10,
      feature: createImageExportFeature(props.file_name || props.title)
    },
    series: [{
      type: 'graph',
      layout: usingSampleData.value ? 'force' : props.layout,
      draggable:true,    
      symbolSize: 100,
      roam: true,
      label: {
        show: true
      },
      data: chartData.value,
      // data:[{name:'xxx',value:'xxx',symbolSize:10,Symbol:'rect'}],
      links: chartLinks.value,
      // links:[],
      lineStyle: {
        opacity: 0.9,
        width: 2,
        curveness: 0
      },
      force: {
        initLayout: 'circular',
        gravity: 0.1,
        repulsion: 1000
      }
    }],
  }
  
  // 设置选项并立即渲染
  myChart.setOption(option)
  
  // 确保图表渲染完成
  await nextTick()
}

// 处理窗口大小变化
const handleResize = () => {
  if (myChart && checkContainerSize()) {
    myChart.resize()
  }
}

// 监听数据变化，更新图表
watch([() => props.data, () => props.link], async () => {
  if (myChart) {
    await nextTick()
    updateChartOptions()
  }
}, { deep: true })

// 监听布局变化
watch(() => props.layout, async () => {
  if (myChart) {
    await nextTick()
    updateChartOptions()
  }
})

// 组件挂载后初始化
onMounted(async () => {
  // console.log(props.data)
  // 等待DOM完全渲染
  await nextTick()
  // 给容器一点时间获取尺寸
  setTimeout(() => {
    initChart()
  }, 50)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  myChart?.dispose()
  myChart = null
})

defineExpose({
  getChart: () => myChart,
  updateChart: updateChartOptions,
  resize: () => myChart?.resize()
})
</script>

<template>
  <div class="chart-wrapper">
    <div 
      ref="chartContainer" 
      class="chart-container"      
    >
  </div>
    
    <div v-if="loading" class="loading">加载中...</div>
    <div v-if="error" class="error">{{ error }}</div>
  </div>
</template>

<style scoped>
.chart-wrapper {
  width: 100%;
  height: 100%;
  position: relative;
}

.chart-container {
  width: 100%;
  height: 100%;
  min-width: 0;
  min-height: 0;
  background-color: white; 
  /* border-radius: 50%; */
}

.loading, .error {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  padding: 20px;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 4px;
  z-index: 10;
}

.error {
  color: #f56c6c;
  border: 1px solid #f56c6c;
}

.loading {
  color: #909399;
  border: 1px solid #909399;
}
</style>