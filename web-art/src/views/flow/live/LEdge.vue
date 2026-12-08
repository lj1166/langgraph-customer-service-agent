<!-- 真流程画布的连线：曲线、直角，或从上面 / 下面 / 左边绕过去 -->
<template>
  <g class="ge" :class="[data.st, { dim: data.dim }]">
    <path class="bd" :d="p.d" :style="{ strokeWidth: data.w || undefined }" :marker-end="`url(#ar-${data.st || 'n'})`" />
    <template v-if="data.st === 'hot'"><circle v-for="i in 3" :key="i" r="4.5" class="dot"><animateMotion dur="0.9s" :begin="`${i * 0.3 - 0.9}s`" :path="p.d" repeatCount="indefinite" /></circle></template>
  </g>
  <EdgeLabelRenderer v-if="data.t || (data.no && data.no.length)"><div class="el" :class="[data.st, { dim: data.dim }]" :style="{ transform: `translate(-50%,-50%) translate(${p.x}px,${p.y}px)` }" :title="data.no && data.no.length ? `第 ${data.no.join('、')} 步走这条线` : ''"><i v-for="k in data.no || []" :key="k" :class="{ on: k === data.cur }">{{ k }}</i>{{ data.t }}</div></EdgeLabelRenderer>
</template>
<script setup lang="ts">
  import { EdgeLabelRenderer, getBezierPath, getSmoothStepPath } from '@vue-flow/core'
  defineOptions({ inheritAttrs: false })
  const q: any = defineProps(['id', 'sourceX', 'sourceY', 'targetX', 'targetY', 'sourcePosition', 'targetPosition', 'data'])
  const p = computed(() => {
    const a = { sourceX: q.sourceX, sourceY: q.sourceY, targetX: q.targetX, targetY: q.targetY, sourcePosition: q.sourcePosition, targetPosition: q.targetPosition }
    const { sourceX: x1, sourceY: y1, targetX: x2, targetY: y2 } = a
    const [how, v] = (q.data.style || '').split(':'), b = Number(v), r = 14
    if (how === 'over' || how === 'under') { // 竖着出去，横着走，再竖着进来
      const s = x2 > x1 ? 1 : -1, u = how === 'over' ? 1 : -1, e = y2 + (how === 'over' ? -3 : 3)
      return { d: `M${x1} ${y1} V${b + u * r} Q${x1} ${b} ${x1 + s * r} ${b} H${x2 - s * r} Q${x2} ${b} ${x2} ${b + u * r} V${e}`, x: (x1 + x2) / 2, y: b }
    }
    if (how === 'left') { // 从左边绕
      const s = y2 > y1 ? 1 : -1
      return { d: `M${x1} ${y1} H${b + r} Q${b} ${y1} ${b} ${y1 + s * r} V${y2 - s * r} Q${b} ${y2} ${b + r} ${y2} H${x2 - 3}`, x: b, y: (y1 + y2) / 2 }
    }
    const [d, x, y] = how === 'step' ? getSmoothStepPath(a) : getBezierPath(a)
    return { d, x, y }
  })
</script>
<style scoped lang="scss">
  .bd { fill: none; stroke: var(--ge, #c3cbdc); stroke-width: 1.6; transition: stroke 0.3s, stroke-width 0.3s, opacity 0.3s; }
  .done .bd { stroke: #6f8ff5; stroke-width: 2.6; } .hot .bd { stroke: #4f7bf7; stroke-width: 3.2; }
  .dim .bd { opacity: 0.5; } .dot { fill: #4f7bf7; filter: drop-shadow(0 0 5px #4f7bf7); }
  .el { position: absolute; z-index: 6; padding: 1px 8px; font-size: 12px; color: var(--art-gray-700); white-space: nowrap; pointer-events: none; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 9px; transition: 0.3s; &.done, &.hot { font-weight: 600; color: #fff; background: #4f7bf7; border-color: #4f7bf7; } &.dim { opacity: 0.6; }
    display: flex; gap: 3px; align-items: center;
    i { display: grid; place-items: center; min-width: 17px; height: 17px; padding: 0 4px; margin-left: -4px; font-size: 11px; font-style: normal; font-weight: 700; color: #4f7bf7; background: #fff; border-radius: 9px; &.on { color: #fff; background: #e0702f; } } }
</style>
