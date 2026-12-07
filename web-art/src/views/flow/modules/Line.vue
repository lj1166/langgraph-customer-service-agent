<!-- 底部：一步一格，点哪格就回到哪一步 -->
<template>
  <div class="ln"><div class="bt">
      <button v-if="run.st === 'run'" title="停" @click="stop(run)"><ArtSvgIcon icon="ri:pause-fill" /></button>
      <button v-else :disabled="run.st !== 'pause'" title="继续" data-act="go" @click="((D.at = -1), go(run))"><ArtSvgIcon icon="ri:play-fill" /></button>
      <button :disabled="run.st !== 'pause'" title="走一步" data-act="one" @click="((D.at = -1), go(run, { one: true }))"><ArtSvgIcon icon="ri:skip-forward-mini-line" /></button>
      <button title="从头再走" @click="tryRun(run.q)"><ArtSvgIcon icon="ri:restart-line" /></button></div>
    <div ref="box" class="st"><div v-for="(s, i) in run.steps" :key="i" class="s" :class="[node(s.node).kind, { on: i === D.at, keep: run.from && i < run.from.i, late: D.at >= 0 && i > D.at }]" :title="s.why" @click="$emit('pick', i)"><em>{{ i + 1 }}</em><span>{{ node(s.node).name }}</span><i v-if="s.by !== undefined"><ArtSvgIcon icon="ri:user-fill" /></i></div><div v-if="run.st === 'done'" class="s end">走完</div></div>
    <a v-if="D.at >= 0" @click="D.at = -1">回到最新</a></div>
</template>
<script setup lang="ts">
  import { D, node, go, stop, tryRun } from '@/demo/graph.js'
  const p = defineProps<{ run: any }>()
  defineEmits(['pick'])
  const box = ref<HTMLElement>()
  watch(() => p.run.steps.length, () => nextTick(() => box.value?.scrollTo({ left: 99999, behavior: 'smooth' })))
</script>
<style scoped lang="scss">
  .ln { display: flex; gap: 12px; align-items: center; padding: 9px 13px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 18px; box-shadow: 0 14px 40px -20px rgb(20 40 100 / 45%); a { font-size: 12px; color: var(--theme-color); white-space: nowrap; cursor: pointer; } }
  .bt { display: flex; gap: 4px; button { display: grid; place-items: center; width: 32px; height: 32px; font-size: 17px; color: var(--art-gray-800); cursor: pointer; background: var(--art-gray-200); border: 0; border-radius: 10px; &:hover { color: #fff; background: var(--theme-color); } &:disabled { color: var(--art-gray-400); cursor: default; background: var(--art-gray-100); } } }
  .st { display: flex; flex: 1; gap: 5px; min-width: 0; overflow: auto hidden; scrollbar-width: none; }
  .s { --k: #0e9283; display: flex; flex-shrink: 0; gap: 6px; align-items: center; padding: 5px 10px 5px 6px; font-size: 12px; color: var(--art-gray-800); cursor: pointer; background: color-mix(in srgb, var(--k) 11%, var(--default-box-color)); border: 1.5px solid transparent; border-radius: 10px; animation: in 0.3s; transition: 0.2s; &.模型 { --k: #4f7bf7; } &.人 { --k: #d9622b; } em { display: grid; place-items: center; min-width: 18px; height: 18px; font-size: 11px; font-style: normal; color: #fff; background: var(--k); border-radius: 6px; } i { font-size: 11px; color: var(--k); } &:hover { border-color: var(--k); } &.on { color: #fff; background: var(--k); em { background: rgb(255 255 255 / 28%); } } &.keep { opacity: 0.55; } &.late { opacity: 0.35; } &.end { padding: 5px 12px; color: #fff; cursor: default; background: #0e9283; } }
  @keyframes in { from { opacity: 0; transform: translateX(14px); } }
</style>
