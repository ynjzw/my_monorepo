<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import globe from 'vanta/dist/vanta.globe.min.js'

defineProps({
  title: {
    type: String,
    default: '总览总论'
  }
})

const vantaRef = ref(null)
let vantaEffect = null

function isWebGLAvailable() {
  try {
    const canvas = document.createElement('canvas')
    const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl')
    if (!gl) return false
    gl.getExtension('WEBGL_lose_context')?.loseContext()
    return true
  } catch {
    return false
  }
}

onMounted(() => {
  if (!vantaRef.value || !isWebGLAvailable()) return

  try {
    vantaEffect = globe({
      el: vantaRef.value,
      mouseControls: true,
      touchControls: true,
      gyroControls: false,
      minHeight: 200.0,
      minWidth: 200.0,
      blurFactor: 0.5,
      speed: 1.2,
      zoom: 1.0,
    })
  } catch (error) {
    console.warn('WebGL 初始化失败，已降级为静态背景:', error)
    vantaEffect = null
  }
})

onBeforeUnmount(() => {
  if (vantaEffect && typeof vantaEffect.destroy === 'function') {
    vantaEffect.destroy()
  }
  vantaEffect = null
})
</script>

<template>
  <div ref="vantaRef" class="vanta-scene">
    <div class="summary-content">
      <h1 class="summary-title">{{ title }}</h1>
    </div>
  </div>
</template>

<style scoped>
.vanta-scene {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 120px;
  overflow: hidden;
  background: #050816;
}

.summary-content {
  position: relative;
  z-index: 1;
  padding: 0 24px;
  text-align: center;
}

.summary-title {
  margin: 0;
  color: #fff;
  font-size: clamp(2.2rem, 6vw, 4.5rem);
  font-weight: 700;
  letter-spacing: 0.12em;
  text-shadow: 0 2px 18px rgba(0, 0, 0, 0.55);
}
</style>
