<!-- 需求卡（真后端）：AI 归类、按原始资料拟稿；用原话重问一遍看改前改后；人点发布才进知识库 -->
<template>
  <div class="cd need">
    <div class="nh"><ElTag :color="col" effect="dark" style="border: 0">{{ n.kind }}</ElTag><span>{{ n.cnt }} 次提到 · {{ n.at.slice(5) }} 起</span><a v-if="n.st == '待看'" class="sk" data-act="skip" @click="skip">不处理</a></div>
    <h3>{{ n.t }}</h3>
    <div class="qs"><p v-for="q in n.words.slice(0, 4)" :key="q"><ArtSvgIcon icon="ri:double-quotes-l" />{{ q }}</p><small v-if="n.words.length > 4">还有 {{ n.words.length - 4 }} 种说法</small></div>
    <div v-if="n.busy" class="lb no"><ArtSvgIcon icon="ri:loader-4-line" class="spin" /> AI 正在归类、去原始资料里找依据……</div>
    <template v-else-if="n.draft">
      <div class="lb">AI 照{{ n.draft.src }}原文拟的一条，<b>只用原文，没加东西</b></div>
      <div class="df"><b>{{ n.draft.t }}</b><p>{{ n.draft.a }}</p><small>出处：{{ n.by }}</small></div>
      <div v-if="n.rt" class="cmp"><div class="lb">用顾客原话重问一遍</div><div v-for="x in n.rt" :key="x.q" class="cr"><div class="q">{{ x.q }}</div><div class="ba"><div class="bf"><small>改之前</small>{{ cut(x.b) }}</div><ArtSvgIcon icon="ri:arrow-right-line" /><div class="af"><small>改之后</small>{{ cut(x.a) }}</div></div></div></div>
    </template>
    <div v-else class="lb no">{{ n.now }}。{{ n.kind == '听懂了办不了' ? '这需要加功能，交给管理员决定。' : n.kind == '有资料没答好' ? '需要人看看资料哪里不对。' : '原始资料里也没找到依据，AI 不替你编。' }}</div>
    <div class="nf">
      <template v-if="n.st == '待看' && n.draft">
        <ElButton v-if="!n.rt" size="large" :loading="busy" data-act="retest" @click="retest"><ArtSvgIcon v-if="!busy" icon="ri:refresh-line" class="mr-1" />{{ busy ? '正在沙盒里重问……' : '用原话重问一遍' }}</ElButton>
        <ElButton v-else type="primary" size="large" data-act="publish" @click="publish"><ArtSvgIcon icon="ri:check-line" class="mr-1" />发布，顾客马上能问到</ElButton>
      </template>
      <ElButton v-else-if="n.st == '待看' && n.kind != '听懂了办不了'" size="large" data-act="write" @click="write"><ArtSvgIcon icon="ri:edit-line" class="mr-1" />自己写一条资料</ElButton>
      <span v-else-if="n.st == '已发布'" class="ok"><ArtSvgIcon icon="ri:checkbox-circle-fill" />已补进知识库，再问就能答</span>
      <span v-else-if="n.st == '不处理'" class="ok no">已标为不处理</span>
    </div>
  </div>
</template>
<script setup lang="ts">
  import { ElMessage } from 'element-plus'
  import { needRetest, needPublish, needSkip } from '@/demo/live.js'
  const props = defineProps<{ n: any; col: string }>()
  const emit = defineEmits(['changed'])
  const router = useRouter()
  const busy = ref(false)
  const cut = (t: string) => (t.length > 90 ? t.slice(0, 90) + '……' : t)
  async function retest() {
    busy.value = true
    try { props.n.rt = await needRetest(props.n.id) } catch (e: any) { ElMessage.error('没跑成：' + e.message) } finally { busy.value = false }
  }
  async function publish() {
    try { await needPublish(props.n.id); ElMessage.success('已补进知识库，顾客再问就能答上'); emit('changed') } catch (e: any) { ElMessage.error(e.message) }
  }
  async function skip() { await needSkip(props.n.id); emit('changed') }
  const write = () => router.push({ path: '/kb', query: { ask: props.n.words[0] } })
</script>
<style scoped lang="scss">
  .cd { min-width: 0; padding: 18px 20px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 20px; }
  .need { display: flex; flex-direction: column; max-height: 478px; overflow: hidden auto; scrollbar-width: thin;
    .nh { display: flex; gap: 10px; align-items: center; font-size: 12.5px; color: var(--art-gray-600); .sk { margin-left: auto; color: var(--art-gray-500); cursor: pointer; &:hover { color: var(--theme-color); } } }
    h3 { margin: 10px 0 8px; font-size: 20px; color: var(--art-gray-900); }
    .qs { p { display: flex; gap: 6px; align-items: center; padding: 7px 12px; margin: 0 0 6px; font-size: 13px; color: var(--art-gray-800); background: var(--art-gray-100); border-radius: 11px; .art-svg-icon { flex-shrink: 0; color: var(--theme-color); } } small { font-size: 12px; color: var(--art-gray-500); } }
    .lb { margin: 8px 0; font-size: 12.5px; color: var(--art-gray-600); b { color: #0b6f63; } &.no { padding: 12px; line-height: 1.7; background: var(--art-gray-100); border-radius: 12px; } }
    .df { padding: 10px 12px; background: color-mix(in srgb, #12a594 9%, var(--default-box-color)); border: 1px solid color-mix(in srgb, #12a594 30%, transparent); border-radius: 12px; b { font-size: 14px; color: var(--art-gray-900); } p { margin: 4px 0; font-size: 13px; line-height: 1.65; color: var(--art-gray-800); } small { font-size: 11.5px; color: var(--art-gray-500); } }
    .cr { margin-bottom: 10px; .q { margin-bottom: 4px; font-size: 12px; color: var(--art-gray-600); } }
    .ba { display: grid; grid-template-columns: 1fr 18px 1.3fr; gap: 6px; align-items: center; color: var(--art-gray-600); > div { padding: 8px 11px; font-size: 12.5px; line-height: 1.5; border-radius: 11px; small { display: block; opacity: 0.75; } } .bf { color: #9a3412; background: #ffece0; } .af { color: #0b6f63; background: #dcf5f0; } }
    .nf { padding-top: 10px; margin-top: auto; .el-button { width: 100%; } .ok { display: flex; gap: 6px; align-items: center; justify-content: center; padding: 10px; font-size: 14px; color: #0b6f63; background: #dcf5f0; border-radius: 12px; &.no { color: var(--art-gray-600); background: var(--art-gray-100); } } }
  }
  .spin { animation: sp 1s linear infinite; } @keyframes sp { to { transform: rotate(360deg); } }
</style>
