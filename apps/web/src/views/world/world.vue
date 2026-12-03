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


onMounted(() => { 
  const chartDom = chartRef.value
  if (!chartDom) return

  myChart = echarts.init(chartDom);
  var option;  
  option = {
      backgroundColor: 'black',
      series: [
          starSeries('1%',  roundDatas(1,  40, '太阳', '#ef4136'), [], false),
          starSeries('15%', roundDatas(30, 15, '水星', '#72baa7',Math.floor(Math.random() * 30)), linkDatas(30), false),
          starSeries('25%', roundDatas(40, 15, '金星', '#c88400',Math.floor(Math.random() * 40)), linkDatas(40), false),
          starSeries('35%', roundDatas(50, 15, '地球', '#00BFFF',Math.floor(Math.random() * 50)), linkDatas(50), false),
          starSeries('45%', roundDatas(60, 15, '火星', '#FF5809',Math.floor(Math.random() * 60)), linkDatas(60), false),
          starSeries('55%', roundDatas(70, 20, '木星', '#e0861a',Math.floor(Math.random() * 70)), linkDatas(70), false),
          starSeries('65%', roundDatas(80, 23, '土星', '#33a3dc',Math.floor(Math.random() * 80)), linkDatas(80), false),
          starSeries('75%', roundDatas(90, 28, '天王星', '#8f4b4a',Math.floor(Math.random() * 90)), linkDatas(90), false),
          starSeries('85%', roundDatas(100, 30, '海王星', '#afb4db',Math.floor(Math.random() * 100)), linkDatas(100), false)
        
      ]
  }
    option && myChart.setOption(option);
//   option && myChart.setOption(option);
  
  // 节点点击事件
  myChart.on('click', function (params) {
    if (params.data?.value !== '地球') return
    router.push({ name: '地球' })
  })
});
</script>
<template>
  <div v-if="route.name === 'world'" class="page-layout">
    <main class="page-content">
      <div class="chart-wrapper">
        <div ref="chartRef" id="main"></div>
        <div v-if="loading" class="loading">加载中...</div>
        <div v-if="error" class="error">{{ error }}</div>
      </div>
    </main>
  </div>
  <router-view v-else />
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
