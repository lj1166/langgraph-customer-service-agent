<!-- 需求卡（真后端）：AI 归类、按原始资料拟稿；用原话重问一遍看改前改后；人点发布才进知识库 -->
<template>
  <ElCard shadow="never" class="h-full" :body-style="{ maxHeight: '478px', overflow: 'auto' }">
    <template #header><div class="flex items-center gap-2.5"><ElTag :color="col" effect="dark" class="border-0">{{ n.kind }}</ElTag><span class="text-xs text-g-600">{{ n.cnt }} 次提到 · {{ n.at.slice(5) }} 起</span><ElLink v-if="n.st == '待看'" class="ml-auto" :underline="false" data-act="skip" @click="skip">不处理</ElLink></div></template>
    <h3 class="mb-2 mt-0 text-lg text-g-900">{{ n.t }}</h3>
    <ElAlert v-for="q in n.words.slice(0, 4)" :key="q" type="info" :closable="false" :title="q" class="mb-1.5" />
    <div v-if="n.words.length > 4" class="mb-1.5 text-xs text-g-500">还有 {{ n.words.length - 4 }} 种说法</div>
    <ElAlert v-if="n.busy" type="info" :closable="false" title="AI 正在归类、去原始资料里找依据……" class="mt-2" />
    <template v-else-if="n.draft">
      <div class="my-2 text-xs text-g-600">AI 照{{ n.draft.src }}原文拟的一条，<b>只用原文，没加东西</b></div>
      <ElCard shadow="never"><div class="font-medium text-g-900">{{ n.draft.t }}</div><p class="my-1 text-sm">{{ n.draft.a }}</p><div class="text-xs text-g-500">出处：{{ n.by }}</div></ElCard>
      <div v-if="n.rt" class="mt-2"><div class="mb-2 text-xs text-g-600">用顾客原话重问一遍</div><div v-for="x in n.rt" :key="x.q" class="mb-2.5"><div class="mb-1 text-xs text-g-600">{{ x.q }}</div><ElRow :gutter="8"><ElCol :span="12"><ElAlert type="warning" :closable="false" title="改之前" :description="cut(x.b)" /></ElCol><ElCol :span="12"><ElAlert type="success" :closable="false" title="改之后" :description="cut(x.a)" /></ElCol></ElRow></div></div>
    </template>
    <ElAlert v-else type="info" :closable="false" class="mt-2" :title="`${n.now}。${n.kind == '听懂了办不了' ? '这需要加功能，交给管理员决定。' : n.kind == '有资料没答好' ? '需要人看看资料哪里不对。' : '原始资料里也没找到依据，AI 不替你编。'}`" />
    <div class="pt-2.5">
      <template v-if="n.st == '待看' && n.draft">
        <ElButton v-if="!n.rt" size="large" class="w-full" :loading="busy" data-act="retest" @click="retest"><ArtSvgIcon v-if="!busy" icon="ri:refresh-line" class="mr-1" />{{ busy ? '正在沙盒里重问……' : '用原话重问一遍' }}</ElButton>
        <ElButton v-else type="primary" size="large" class="w-full" data-act="publish" @click="publish"><ArtSvgIcon icon="ri:check-line" class="mr-1" />发布，顾客马上能问到</ElButton>
      </template>
      <ElButton v-else-if="n.st == '待看' && n.kind != '听懂了办不了'" size="large" class="w-full" data-act="write" @click="write"><ArtSvgIcon icon="ri:edit-line" class="mr-1" />自己写一条资料</ElButton>
      <ElAlert v-else-if="n.st == '已发布'" type="success" :closable="false" show-icon title="已补进知识库，再问就能答" />
      <ElAlert v-else-if="n.st == '不处理'" type="info" :closable="false" title="已标为不处理" />
    </div>
  </ElCard>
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
