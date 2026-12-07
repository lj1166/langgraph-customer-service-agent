<!-- 系统 logo（自绘） -->
<template>
  <div class="flex-cc"><svg :style="{ width: `${size}px`, height: `${size}px` }" viewBox="0 0 48 48"><defs><linearGradient id="lg1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7f9dff" /><stop offset="1" stop-color="#2f55d4" /></linearGradient></defs><path d="M10 6h28a7 7 0 0 1 7 7v17a7 7 0 0 1-7 7H24l-9 7v-7h-5a7 7 0 0 1-7-7V13a7 7 0 0 1 7-7z" fill="url(#lg1)" /><path d="M24 12l2.6 6.9L33.5 21.5l-6.9 2.6L24 31l-2.6-6.9-6.9-2.6 6.9-2.6z" fill="#fff" /></svg></div>
</template>
<script setup lang="ts">
  defineOptions({ name: 'ArtLogo' })
  withDefaults(defineProps<{ size?: number | string }>(), { size: 34 })
</script>
