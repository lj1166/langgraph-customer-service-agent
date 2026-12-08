<!-- 原文预览：PDF 用浏览器自带的阅读器打开原文件；Word 转成网页；Markdown 渲染；TXT 原样 -->
<template>
  <ElCard v-loading="!v" shadow="never" class="min-h-60" body-class="!p-0">
    <template v-if="v">
      <iframe v-if="v.kind === 'pdf'" :src="v.url" class="block h-[72vh] w-full border-0" title="PDF 预览"></iframe>
      <ElScrollbar v-else max-height="72vh"><div class="dp" :class="{ txt: v.kind === 'txt' }" v-html="html"></div></ElScrollbar>
    </template>
  </ElCard>
</template>
<script setup lang="ts">
  import { marked } from 'marked'
  import DOMPurify from 'dompurify'
  import * as L from '@/demo/live.js'
  import * as K from '@/demo/kb.js'
  import { ElMessage } from 'element-plus'
  const p = defineProps<{ id: string }>()
  const v = ref<any>(null)
  const esc = (t: string) => t.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c] as string)
  const html = computed(() => {
    const x = v.value
    if (!x) return ''
    if (x.kind === 'html') return DOMPurify.sanitize(x.html)
    if (x.kind === 'md') return DOMPurify.sanitize(marked.parse(x.text, { gfm: true, breaks: true, async: false }) as string)
    return esc(x.text || '')
  })
  watch(() => p.id, async () => { v.value = null; try { v.value = await L.docPreview(p.id) } catch (e: any) { ElMessage.error(K.why(e)) } }, { immediate: true })
</script>
<style scoped lang="scss">
  /* 只给文档正文排版：标题、段落、表格 */
  .dp { max-width: 820px; padding: 24px 32px; margin: 0 auto; font-size: 14px; line-height: 1.8; color: var(--art-gray-800);
    &.txt { white-space: pre-wrap; }
    :deep(h1), :deep(h2), :deep(h3), :deep(h4), :deep(h5) { margin: 1.2em 0 0.5em; color: var(--art-gray-900); }
    :deep(h1) { font-size: 20px; } :deep(h2) { font-size: 18px; } :deep(h3) { font-size: 16px; }
    :deep(p) { margin: 0.6em 0; }
    :deep(table) { width: 100%; margin: 0.8em 0; border-collapse: collapse; td, th { padding: 6px 10px; border: 1px solid var(--art-card-border); } } }
</style>
