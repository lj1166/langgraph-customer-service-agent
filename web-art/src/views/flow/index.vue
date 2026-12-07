<!-- 工作流画布：有后端就是真流程（六个节点，能断点、单步、回到某一步改了重跑、改配置发布）；离线打开是演示版 -->
<template>
  <LiveFlow v-if="live.on" />
  <DemoFlow v-else-if="live.checked" />
</template>
<script setup lang="ts">
  import { live } from '@/demo/ui.js'
  import LiveFlow from './live/LiveFlow.vue'
  import DemoFlow from './DemoFlow.vue'
  defineOptions({ name: 'Flow' })
</script>
