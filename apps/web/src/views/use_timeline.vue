<template>
  <div class="container">
    <div class="charts-wrapper">
      <div class="chart-item">
        <timeline
          ref="treeRef"
          :title_list="title1"
          :option_list="option"
          @click="handleNodeClick"
          @ready="onChartReady"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import timeline from '@/components/timeline.vue'
import system from '@/components/system.vue'
import { get_eleData } from '@/api/simple_api'
import earth from '@/data/其余文件/earth.json'
import { worldData } from '@/data/其余文件/data'

echarts.registerMap('earth', earth)

const treeRef = ref(null)

const earthRegionData = (earth.features || []).map((feature) => ({
  name: feature.properties?.name,
  value: 0,
  adcode: feature.properties?.adcode,
  level: feature.properties?.level
}))

// 时间轴标题：元素星系、地球与太阳系
const title1 = ['元素', '地球', '太阳系']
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
// 每个时间点对应的 option
const option = [
  {
    title: { text: '元素', left: 'center', top: 10 },
    series: []
  },
  {
    title: { text: '地球地图', left: 'center', top: 10 },
    tooltip: { trigger: 'item' },
    visualMap: {
      min: 0,
      max: 100,
      left: 'left',
      top: 'bottom',
      text: ['高', '低'],
      inRange: { color: ['#e8f5e9', '#4caf50', '#2e7d32'] },
      show: false
    },
    series: [{
      name: '地球地图',
      type: 'map',
      map: 'earth',
      roam: true,
      label: { show: false },
      data: earthRegionData
    }]
  },
  {
    title: { text: '太阳系图', left: 'center', top: 10 },
    series: []
  }
]

const activeIndex = ref(0)

const handleNodeClick = (params) => {
  // console.log('点击节点:', params.data.name)
}

const onChartReady = (chart) => {
  chart.on('timelinechanged', (params) => {
    activeIndex.value = params.currentIndex
  })
}

const eleData = ref([])
const eleDataLoading = ref(false)
const eleDataError = ref('')

onMounted(async () => {
  eleDataLoading.value = true
  try {
    const data = await get_eleData()
    eleData.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('获取元素数据失败:', error)
    eleDataError.value = '元素数据加载失败'
  } finally {
    eleDataLoading.value = false
  }
})
</script>

<style scoped>
.container {
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
  text-align: center;
}

.charts-wrapper {
  display: grid;
  grid-template-columns: 1fr;
  gap: 24px;
}

.chart-item {
  position: relative;
  min-width: 100%;
  height: 500px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  overflow: hidden;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.system-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 60px;
}

.chart-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  color: #909399;
}

@media screen and (max-width: 768px) {
  .chart-item {
    min-width: 100%;
    height: 400px;
  }
}
</style>