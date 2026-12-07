<template><div ref="el" class="ec"></div></template>
<script setup lang="ts">
  import { echarts } from '@/plugins/echarts'
  import { useSettingStore } from '@/store/modules/setting'
  const props = defineProps<{ option: (dark: boolean) => any }>()
  const emit = defineEmits(['pick'])
  const el = ref<HTMLElement>()
  const { isDark } = storeToRefs(useSettingStore())
  let ch: any
  const draw = () => ch?.setOption(props.option(isDark.value))
  onMounted(() => { ch = echarts.init(el.value!); ch.on('click', (p: any) => emit('pick', p)); watchEffect(draw) })
  useResizeObserver(el, () => ch?.resize())
  onUnmounted(() => ch?.dispose())
</script>
<style scoped>.ec { width: 100%; height: 100%; }</style>
