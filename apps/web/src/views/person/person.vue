<script setup>

import { ref, onMounted, onBeforeUnmount } from 'vue';
import * as echarts from 'echarts';
import { useRouter, useRoute } from 'vue-router'
const router = useRouter();
const route = useRoute();
const loading = ref(false)
const error = ref(null)
const chartRef = ref(null)
let myChart = null
const roundDatas=(num, size, starname, color,mark = 0)=>{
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
        value: starname,
        symbolSize: size,
        itemStyle: {
            color: color
        },
        label: {
            show: true,
            formatter: starname,
            position: 'top'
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

const starSeries=(circlesize, data, link, flag)=> {
    const star = {
        type: 'graph',
        layout: 'circular',
        circular: {
            rotateLabel: flag
        },
        symbol: 'circle',
        symbolSize: 1,
        width: circlesize,
        height: circlesize,
        data: data,
        links: link
    };
    return star;
}

onMounted(async()=>{
  const chartDom = chartRef.value
  if (!chartDom) return

  myChart = echarts.init(chartDom);
  var option;  
  option = {
      backgroundColor: '#1d1626',
      series: [
          starSeries('1%',  roundDatas(1,  30, '我', '#ef4136'), [], false),
          starSeries('35%', roundDatas(40, 15, '父母', '#72baa7',Math.floor(Math.random() * 40)), linkDatas(40), false),
          starSeries('35%', roundDatas(40, 15, '兄弟姐妹', '#72baa7',Math.floor(Math.random() * 40)), linkDatas(40), false),
          starSeries('35%', roundDatas(40, 15, '配偶', '#72baa7',Math.floor(Math.random() * 40)), linkDatas(40), false),
          starSeries('65%', roundDatas(60, 15, '朋友', '#c88400',Math.floor(Math.random() * 60)), linkDatas(60), false),
          starSeries('65%', roundDatas(60, 15, '同事', '#c88400',Math.floor(Math.random() * 60)), linkDatas(60), false),
          starSeries('65%', roundDatas(60, 15, '亲戚', '#c88400',Math.floor(Math.random() * 60)), linkDatas(60), false),
          starSeries('85%', roundDatas(90, 15, '陌生人', '#00BFFF',Math.floor(Math.random() * 90)), linkDatas(90), false),          
      ],
      // series: [
      //     starSeries('1%',  roundDatas(1,  30, '我', '#ef4136'), [], false),
      //     starSeries('35%', roundDatas(40, 15, '亲人', '#72baa7',Math.floor(Math.random() * 40)), linkDatas(40), false),
      //     starSeries('55%', roundDatas(55, 15, '熟人', '#c88400',Math.floor(Math.random() * 55)), linkDatas(55), false),
      //     starSeries('75%', roundDatas(75, 15, '陌生人', '#00BFFF',Math.floor(Math.random() * 75)), linkDatas(75), false),
      //     starSeries('95%', roundDatas(95, 15, '仇人', '#ef4136',Math.floor(Math.random() * 95)), linkDatas(95), false),
      // ]
  }
  option && myChart.setOption(option);
});


</script>

<template>
  <div v-if="route.name === 'person'" class="page-layout">
    <main class="page-content">
      <div class="chart-wrapper">
        <div ref="chartRef" id="main"
        ></div>
        <div v-if="loading" class="loading">加载中...</div>
        <div v-if="error" class="error">{{ error }}</div>
      </div>
    </main>
  </div>
  <router-view v-else />
</template>
<style scoped>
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
  min-width: 400px;
  min-height: 400px;
  position: relative;
}

#main {
  width: 100%;
  height: 100%;
  min-width: 400px;
  min-height: 400px;
}
</style>