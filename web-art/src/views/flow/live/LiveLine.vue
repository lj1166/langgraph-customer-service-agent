<!-- 底部：一步一格，点哪格就回到哪一步看 -->
<template>
  <ElCard class="ln" shadow="always">
    <ElButtonGroup>
      <ElButton :disabled="run.st !== 'pause'" title="继续" data-act="go" @click="go(run)"><ArtSvgIcon icon="ri:play-fill" /></ElButton>
      <ElButton :disabled="run.st !== 'pause'" title="走一步" data-act="one" @click="go(run, { one: true })"><ArtSvgIcon icon="ri:skip-forward-mini-line" /></ElButton>
      <ElButton title="从头再走" :disabled="run.st === 'run'" @click="tryRun(run.q)"><ArtSvgIcon icon="ri:restart-line" /></ElButton>
    </ElButtonGroup>
    <div ref="box" class="st">
      <ElButton v-for="(s, i) in run.items" :key="i" class="s" :class="[node(s.node).kind, { on: i === L.at, edit: s.node === 'edit', keep: run.from && i < run.from.i, late: L.at >= 0 && i > L.at }]" size="small" :color="kc(s)" :plain="i !== L.at" :title="s.steps.map((x: any) => x.d).join('\n')" :data-step="i" @click="$emit('pick', i)"><ElTag class="no" size="small" effect="dark" round :color="kc(s)">{{ i + 1 }}</ElTag>{{ node(s.node).name }}</ElButton>
      <ElTag v-if="run.st === 'pause'" class="s nx" type="danger">停在「{{ node(run.next[0]).name }}」前</ElTag>
      <ElTag v-else-if="run.st === 'wait'" class="s nx" type="warning">等顾客确认</ElTag>
      <ElTag v-else-if="run.st === 'done'" class="s end" type="info" effect="dark">结束</ElTag>
    </div>
    <ElLink v-if="L.at >= 0" type="primary" :underline="false" @click="L.at = -1">回到最新</ElLink>
  </ElCard>
</template>
<script setup lang="ts">
  import { L, node, go, tryRun } from '@/demo/livedbg.js'
  const p = defineProps<{ run: any }>()
  defineEmits(['pick'])
  const KC: Record<string, string> = { 模型: '#4f7bf7', 人: '#e0702f', 代码: '#12a594' }
  const kc = (s: any) => (s.node === 'edit' ? '#7c5ce0' : KC[node(s.node).kind] || KC.代码)
  const box = ref<HTMLElement>()
  watch(() => p.run.items.length, () => nextTick(() => box.value?.scrollTo({ left: 99999, behavior: 'smooth' })))
</script>
<style scoped lang="scss">
  .ln { border-radius: 18px; :deep(.el-card__body) { display: flex; gap: 12px; align-items: center; padding: 8px 12px; } }
  .st { display: flex; flex: 1; gap: 5px; align-items: center; min-width: 0; overflow: auto hidden; scrollbar-width: none; }
  .s { flex-shrink: 0; margin: 0 !important; &.keep { opacity: 0.65; } &.late { opacity: 0.35; } .no { margin-right: 6px; } }
</style>
