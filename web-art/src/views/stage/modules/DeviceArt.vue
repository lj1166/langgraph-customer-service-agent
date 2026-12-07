<!-- 商品示意图（自绘） -->
<template>
  <svg viewBox="0 0 96 64" class="dev">
    <defs><linearGradient :id="gid" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" /><stop offset="1" stop-color="#d9e3f8" /></linearGradient></defs>
    <template v-if="kind === '套装'">
      <g v-for="(p, i) in [[26, 40, 15], [52, 34, 19], [76, 43, 12]]" :key="i">
        <ellipse :cx="p[0]" :cy="p[1] + p[2] * 0.62" :rx="p[2]" :ry="p[2] * 0.26" fill="#00000014" />
        <rect :x="p[0] - p[2] * 0.8" :y="p[1] - p[2] * 0.6" :width="p[2] * 1.6" :height="p[2] * 1.2" :rx="p[2] * 0.42" :fill="`url(#${gid})`" stroke="#b9c8ea" />
        <circle :cx="p[0]" :cy="p[1] + p[2] * 0.2" r="1.7" fill="#4F7BF7" />
      </g>
      <path d="M36 18q16-12 32 0M42 23q10-7 20 0" fill="none" stroke="#4F7BF7" stroke-width="2" stroke-linecap="round" opacity=".55" />
    </template>
    <template v-else>
      <path d="M26 38V12M42 38V8M58 38V8M72 38V12" stroke="#b9c8ea" stroke-width="3.4" stroke-linecap="round" />
      <ellipse cx="49" cy="56" rx="38" ry="4" fill="#00000014" />
      <path d="M16 38h66l6 13q1 4-4 4H14q-5 0-4-4z" :fill="`url(#${gid})`" stroke="#b9c8ea" />
      <circle v-for="x in [40, 47, 54]" :key="x" :cx="x" cy="47" r="1.7" fill="#12A594" />
    </template>
  </svg>
</template>
<script setup lang="ts">
  defineProps<{ kind: string }>()
  const gid = 'g' + Math.random().toString(36).slice(2, 8)
</script>
<style scoped>.dev { width: 100%; height: 100%; }</style>
