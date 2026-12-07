<!-- AI 回复：逐字打出来，按 Markdown 显示（加粗、列表、标题、代码、表格、链接） -->
<template><div class="mdx" :class="{ typing: shown.length < text.length }" v-html="html"></div></template>
<script setup lang="ts">
  import { marked } from 'marked'
  import DOMPurify from 'dompurify'
  const props = defineProps<{ text: string; ts?: number }>()
  const shown = ref('')
  // 模型回的是 Markdown；先转成网页再过一遍清洗，防止回复里夹带脚本
  const html = computed(() => DOMPurify.sanitize(marked.parse(shown.value, { breaks: true, gfm: true, async: false }) as string, { ADD_ATTR: ['target'] }))
  let timer = 0
  const run = () => {
    clearInterval(timer)
    if (!props.ts || Date.now() - props.ts > 900) return (shown.value = props.text)
    let i = 0
    timer = window.setInterval(() => {
      i += 2
      shown.value = props.text.slice(0, i)
      if (i >= props.text.length) clearInterval(timer)
    }, 24)
  }
  watch(() => props.text, run, { immediate: true })
  onUnmounted(() => clearInterval(timer))
</script>
<style scoped lang="scss">
  .mdx { line-height: 1.6; word-break: break-word;
    :deep(> :first-child) { margin-top: 0; } :deep(> :last-child) { margin-bottom: 0; }
    :deep(p) { margin: 0 0 6px; }
    :deep(h1), :deep(h2), :deep(h3), :deep(h4) { margin: 8px 0 4px; font-size: 1.05em; font-weight: 600; }
    :deep(ul), :deep(ol) { padding-left: 1.3em; margin: 4px 0 6px; } :deep(li) { margin: 2px 0; }
    :deep(strong) { font-weight: 600; }
    :deep(code) { padding: 1px 5px; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 0.9em; background: rgb(0 0 0 / 6%); border-radius: 5px; }
    :deep(pre) { padding: 8px 10px; margin: 6px 0; overflow-x: auto; background: rgb(0 0 0 / 6%); border-radius: 8px; code { padding: 0; background: none; } }
    :deep(blockquote) { padding-left: 9px; margin: 6px 0; color: inherit; border-left: 3px solid rgb(0 0 0 / 15%); opacity: 0.85; }
    :deep(table) { margin: 6px 0; font-size: 0.92em; border-collapse: collapse; th, td { padding: 3px 7px; border: 1px solid rgb(0 0 0 / 12%); } th { background: rgb(0 0 0 / 4%); } }
    :deep(a) { color: var(--theme-color); text-decoration: underline; }
    :deep(hr) { margin: 8px 0; border: 0; border-top: 1px solid rgb(0 0 0 / 12%); }
    &.typing :deep(> :last-child)::after { display: inline-block; width: 2px; height: 1em; margin-left: 2px; vertical-align: -2px; content: ''; background: currentcolor; animation: bl 0.7s steps(2) infinite; }
  }
  @keyframes bl { 50% { opacity: 0; } }
</style>
