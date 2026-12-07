<!-- 步骤图点开放大：左右键或按钮翻步 -->
<template>
  <ElDialog :model-value="at !== null" width="760" :title="steps && at !== null ? `第 ${at + 1} 步，共 ${steps.length} 步` : ''" append-to-body class="stv" @close="$emit('update:at', null)">
    <div v-if="s" class="bx" data-act="viewer">
      <img v-if="s.img" :src="s.img" />
      <Shot v-else-if="s.s" :s="s.s" :b="s.b" big style="width: 100%" />
      <div v-else class="none">这一步没配图</div>
      <button v-if="at! > 0" class="nv l" title="上一步" @click="$emit('update:at', at! - 1)"><ArtSvgIcon icon="ri:arrow-left-s-line" /></button>
      <button v-if="at! < steps.length - 1" class="nv r" title="下一步" @click="$emit('update:at', at! + 1)"><ArtSvgIcon icon="ri:arrow-right-s-line" /></button>
    </div>
    <p v-if="s && s.t" class="tx">{{ s.t }}</p>
  </ElDialog>
</template>
<script setup lang="ts">
  import Shot from './Shot.vue'
  const props = defineProps<{ steps: any[]; at: number | null }>()
  const emit = defineEmits(['update:at'])
  const s = computed(() => (props.at === null || !props.steps ? null : props.steps[props.at]))
  const key = (e: KeyboardEvent) => {
    if (props.at === null) return
    if (e.key === 'ArrowLeft' && props.at > 0) emit('update:at', props.at - 1)
    if (e.key === 'ArrowRight' && props.at < props.steps.length - 1) emit('update:at', props.at + 1)
  }
  onMounted(() => window.addEventListener('keydown', key))
  onUnmounted(() => window.removeEventListener('keydown', key))
</script>
<style scoped lang="scss">
  .bx { position: relative; display: grid; place-items: center; min-height: 300px; overflow: hidden; background: #f3f6fc; border-radius: 12px;
    img { display: block; max-width: 100%; max-height: 66vh; }
    .sh { width: 100%; aspect-ratio: 16 / 10; }
    .none { color: var(--art-gray-500); }
    .nv { position: absolute; top: 50%; display: grid; place-items: center; width: 38px; height: 38px; font-size: 24px; color: #fff; cursor: pointer; background: rgb(20 30 60 / 45%); border: 0; border-radius: 50%; transform: translateY(-50%); &:hover { background: rgb(20 30 60 / 70%); } &.l { left: 10px; } &.r { right: 10px; } }
  }
  .tx { margin: 12px 2px 0; font-size: 14px; line-height: 1.7; color: var(--art-gray-800); }
</style>
