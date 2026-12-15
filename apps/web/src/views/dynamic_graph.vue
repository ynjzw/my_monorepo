<template>
  <div class="chart-wrapper">
    <div v-if="selectedNode" class="node-editor" @click.stop>
      <div class="node-editor-heading">
        <strong>编辑节点 {{ selectedNode.id }}</strong>
        <button type="button" aria-label="关闭节点编辑" @click="selectedNode = null">×</button>
      </div>
      <label class="editor-control">
        <span>大小 <b>{{ nodeSize }}</b></span>
        <input v-model.number="nodeSize" type="range" min="8" max="80" step="2" @input="updateSelectedNode">
      </label>
      <label class="editor-control">
        <span>颜色</span>
        <input v-model="nodeColor" type="color" @input="updateSelectedNode">
      </label>
      <label class="editor-control">
        <span>形状</span>
        <select v-model="nodeShape" @change="updateSelectedNode">
          <option value="circle">圆形</option>
          <option value="rect">矩形</option>
          <option value="roundRect">圆角矩形</option>
          <option value="triangle">三角形</option>
          <option value="diamond">菱形</option>
          <option value="pin">图钉</option>
          <option value="arrow">箭头</option>
        </select>
      </label>
    </div>
    <div
      v-if="imagePreview"
      class="image-preview-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="节点图片预览"
      @click.self="imagePreview = null"
    >
      <div class="image-preview">
        <button type="button" aria-label="关闭图片预览" @click="imagePreview = null">×</button>
        <img :src="imagePreview" alt="节点图片">
      </div>
    </div>
    <div id="main">
        <div id="main1" ref="main1Ref">
        </div>
        <div id="main2" ref="main2Ref">
        </div>
        <div id="main3" ref="main3Ref">
        </div>
        <div id="main4" ref="main4Ref">
        </div>
    </div>
    <div v-if="loading" class="loading">加载中...</div>
    <div v-if="error" class="error">{{ error }}</div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue';
import * as echarts from 'echarts';
import 'echarts-gl'

const loading = ref(false)
const error = ref(null)
const intervalIds = []
const chartInstances = []
const main1Ref = ref(null)
const main2Ref = ref(null)
const main3Ref = ref(null)
const main4Ref = ref(null)
const selectedNode = ref(null)
const imagePreview = ref(null)
const nodeSize = ref(20)
const nodeColor = ref('#5470c6')
const nodeShape = ref('circle')
const colorPalette = [
    '#5470c6', '#fac858', '#ee6666','#73cede', '#3ba272',
    '#fc8452', '#9a60b4', '#ea7ccc','#73c0de','#7ec0de'
];
const cleanup = () => {
    intervalIds.forEach(clearInterval)
    chartInstances.forEach(chart => chart.dispose())
    intervalIds.length = 0
    chartInstances.length = 0
}

const getChart = (chartDom) => {
    if (!chartDom) {
        throw new Error('Chart container is not mounted')
    }

    const existingChart = echarts.getInstanceByDom(chartDom)
    if (existingChart) {
        return existingChart
    }

    const chart = echarts.init(chartDom)
    chartInstances.push(chart)
    return chart
}

const getNodeImage = (node) => {
    if (typeof node.image === 'string') {
        return node.image.startsWith('image://') ? node.image.slice('image://'.length) : node.image
    }

    return typeof node.symbol === 'string' && node.symbol.startsWith('image://')
        ? node.symbol.slice('image://'.length)
        : null
}

const test1=()=>{
    const myChart = getChart(main1Ref.value)
    const edges = []
    const data = []
    let nextNodeId = 0
    let tickCount = 0

    myChart.on('click', (params) => {
        if (params.componentType !== 'series' || params.seriesType !== 'graph' || params.dataType !== 'node') {
            return
        }

        selectedNode.value = params.data
        imagePreview.value = getNodeImage(params.data)
        nodeSize.value = params.data.symbolSize ?? 20
        nodeColor.value = params.data.itemStyle?.color ?? '#5470c6'
        nodeShape.value = typeof params.data.symbol === 'string' && params.data.symbol.startsWith('image://')
            ? 'circle'
            : params.data.symbol ?? 'circle'
    })

    const render = () => {
        myChart.setOption({
            series: [{
            type: 'graph',
            layout: 'force',
            animation: false,
            data: data,
            force: {
                repulsion: 100,
                edgeLength: 5
            },
            edges: edges
            }]
        })
    };

    render()
    intervalIds.push(setInterval(() => {
        tickCount++
        const nodeId = nextNodeId++
        data.push({
            id: String(nodeId),
            symbolSize: 20,
            symbol: 'circle',
            itemStyle: {
                color: colorPalette[nodeId % colorPalette.length]
            }
        });
        const source = data[Math.floor(Math.random() * data.length)]
        let target = data[Math.floor(Math.random() * data.length)]
        if (data.length > 1) {
            while (target.id === source.id) {
                target = data[Math.floor(Math.random() * data.length)]
            }
            edges.push({
                source: source.id,
                target: target.id
            });
        }
        if (tickCount % 5 === 0) {
            if (edges.length > 0) {
                edges.splice(Math.floor(Math.random() * edges.length), 1)
            }
            if (data.length > 1) {
                const nodeIndex = 1 + Math.floor(Math.random() * (data.length - 1))
                const [removedNode] = data.splice(nodeIndex, 3)
                if (selectedNode.value && !data.some(node => node.id === selectedNode.value.id)) {
                    selectedNode.value = null
                }
                for (let i = edges.length - 1; i >= 0; i--) {
                    if (edges[i].source === removedNode.id || edges[i].target === removedNode.id) {
                        edges.splice(i, 1)
                    }
                }
            }
        }
        render()
    }, 1000))
}

