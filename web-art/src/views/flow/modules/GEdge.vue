<!-- 连线：走过的加粗，正在走的有光点流过去 -->
<template>
  <g class="ge" :class="[data.st, data.style, { dim: data.dim }]">
    <path class="bd" :d="p.d" :style="{ strokeWidth: data.w || undefined }" :marker-end="`url(#ar-${data.st || 'n'})`" />
    <template v-if="data.st === 'hot'"><circle v-for="i in 3" :key="i" r="4.5" class="dot"><animateMotion dur="0.9s" :begin="`${i * 0.3 - 0.9}s`" :path="p.d" repeatCount="indefinite" /></circle></template>
  </g>
  <EdgeLabelRenderer v-if="data.t"><div class="el" :class="[data.st, { dim: data.dim }]" :style="{ transform: `translate(-50%,-50%) translate(${p.x}px,${p.y}px)` }">{{ data.t }}</div></EdgeLabelRenderer>
</template>
<script setup lang="ts">
  import { EdgeLabelRenderer, getBezierPath, getSmoothStepPath } from '@vue-flow/core'
  defineOptions({ inheritAttrs: false })
  const q: any = defineProps(['id', 'sourceX', 'sourceY', 'targetX', 'targetY', 'sourcePosition', 'targetPosition', 'data'])
  const p = computed(() => {
    const a = { sourceX: q.sourceX, sourceY: q.sourceY, targetX: q.targetX, targetY: q.targetY, sourcePosition: q.sourcePosition, targetPosition: q.targetPosition }
    const { sourceX: x1, sourceY: y1, targetX: x2, targetY: y2 } = a
    if (q.data.style === 'loop') { const b = 645; return { d: `M${x1} ${y1} V${b - 16} Q${x1} ${b} ${x1 - 16} ${b} H${x2 + 16} Q${x2} ${b} ${x2} ${b - 16} V${y2 + 3}`, x: 1060, y: b } }
    if (q.data.style === 'far') { const b = 182, m = x2 - 26; return { d: `M${x1} ${y1} V${b + 14} Q${x1} ${b} ${x1 + 14} ${b} H${m - 14} Q${m} ${b} ${m} ${b + 14} V${y2 - 18} Q${m} ${y2} ${m + 14} ${y2} H${x2 - 2}`, x: x1 + 48, y: b } }
    if (q.id === 'understand>dispatch') { const m = x1 - 34; return { d: `M${x1} ${y1} Q${m} ${y1} ${m} ${y1 + 34} V${y2 - 34} Q${m} ${y2} ${x2 - 3} ${y2}`, x: m, y: (y1 + y2) / 2 } }
    if (q.id === 'check>collect') { const m = x2 - 12; return { d: `M${x1} ${y1} H${m - 22} Q${m} ${y1} ${m} ${y1 + 22} V${y2 - 12} Q${m} ${y2} ${x2 - 2} ${y2}`, x: x1, y: y1 } }
    if (q.id === 'answer>collect') { const m = x2 - 12, b = 150; return { d: `M${x1} ${y1} V${b - 10} Q${x1} ${b} ${x1 + 14} ${b} H${m - 60} Q${m} ${b} ${m} ${b + 40} V${y2 - 12} Q${m} ${y2} ${x2 - 2} ${y2}`, x: x1 + 90, y: b } }
    if (q.id === 'verify>submit') return { d: `M${x1} ${y1} C${x1} ${y1 - 42} ${x2} ${y2 - 42} ${x2} ${y2 - 3}`, x: (x1 + x2) / 2, y: y1 - 32 }
    if (q.id === 'human>ask') { const b = 618; return { d: `M${x1} ${y1} V${b - 14} Q${x1} ${b} ${x1 - 14} ${b} H${x2 + 14} Q${x2} ${b} ${x2} ${b - 14} V${y2 + 3}`, x: x2 + 66, y: b } }
    if (q.id === 'fallback>card') { const b = 450; return { d: `M${x1} ${y1} V${b - 10} Q${x1} ${b} ${x1 - 12} ${b} H${x2 + 34} Q${x2 + 22} ${b} ${x2 + 22} ${b + 14} V${y2 - 2}`, x: x1, y: b } }
    const [d, x, y] = q.data.style === 'step' ? getSmoothStepPath(a) : getBezierPath(a)
    return { d, x, y }
  })
</script>
<style scoped lang="scss">
  .bd { fill: none; stroke: var(--ge, #c3cbdc); stroke-width: 1.6; transition: stroke 0.3s, stroke-width 0.3s, opacity 0.3s; }
  .skip .bd { stroke-dasharray: 5 5; }
  .done .bd { stroke: #6f8ff5; stroke-width: 2.6; } .hot .bd { stroke: #4f7bf7; stroke-width: 3.2; }
  .dim .bd { opacity: 0.5; } .dot { fill: #4f7bf7; filter: drop-shadow(0 0 5px #4f7bf7); }
  .el { position: absolute; z-index: 6; padding: 1px 8px; font-size: 12px; color: var(--art-gray-700); white-space: nowrap; pointer-events: none; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 9px; transition: 0.3s; &.done, &.hot { font-weight: 600; color: #fff; background: #4f7bf7; border-color: #4f7bf7; } &.dim { opacity: 0.6; } }
</style>
