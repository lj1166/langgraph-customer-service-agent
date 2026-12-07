<!-- 单独的顾客窗口，和客服窗口同步 -->
<template><div class="co"><div class="wrap"><Phone @handoff="relayOk" /></div></div></template>
<script setup lang="ts">
  import { relayOk } from '@/demo/ui.js'
  import Phone from './modules/Phone.vue'
  defineOptions({ name: 'CustomerOnly' })
</script>
<style scoped>
  .co { display: grid; place-items: center; height: 100vh; background: radial-gradient(circle at 20% 15%, #dfe9ff, transparent 45%), radial-gradient(circle at 85% 80%, #d8f5ef, transparent 45%), #f5f8ff; }
  .wrap { width: 390px; height: min(820px, 96vh); }
</style>