const updateSelectedNode = () => {
    if (!selectedNode.value) return

    selectedNode.value.symbolSize = nodeSize.value
    selectedNode.value.symbol = nodeShape.value
    selectedNode.value.itemStyle = {
        ...selectedNode.value.itemStyle,
        color: nodeColor.value
    }

    const chart = echarts.getInstanceByDom(main1Ref.value)
    chart?.setOption({
        series: [{
            data: chart.getOption().series[0].data.map(node =>
                node.id === selectedNode.value.id ? selectedNode.value : node
            )
        }]
    })
}

const test2=()=>{
    const myChart = getChart(main2Ref.value);
    var option;
    let nextNodeId = 0
    let tickCount = 0
    const data = [];
    const render = () => {
        myChart.setOption({
            series: [{
            type: 'graph',
            layout: 'force',
            data: data,
            force: {
                repulsion: 100,
                edgeLength: 5
            },
            edges: []
            }]
        })
    };

    render()
    intervalIds.push(setInterval(() => {
        tickCount++
        data.push({
            id: String(nextNodeId++),
            itemStyle: {
                color: colorPalette[nextNodeId % colorPalette.length]
            }
        });
        if (tickCount % 3 === 0) {
            
            if (data.length > 1) {
                const nodeIndex = Math.floor(Math.random() * data.length )
                data.splice(nodeIndex, 2)
            }
        }
        render()
    }, 1000))
}

const test3=()=>{
    const myChart = getChart(main3Ref.value);
    var option;
    let nextNodeId = 0
    let tickCount = 0
    const data = [];
    for (let i = 0; i < 10000; i++) {
        data.push({
            id: String(nextNodeId++),
            symbolSize: 2
        });
    }
    myChart.setOption({
        series: [{
        type: 'graph',
        layout: 'force',
        data: data,
        force: {
            repulsion: 100,
            edgeLength: 5
        },
        edges: []
        }]
    })
}
const test4=()=>{
    const myChart = getChart(main2Ref.value);
    var option;
    let nextNodeId = 0
    let tickCount = 0
    const nodes = [
        {
            x: Math.random() * myChart.getWidth(),
            y: Math.random() * myChart.getHeight(),
            symbolSize: 10,
            value: 1
        },
        {
            x: Math.random() * myChart.getWidth(),
            y: Math.random() * myChart.getHeight(),
            symbolSize: 100,
            value: 1
        },
        {
            x: Math.random() * myChart.getWidth(),
            y: Math.random() * myChart.getHeight(),
            symbolSize: 50,
            value: 1
        },
        {
            x: Math.random() * myChart.getWidth(),
            y: Math.random() * myChart.getHeight(),
            symbolSize: 80,
            value: 1
        }
    ];
    myChart.setOption({
        series: [
            {
                type: 'graphGL',
                nodes: nodes,
                edges: [],
                lineStyle: {
                    color: 'rgba(255,255,255,0.2)'
                },
                itemStyle: {
                    opacity: 1
                },
                forceAtlas2: {
                    steps: 1,
                    stopThreshold: 1,
                    jitterTolerence: 10,
                    edgeWeight: [0.2, 1],
                    gravity: 0,
                    edgeWeightInfluence: 1,
                    scaling: 0.2
                }
            }
        ]
    })
}

onMounted( () => {
    test1()
    // test2()
    // test3()
    test4()
})
onBeforeUnmount(cleanup)
</script>


<style>
.loading {
  text-align: center;
  padding: 20px;
}
.error {
  color: red;
}
.chart-wrapper {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 500px; /* 设置最小高度 */
  min-width: 800px; 
}

.node-editor {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 2;
  width: 220px;
  padding: 14px;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  background: rgb(255 255 255 / 96%);
  box-shadow: 0 4px 16px rgb(15 23 42 / 14%);
  color: #1f2937;
  font: 14px/1.4 Arial, sans-serif;
}

.node-editor-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.node-editor-heading button {
  border: 0;
  background: none;
  color: #6b7280;
  font-size: 20px;
  cursor: pointer;
}

.editor-control {
  display: grid;
  grid-template-columns: 56px 1fr;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
}

.editor-control input[type='range'] {
  width: 100%;
}

.editor-control input[type='color'] {
  width: 42px;
  height: 28px;
  padding: 2px;
}

.editor-control select {
  min-width: 0;
  padding: 4px;
}

.image-preview-backdrop {
  position: fixed;
  inset: 0;
  z-index: 10;
  display: grid;
  place-items: center;
  padding: 24px;
  background: rgb(0 0 0 / 65%);
}

.image-preview {
  position: relative;
  max-width: min(90vw, 1000px);
  max-height: 90vh;
  padding: 12px;
  border-radius: 8px;
  background: #fff;
}

.image-preview button {
  position: absolute;
  top: 4px;
  right: 8px;
  border: 0;
  background: rgb(255 255 255 / 85%);
  color: #1f2937;
  font-size: 24px;
  line-height: 1;
  cursor: pointer;
}

.image-preview img {
  display: block;
  max-width: calc(90vw - 48px);
  max-height: calc(90vh - 48px);
  object-fit: contain;
}

#main {
  width: 100%;
  height: 100%;
  min-width: 400px;
  min-height: 400px;
  display: grid;
  grid-template-columns: repeat(2, 400px);
}

#main1 {
  width: 400px;
  height: 400px;
  min-width: 400px;
  min-height: 400px;
}
#main2 {
  width: 400px;
  height: 400px;
  min-width: 400px;
  min-height: 400px;
}
#main3 {
  width: 400px;
  height: 400px;
  min-width: 400px;
  min-height: 400px;
}

#main4 {
  width: 400px;
  height: 400px;
  min-width: 400px;
  min-height: 400px;
}
</style>