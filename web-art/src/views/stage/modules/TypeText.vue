<template><span>{{ shown }}<i v-if="shown.length < text.length" class="caret"></i></span></template>
<script setup lang="ts">
  const props = defineProps<{ text: string; ts?: number }>()
  const shown = ref('')
  let timer = 0
  const run = () => {
    clearInterval(timer)
    if (!props.ts || Date.now() - props.ts > 900) return (shown.value = props.text)
    let i = 0
    timer = window.setInterval(() => {
      i += 2
      shown.value = props.text.slice(0, i)
      if (i >= props.text.length) clearInterval(timer)
    }, 24)
  }
  watch(() => props.text, run, { immediate: true })
  onUnmounted(() => clearInterval(timer))
</script>
<style scoped>
  .caret { display: inline-block; width: 2px; height: 1em; margin-left: 2px; vertical-align: -2px; background: currentcolor; animation: bl 0.7s steps(2) infinite; }
  @keyframes bl { 50% { opacity: 0; } }
</style>
