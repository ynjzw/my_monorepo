<script setup>
import { ref } from 'vue';
import circle from '../components/circle.vue';
import system from '../components/system.vue';
import graph from '../components/graph.vue';
import tree from '../components/tree.vue';
import funnel from '../components/funnel.vue';

const tabs = [
  { name: '星系图', label: '星系图', component: system },
  { name: '关系图', label: '关系图', component: graph },
  { name: '等级图', label: '等级图', component: tree },
  { name: '兼容图', label: '兼容图', component: circle },
  { name: '漏斗图', label: '漏斗图', component: funnel }
]
const currentTab = ref(tabs[0].component)
</script>
<template>
    <div>
        <div class="tab-nav">
        <button 
          v-for="tab in tabs" 
          :key="tab.name"
          @click="currentTab = tab.component"
          :class="{ active: currentTab === tab.component }"
        >
          {{ tab.label }}
        </button>
        <component :is="currentTab" />
      </div> 
    </div>
</template>