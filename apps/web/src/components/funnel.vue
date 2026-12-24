// funnel.vue - 添加 loading prop
<script setup>
import { onMounted,ref,computed,watch,onUnmounted } from 'vue'; // 1. 引入钩子
import * as echarts from 'echarts';
import { createImageExportFeature } from '@/util/chartImageExport'
// 在 props 中添加 loading
const loading = ref(false)
const props = defineProps({
  data: {
    type: Array,
    default: () => []
  },
  title: {
    type: String,
    default: '数据漏斗图'
  },
  loading: {  // 添加 loading prop
    type: Boolean,
    default: false
  }
});

const sampleData = [
  { name: '访问用户', value: 1000 },
  { name: '注册用户', value: 720 },
  { name: '活跃用户', value: 460 },
  { name: '付费用户', value: 240 },
  { name: '复购用户', value: 120 }
];

// 在模板中使用 loading 状态
// 注意：需要在 template 中使用 props.loading 而不是本地的 loading
const chartContainer = ref(null);
let chartInstance = null;
const error = ref(null)

const chartData = computed(() => (
  props.data.length > 0 ? props.data : sampleData
));

const hasData = computed(() => {
  return chartData.value.length > 0;
});

// 刷新数据
const refreshData = () => {
  if (chartInstance && hasData.value) {
    updateChart();
  }
};

// 格式化漏斗图数据
const formatData = () => {
  if (!hasData.value) return [];
  
  // 确保数据有正确的格式
  return chartData.value
};

// 更新图表配置
const updateChart = () => {
  if (!chartInstance || !hasData.value) return;
  
  const formattedData = formatData();
  // const maxValue = Math.max(...formattedData.map(d => d.value), 100);
  
  const option = {
    title: {
      show: props.title ? true : false,
      text: props.title,
      left: 'center',
      top: 0,
      textStyle: {
        fontSize: 14,
        fontWeight: 'normal'
      }
    },
    toolbox: {
      top:10,
      left:10,
      feature: createImageExportFeature('漏斗图')
    },
    // tooltip: {
    //   trigger: 'item',
    //   // formatter: (params) => {
    //   //   const percent = ((params.value / maxValue) * 100).toFixed(1);
    //   //   return `${params.name}<br/>数值：${params.value}<br/>占比：${percent}%`;
    //   // },
    //   backgroundColor: 'rgba(0,0,0,0.7)',
    //   borderColor: '#333',
    //   borderWidth: 0,
    //   textStyle: {
    //     color: '#fff'
    //   }
    // },
    // legend: {
    //   orient: 'vertical',
    //   left: 'left',
    //   data: formattedData.map(item => item.name),
    //   textStyle: {
    //     fontSize: 12
    //   },
    //   formatter: (name) => {
    //     const item = formattedData.find(d => d.name === name);
    //     return `${name} : ${item?.value || 0}`;
    //   }
    // },
    series: [
      {
        name: '漏斗图',
        type: 'funnel',
        // left: '15%',
        // width: '50%',
        sort: 'none', // 降序排列
        // gap: 2, // 间距
        label: {
          show: true,
          position: 'inside',
          formatter: '{b} : {d}%',
          fontSize: 12,
          fontWeight: 'bold'
        },
        // labelLine: {
        //   length: 10,
        //   lineStyle: {
        //     width: 1,
        //     type: 'solid'
        //   }
        // },
        // itemStyle: {
        //   borderColor: '#fff',
        //   borderWidth: 1,
        //   borderRadius: 8
        // },
        // emphasis: {
        //   label: {
        //     fontSize: 14,
        //     fontWeight: 'bold'
        //   },
        //   itemStyle: {
        //     shadowBlur: 10,
        //     shadowOffsetX: 0,
        //     shadowColor: 'rgba(0, 0, 0, 0.5)'
        //   }
        // },
        data: formattedData
      }
    ],
    color: ['#5470c6', '#fac858', '#ee6666', '#73c0de', '#3ba272', '#fc8452', '#9a60b4', '#ea7ccc'],
    graphic: !hasData.value ? [
      {
        type: 'text',
        left: 'center',
        top: 'middle',
        style: {
          text: '暂无数据',
          fill: '#999',
          fontSize: 14
        }
      }
    ] : []
  };
  
  chartInstance.setOption(option, true);
};

// 初始化图表
const initChart = () => {
  if (!chartContainer.value) return;
  
  if (chartInstance) {
    chartInstance.dispose();
  }
  
  chartInstance = echarts.init(chartContainer.value);
  
  updateChart();
};

// 监听数据变化
watch(() => props.data, () => {
  if (chartInstance) {
    updateChart();
    error.value = '';
  }
}, { deep: true });

// 监听标题变化
watch(() => props.title, () => {
  if (chartInstance && hasData.value) {
    updateChart();
  }
});

// 窗口适配
const handleResize = () => {
  if (chartInstance) {
    chartInstance.resize();
  }
};

onMounted(async() => {
  initChart();
  window.addEventListener('resize', handleResize);
  await console.log(props.data)
});

onUnmounted(() => {
  if (chartInstance) {
    chartInstance.dispose();
    chartInstance = null;
  }
  window.removeEventListener('resize', handleResize);
});
</script>

<template>
  <div class="funnel-wrapper">
    <div class="funnel-header">
      <h3 class="funnel-title">{{ title }}</h3>
    </div>
    <div 
      ref="chartContainer" 
      class="funnel-container"
    ></div>
    <div v-if="loading" class="loading">加载中...</div>
    <div v-if="error" class="error">error</div>
  </div>
</template>

<style>
.loading {
  text-align: center;
  padding: 20px;
}
.error {
  color: red;
}
.funnel-wrapper {
  width: 100%;
  height: 100%;
  position: relative;
}

.funnel-header {
  position: absolute;
  z-index: 1;
  top: 12px;
  left: 50%;
  transform: translateX(-50%);
  pointer-events: none;
}

.funnel-title {
  margin: 0;
}

.funnel-container {
  width: 100%;
  height: 100%;
}
</style>