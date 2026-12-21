<script setup>
import { useRoute } from 'vue-router';
import system from '../../components/system.vue';
import { worldData } from '../../data/其余文件/data';

const route = useRoute();
</script>
<template>
  <system v-if="route.name === 'world'" :data="worldData" />
</template>
