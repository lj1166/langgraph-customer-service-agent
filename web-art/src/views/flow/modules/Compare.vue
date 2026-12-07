<!-- 同一句话，线上配置和草稿配置各跑一遍 -->
<template>
  <div class="cp">
    <p class="q">“{{ q }}”</p>
    <div class="two"><div v-for="(c, k) in both" :key="k" class="c" :class="{ nw: k }"><h4>{{ k ? '草稿' : `线上第 ${S.flowVer} 版` }}<span>{{ c.steps.length }} 步</span></h4>
        <div class="ps"><span v-for="(s, i) in c.steps" :key="i" :class="[node(s.node).kind, { df: diff(k, s.node) }]">{{ node(s.node).name }}</span></div>
        <div class="rp"><p v-for="(t, i) in c.state.回应" :key="i">{{ t }}</p></div></div></div>
    <p class="sm">{{ same ? '走的路和回应都一样。' : '标橙的是只有这一边走到的步骤。' }}</p>
  </div>
</template>
<script setup lang="ts">
  import { S } from '@/demo/ui.js'
  import { auto, online, draft, node } from '@/demo/graph.js'
  const p = defineProps<{ q: string; picks: any[]; fault: number }>()
  const both = computed<any[]>(() => [auto(p.q, online(), p.picks, p.fault), auto(p.q, draft, p.picks, p.fault)])
  const cnt = (k: number, n: string) => both.value[k].steps.filter((s: any) => s.node === n).length
  const diff = (k: number, n: string) => cnt(k, n) > cnt(1 - k, n)
  const same = computed(() => JSON.stringify(both.value[0].steps.map((s: any) => s.node)) === JSON.stringify(both.value[1].steps.map((s: any) => s.node)) && JSON.stringify(both.value[0].state.回应) === JSON.stringify(both.value[1].state.回应))
</script>
<style scoped lang="scss">
  .q { margin: 0 0 14px; font-size: 15px; font-weight: 600; color: var(--art-gray-900); } .two { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
  .c { padding: 14px; background: var(--art-gray-100); border: 1.5px solid var(--art-card-border); border-radius: 18px; &.nw { border-color: var(--theme-color); } h4 { display: flex; justify-content: space-between; margin: 0 0 10px; font-size: 14px; color: var(--art-gray-900); span { font-size: 12px; font-weight: 400; color: var(--art-gray-600); } } }
  .ps { display: flex; flex-wrap: wrap; gap: 5px; span { --k: #0e9283; padding: 3px 9px; font-size: 12px; color: var(--art-gray-800); background: color-mix(in srgb, var(--k) 13%, var(--default-box-color)); border-radius: 9px; &.模型 { --k: #4f7bf7; } &.人 { --k: #d9622b; } &.df { color: #fff; background: #d9622b; } } }
  .rp { padding-top: 10px; margin-top: 12px; border-top: 1px dashed var(--art-card-border); p { padding: 8px 11px; margin: 0 0 6px; font-size: 13px; line-height: 1.55; color: var(--art-gray-900); background: var(--default-box-color); border-radius: 12px; } } .sm { margin: 12px 0 0; font-size: 12.5px; color: var(--art-gray-600); }
</style>
