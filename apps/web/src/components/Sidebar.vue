<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

const props = defineProps({
  context: {
    type: String,
    required: true,
    validator: (value) => ['person', 'world'].includes(value)
  }
})
const route = useRoute()

const sections = computed(() => props.context === 'person'
  ? [
      { label: '总览总论', route: '' },
      { label: '人际网络/各元素占比', route: 'person' },
      { label: '生理' , route: '' },
      { label: '心理' , route: '' },
      { label: '收入/支出/储蓄' , route: '' }
    ]
  : [
      { label: '总览总论', route: ''},
      { label: '从原子到社会', route: 'atom2social' },
      // { label: '社会通识', route: '' },
      // { label: '居安思危', route: 'supply_chain'},
      { label: '架构',route: 'diffStruc'},
      { label: '数据上传', route: 'uploadpage' },
      // { label: '供应链分析', route: 'supply_chain'},
      // { label: '知识图谱', route: 'dynamic_graph'},
      { label: '资源流', route: 'cash_flow'},
      // { label: '行业板块', route: 'stock_sector'},
      // { label: '产业' , route: '' },
      // { label: '专业' , route: '' },
      { label: '资源与愿望', route: 'skill_resource_wish'},
      { label: '沙盘', route: 'scenario_simulation'}
    ])

const selected = ref('')
const architectureExpanded = ref(true)

const selectSection = (section) => {
  selected.value = section.label
}

watch(() => props.context, () => {
  selected.value = ''
}, { immediate: true })

watch(() => route.name, (name) => {
  if (['use_graph', 'use_circle'].includes(name)) {
    architectureExpanded.value = true
  }
})
</script>

<template>
  <aside class="context-sidebar" aria-label="页面侧边栏">
    <nav>
      <section v-for="section in sections" :key="section.label" class="sidebar-section">
        <button
          v-if="section.children"
          class="section-button"
          :class="{ 'is-selected': section.children.some(child => route.name === child.route) }"
          :aria-expanded="architectureExpanded"
          type="button"
          @click="architectureExpanded = !architectureExpanded"
        >
          <span>{{ section.label }}</span>
        </button>
        <div v-if="section.children && architectureExpanded" class="sidebar-subsections">
          <RouterLink
            v-for="child in section.children"
            :key="child.label"
            class="section-button subsection-button"
            :class="{ 'is-selected': route.name === child.route }"
            :to="{ name: child.route }"
          >
            <span>{{ child.label }}</span>
          </RouterLink>
        </div>
        <RouterLink
          v-if="section.route"
          class="section-button"
          :class="{ 'is-selected': route.name === section.route }"
          :to="{ name: section.route }"
        >
          <span>{{ section.label }}</span>
        </RouterLink>
        <button
          v-else-if="!section.children"
          class="section-button"
          :class="{ 'is-selected': selected === section.label }"
          type="button"
          @click="selectSection(section)"
        >
          <span>{{ section.label }}</span>
        </button>
      </section>
    </nav>
  </aside>
</template>

<style scoped>
.context-sidebar {
  box-sizing: border-box;
  flex: 0 0 220px;
  width: 220px;
  max-height: calc(100dvh - 34px);
  overflow: auto;
  padding: 22px 12px;
  border-right: 1px solid #e8edf3;
  background: #fff;
  color: #334155;
}

.sidebar-section + .sidebar-section {
  margin-top: 8px;
}

.sidebar-subsections {
  margin-top: 4px;
}

.subsection-button {
  min-height: 36px;
  padding-left: 24px;
  font-size: 13px;
  font-weight: 500;
}

.section-button {
  display: flex;
  width: 100%;
  align-items: center;
  border: 0;
  border-radius: 7px;
  background: transparent;
  color: inherit;
  cursor: pointer;
  font: inherit;
  text-align: left;
  text-decoration: none;
  min-height: 40px;
  gap: 10px;
  padding: 0 10px;
  font-size: 14px;
  font-weight: 600;
}

.section-button:hover {
  background: #f1f5f9;
  color: #1d4ed8;
}

.section-button.is-selected {
  background: #eff6ff;
  color: #1d4ed8;
}

.section-icon {
  display: inline-grid;
  width: 20px;
  place-items: center;
  color: #64748b;
  font-size: 16px;
}

@media (max-width: 600px) {
  .context-sidebar {
    flex-basis: 160px;
    width: 160px;
    padding-right: 8px;
    padding-left: 8px;
  }
}
</style>
