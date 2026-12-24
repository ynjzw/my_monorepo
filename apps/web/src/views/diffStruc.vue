<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import circle from '../components/circle.vue';
import system from '../components/system.vue';
import graph from '../components/graph.vue';
import tree from '../components/tree.vue';
import funnel from '../components/funnel.vue';
import { generateChartData } from '@/api/simple_api';

const tabs = [
  { id: 'system', name: '星系图', label: '星系图', component: system },
  { id: 'graph', name: '关系图', label: '关系图', component: graph },
  { id: 'tree', name: '等级图', label: '等级图', component: tree },
  { id: 'circle', name: '兼容图', label: '兼容图', component: circle },
  { id: 'funnel', name: '漏斗图', label: '漏斗图', component: funnel }
]
const currentTab = ref(tabs[0])
const generatedData = ref({})
const chartRevision = ref({})
const isGenerating = ref(false)
const generationError = ref('')

const circleDataFromTree = (node) => {
  const result = { $count: node.value ?? 10 }
  for (const child of node.children || []) {
    result[child.name] = circleDataFromTree(child)
  }
  return result
}

const currentChartProps = computed(() => {
  const chartData = generatedData.value[currentTab.value.id]
  if (!chartData) {
    return currentTab.value.id === 'circle' ? { height: '100%' } : {}
  }
  if (currentTab.value.id === 'circle') {
    return {
      data: { [chartData.data.name]: circleDataFromTree(chartData.data) },
      height: '100%'
    }
  }
  return chartData
})

const sendPetResponse = (message) => {
  window.dispatchEvent(new CustomEvent('desktop-pet-response', {
    detail: { message }
  }))
}

const handlePetMessage = async (event) => {
  if (isGenerating.value) return

  const requestedTab = currentTab.value
  isGenerating.value = true
  generationError.value = ''
  try {
    const result = await generateChartData(event.detail.text, requestedTab.id)
    generatedData.value = {
      ...generatedData.value,
      [requestedTab.id]: result
    }
    chartRevision.value = {
      ...chartRevision.value,
      [requestedTab.id]: (chartRevision.value[requestedTab.id] || 0) + 1
    }
    sendPetResponse(`已为「${requestedTab.label}」生成数据，可以切换图表查看或点击保存图片。`)
  } catch (error) {
    console.error('生成图表数据失败:', error)
    generationError.value = error.response?.data?.detail || '图表数据生成失败，请稍后重试。'
    sendPetResponse(generationError.value)
  } finally {
    isGenerating.value = false
  }
}

onMounted(() => {
  window.addEventListener('desktop-pet-message', handlePetMessage)
})

onBeforeUnmount(() => {
  window.removeEventListener('desktop-pet-message', handlePetMessage)
})
</script>
<template>
  <div class="diff-structure-page">
    <nav class="tab-nav" aria-label="结构图切换">
      <button
        v-for="tab in tabs"
        :key="tab.name"
        type="button"
        @click="currentTab = tab"
        :class="{ active: currentTab.name === tab.name }"
      >
        {{ tab.label }}
      </button>
    </nav>
    <main class="graph-stage" :aria-busy="isGenerating">
      <p v-if="generationError" class="generation-error" role="alert">{{ generationError }}</p>
      <div class="chart-host">
        <component
          :is="currentTab.component"
          :key="`${currentTab.id}-${chartRevision[currentTab.id] || 0}`"
          v-bind="currentChartProps"
        />
      </div>
    </main>
  </div>
</template>

<style scoped>
.diff-structure-page {
  display: flex;
  min-height: calc(100vh - 34px);
  min-height: calc(100dvh - 34px);
  flex-direction: column;
  background: #fff;
}

.tab-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 14px 18px 10px;
  border-bottom: 1px solid #edf0f7;
}

.tab-nav button {
  min-width: 72px;
  padding: 8px 14px;
  border: 1px solid #dde2ec;
  border-radius: 8px;
  background: #fff;
  color: #46516a;
  cursor: pointer;
  transition: 0.2s ease;
}

.tab-nav button:hover {
  border-color: #5b67f1;
  color: #4d57d9;
}

.tab-nav button.active {
  border-color: #5b67f1;
  background: #5b67f1;
  color: #fff;
  box-shadow: 0 4px 12px rgba(91, 103, 241, 0.2);
}

.graph-stage {
  width: 100%;
  padding: 12px 18px 18px;
}

.chart-host {
  width: 100%;
  max-width: 1120px;
  height: 600px;
  margin: 0 auto;
}

.generation-error {
  margin: 0 auto 10px;
  color: #b42318;
  text-align: center;
}
</style>