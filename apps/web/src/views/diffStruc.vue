<script setup>
import { ref } from 'vue';
import circle from '../components/circle.vue';
import system from '../components/system.vue';
import graph from '../components/graph.vue';
import tree from '../components/tree.vue';
import funnel from '../components/funnel.vue';

const tabs = [
  { name: '星系图', label: '星系图', component: system },
  {
    name: '关系图',
    label: '关系图',
    component: graph,
  },
  { name: '等级图', label: '等级图', component: tree },
  { name: '兼容图', label: '兼容图', component: circle },
  { name: '漏斗图', label: '漏斗图', component: funnel }
]
const currentTab = ref(tabs[0])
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
    <main class="graph-stage">
      <component :is="currentTab.component" />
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
  flex: 1;
  min-height: 520px;
  padding: 12px 18px 18px;
}
</style>