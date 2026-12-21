<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue';
import * as echarts from 'echarts';

const sampleData = [
  { circlesize: '12%', num: 24, size: 18, name: '研发', color: '#5470c6' },
  { circlesize: '28%', num: 32, size: 20, name: '产品', color: '#91cc75' },
  { circlesize: '46%', num: 40, size: 22, name: '市场', color: '#fac858' },
  { circlesize: '64%', num: 48, size: 24, name: '运营', color: '#ee6666' },
  { circlesize: '82%', num: 56, size: 26, name: '用户', color: '#73c0de' }
];

const props = defineProps({
  // 树形数据
  data: {
    type: Array,
    default: () => []
  },
  // 主题
  theme: {
    type: String,
    default: 'auto' // 'light' | 'dark' | 'default'
  },
})

// ============ Emits ============
const loading = ref(false)
const error = ref(null)
const chartRef = ref(null)
let myChart = null
const roundDatas=(num, size, name, color,mark)=>{
    const datas = [];
    let i;
    for (i = 0; i < num; i++) {
        datas.push({
            name: 'circle' + i
        });
    }
    // const mark = Math.floor(Math.random() * num);
    const validmark=((mark % num) + num) % num

    datas[validmark] = {
        name: 'circle' + validmark,
        value: name,
        symbolSize: size,
        itemStyle: {
            color: color
        },
        label: {
            show: true,
            formatter: name,
            position: 'center'
        }
    };
    return datas;
}

const linkDatas = (num) => {
    if (num < 2) return [];
    return Array.from({ length: num }, (_, index) => ({
        source: 'circle' + index,
        target: 'circle' + ((index + 1) % num)
    }));
}

const starSeries=(circlesize, data, link)=> {
    const star = {
        type: 'graph',
        layout: 'circular',
        symbol: 'circle',
        symbolSize: 1,
        width: circlesize,
        height: circlesize,
        data: data,
        links: link
    };
    return star;
}

onMounted(() => { 
  const chartDom = chartRef.value
  if (!chartDom) return
  const chartData = props.data.length > 0 ? props.data : sampleData
  const series = chartData.map((item) => starSeries(
    item.circlesize,
    roundDatas(
      item.num,
      item.size,
      item.name,
      item.color,
      item.num === 1 ? 0 : Math.floor(Math.random() * item.num)
    ),
    linkDatas(item.num)
  ))

  myChart = echarts.init(chartDom);
  const option = {      
    toolbox: {
      top:10,
      left:10,
      feature: {        
        saveAsImage: {
          name:props.file_name
        }
      }
    },
    series
  }
  myChart.setOption(option);
});

onBeforeUnmount(() => {
  myChart?.dispose();
});
</script>
<template>
  <div class="page-layout">
    <main class="page-content">
      <div class="chart-wrapper">
        <div ref="chartRef" id="main"></div>
        <div v-if="loading" class="loading">加载中...</div>
        <div v-if="error" class="error">{{ error }}</div>
      </div>
    </main>
  </div>
</template>


<style>
.page-layout {
  display: flex;
  min-height: calc(100vh - 34px);
  min-height: calc(100dvh - 34px);
  background: #fff;
}

.page-content {
  flex: 1;
  min-width: 0;
  min-height: 400px;
}

.loading {
  text-align: center;
  padding: 20px;
}
.error {
  color: red;
}
.chart-wrapper {
  width: 100%;
  position: relative;
}

#main {
  width: 100%;
  height: 100%;
  min-width: 1060px;
  min-height: 500px;
}
</style>
