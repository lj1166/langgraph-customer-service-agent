<!-- 底部：一步一格，点哪格就回到哪一步看 -->
<template>
  <div class="ln"><div class="bt">
      <button :disabled="run.st !== 'pause'" title="继续" data-act="go" @click="go(run)"><ArtSvgIcon icon="ri:play-fill" /></button>
      <button :disabled="run.st !== 'pause'" title="走一步" data-act="one" @click="go(run, { one: true })"><ArtSvgIcon icon="ri:skip-forward-mini-line" /></button>
      <button title="从头再走" :disabled="run.st === 'run'" @click="tryRun(run.q)"><ArtSvgIcon icon="ri:restart-line" /></button></div>
    <div ref="box" class="st"><div v-for="(s, i) in run.items" :key="i" class="s" :class="[node(s.node).kind, { on: i === L.at, edit: s.node === 'edit', keep: run.from && i < run.from.i, late: L.at >= 0 && i > L.at }]" :title="s.steps.map((x: any) => x.d).join('\n')" :data-step="i" @click="$emit('pick', i)"><em>{{ i + 1 }}</em><span>{{ node(s.node).name }}</span></div><div v-if="run.st === 'pause'" class="s nx">停在「{{ node(run.next[0]).name }}」前</div><div v-else-if="run.st === 'wait'" class="s nx">等顾客确认</div><div v-else-if="run.st === 'done'" class="s end">结束</div></div>
    <a v-if="L.at >= 0" @click="L.at = -1">回到最新</a></div>
</template>
<script setup lang="ts">
  import { L, node, go, tryRun } from '@/demo/livedbg.js'
  const p = defineProps<{ run: any }>()
  defineEmits(['pick'])
  const box = ref<HTMLElement>()
  watch(() => p.run.items.length, () => nextTick(() => box.value?.scrollTo({ left: 99999, behavior: 'smooth' })))
</script>
<style scoped lang="scss">
  .ln { display: flex; gap: 12px; align-items: center; padding: 9px 13px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 18px; box-shadow: 0 14px 40px -20px rgb(20 40 100 / 45%); a { font-size: 12px; color: var(--theme-color); white-space: nowrap; cursor: pointer; } }
  .bt { display: flex; gap: 4px; button { display: grid; place-items: center; width: 32px; height: 32px; font-size: 17px; color: var(--art-gray-800); cursor: pointer; background: var(--art-gray-200); border: 0; border-radius: 10px; &:hover:not(:disabled) { color: #fff; background: var(--theme-color); } &:disabled { color: var(--art-gray-400); cursor: default; background: var(--art-gray-100); } } }
  .st { display: flex; flex: 1; gap: 5px; min-width: 0; overflow: auto hidden; scrollbar-width: none; }
  .s { --k: #0e9283; display: flex; flex-shrink: 0; gap: 6px; align-items: center; padding: 5px 10px 5px 6px; font-size: 12px; color: var(--art-gray-800); cursor: pointer; background: color-mix(in srgb, var(--k) 11%, var(--default-box-color)); border: 1.5px solid transparent; border-radius: 10px; animation: in 0.3s; transition: 0.2s;
    &.模型 { --k: #4f7bf7; } &.人 { --k: #d9622b; } &.edit { --k: #7c5ce0; } em { display: grid; place-items: center; width: 18px; height: 18px; font-size: 11px; font-style: normal; color: #fff; background: var(--k); border-radius: 6px; }
    &.on { border-color: var(--k); box-shadow: 0 0 0 3px color-mix(in srgb, var(--k) 20%, transparent); } &.keep { opacity: 0.65; } &.late { opacity: 0.35; } &.nx { color: #c62a2f; cursor: default; background: rgb(229 72 77 / 10%); } &.end { color: #fff; cursor: default; background: #8a94ad; } }
  @keyframes in { from { opacity: 0; transform: translateX(14px); } }
</style>
