<!-- 监控页页头：标题、说明、含示例数据开关、时间范围 -->
<template>
  <div class="top"><div><h2>{{ title }}</h2><p>{{ live.on ? `真实对话 ${opt.log.length} 轮（所有窗口合起来，后端重启也在）${opt.sample ? '，叠加了虚构的示例数据' : ''}。${note || ''}` : '样例数据为虚构，双窗演示里发生的对话会实时加进来。' + (note || '') }}</p></div>
    <div class="tr"><label v-if="live.on" class="sw"><ElSwitch v-model="opt.sample" size="small" data-act="sample" />含示例数据</label><ElSegmented v-if="range !== undefined" :model-value="range" :options="['今天', '近 7 天']" @update:model-value="$emit('update:range', $event)" /></div></div>
</template>
<script setup lang="ts">
  import { live } from '@/demo/ui.js'
  import { opt } from '@/demo/stats'
  defineProps<{ title: string; note?: string; range?: string }>()
  defineEmits(['update:range'])
</script>
<style scoped lang="scss">
  @use './m.scss';
</style>
