<!-- 知识库：客服答问题只能用这里的知识。三块：知识条目（分类、用得怎么样、改动记录）、原始资料（上传手册切段、AI 照原文拟成知识）、检索测试（一批问题、换门槛对比） -->
<template>
  <div v-if="live.checked" class="kb">
    <ElCard shadow="never" class="mb-4">
      <div class="flex items-center gap-4">
        <ElAvatar :size="56" shape="square" class="shrink-0" style="--el-avatar-bg-color: var(--theme-color)"><ArtSvgIcon icon="ri:book-shelf-line" class="text-3xl" /></ElAvatar>
        <div class="min-w-0 flex-1">
          <h2 class="m-0 text-2xl">知识库</h2>
          <p class="m-0 mt-1 max-w-[720px] text-sm text-g-600">客服回答只能用这里的知识；改完马上生效，顾客下一句就按新的答。资料来自上传的手册，AI 照原文拟稿、人看过才收录。</p>
          <div v-if="live.on && st.vec" class="mt-2 flex flex-wrap items-center gap-2" data-act="vec">
            <ElTag :type="!st.vec.ok || !st.vec.model ? 'danger' : 'success'" effect="dark" size="small">向量数据库 {{ st.vec.engine }}</ElTag>
            <template v-if="st.vec.ok && st.vec.model">
              <ElTag type="info" size="small">已连接，数据存在本机磁盘</ElTag>
              <ElTag type="info" size="small">知识 {{ st.vec.kb }} 条</ElTag>
              <ElTag type="info" size="small">资料段落 {{ st.vec.chunks }} 段</ElTag>
              <ElTag v-if="st.vec.dim" type="info" size="small">{{ st.vec.dim }} 维</ElTag>
              <ElTag type="info" size="small">关键词 BM25</ElTag>
              <ElTag v-if="st.vec.rerank" :type="st.vec.rerank.on ? 'info' : 'warning'" size="small" :title="st.vec.rerank.err || ''">重排 {{ st.vec.rerank.model }}{{ st.vec.rerank.on ? '' : ' · ' + st.vec.rerank.st }}</ElTag>
              <ElLink :href="st.vec.url + '/dashboard'" target="_blank" type="primary" underline="never">打开向量库控制台<ArtSvgIcon icon="ri:external-link-line" /></ElLink>
            </template>
            <ElTag v-else type="danger" effect="plain" size="small">{{ st.vec.err || '不能用' }}，检索先只看说法重合度</ElTag>
          </div>
        </div>
        <div class="flex shrink-0 gap-2">
          <ElButton size="large" data-act="to-docs" @click="tab = '原始资料'"><ArtSvgIcon icon="ri:upload-2-line" class="mr-1" />上传资料</ElButton>
          <ElButton type="primary" size="large" data-act="new" @click="openEdit()"><ArtSvgIcon icon="ri:add-line" class="mr-1" />新建知识</ElButton>
        </div>
      </div>
    </ElCard>
    <div class="mb-4 grid grid-cols-3 gap-4 xl:grid-cols-5">
      <div v-for="k in tiles" :key="k.t" :class="{ 'cursor-pointer': k.go }" @click="k.go && k.go()">
        <ArtStatsCard :icon="k.i" :icon-style="k.c" :title="`${k.t}（${k.u}）`" :count="k.n" :description="k.s" />
      </div>
    </div>
    <ElAlert v-if="!live.on" type="warning" :closable="false" show-icon title="离线演示：改动只留在这个页面里" class="mb-3" />
    <ElCard shadow="never" class="tabcard mb-4">
      <ElTabs v-model="tab">
        <ElTabPane v-for="t in TABS" :key="t[0]" :name="t[0]">
          <template #label><span class="flex items-center gap-1.5" :data-tab="t[0]"><ArtSvgIcon :icon="t[1]" />{{ t[0] }}<ElBadge v-if="t[0] === '原始资料' && pendingChunks" :value="`${pendingChunks} 段待收录`" type="warning" class="ml-1" /></span></template>
        </ElTabPane>
      </ElTabs>
    </ElCard>
    <KeepAlive><Items v-if="tab === '知识条目'" ref="items" /><Docs v-else-if="tab === '原始资料'" /><Probe v-else /></KeepAlive>
    <Editor @saved="onSaved" />
  </div>
</template>
<script setup lang="ts">
  import { S, live } from '@/demo/ui.js'
  import * as K from '@/demo/kb.js'
  import Items from './modules/Items.vue'
  import Docs from './modules/Docs.vue'
  import Probe from './modules/Probe.vue'
  import Editor from './modules/Editor.vue'
  import { st, openEdit, loadStats, loadDocs, loadVec, pendingChunks, allChunks } from './modules/store'
  defineOptions({ name: 'Kb' })
  const TABS = [['知识条目', 'ri:file-list-3-line'], ['原始资料', 'ri:folder-open-line'], ['检索测试', 'ri:flask-line']]
  const route = useRoute()
  const tab = ref(String(route.query.tab || '知识条目'))
  const items = ref<any>(null)

  const sum = (f: (s: any) => number) => Object.values(st.stats).reduce((a: number, s: any) => a + f(s), 0)
  const tiles = computed(() => {
    const on = S.kb.filter((k: any) => k.on).length, use = sum((s) => s.use), good = sum((s) => s.good), un = sum((s) => s.un + s.diff)
    return [
      { t: '在用的知识', n: on, u: '条', s: `共 ${S.kb.length} 条，${S.kb.filter((k: any) => k.steps && k.steps.length).length} 条带步骤图`, i: 'ri:book-open-line', c: 'bg-[#4f7bf7]' },
      { t: '顾客问法', n: S.kb.reduce((a: number, k: any) => a + k.asks.length, 0), u: '种', s: '写得越全，顾客越容易问到', i: 'ri:chat-quote-line', c: 'bg-[#0c9f8a]' },
      { t: '被客服用到', n: use, u: '次', s: use ? `用了以后答好 ${Math.round((good / use) * 100)}%` : '顾客问到就会记在这里', i: 'ri:line-chart-line', c: 'bg-[#8a5cf6]' },
      { t: '顾客说没解决', n: un, u: '次', s: un ? '按“没解决多”排在前面' : '还没有人说没解决', i: 'ri:emotion-unhappy-line', c: 'bg-[#e8603c]', go: un ? () => { tab.value = '知识条目'; nextTick(() => items.value?.worst()) } : null },
      { t: '资料待收录', n: pendingChunks.value, u: '段', s: allChunks.value ? `${st.docs.length} 份资料，共 ${allChunks.value} 段` : '上传手册后自动切段', i: 'ri:folder-upload-line', c: 'bg-[#d48a06]', go: () => (tab.value = '原始资料') }
    ]
  })

  async function onSaved(r: any) {
    loadStats()
    if (tab.value === '知识条目') { const a = (r.asks && r.asks[0]) || r.t; if (a) nextTick(() => items.value?.probe(a)) }
  }
  live.ready && live.ready.then(async (v: boolean) => {
    if (v) { K.list(); loadStats(); loadDocs() }
    if (route.query.ask) { tab.value = '知识条目'; openEdit(null, String(route.query.ask)); nextTick(() => items.value?.probe(String(route.query.ask))) }
    else if (route.query.open) { const k = S.kb.find((x: any) => x.id === route.query.open); if (k) openEdit(k) }
  })
  const timer = setInterval(() => live.on && (loadStats(), loadVec()), 15000)
  onUnmounted(() => clearInterval(timer))
</script>
<style scoped lang="scss">
  .kb { padding-bottom: 24px; }
  .tabcard :deep(.el-card__body) { padding-top: 0; padding-bottom: 0; }
  .tabcard :deep(.el-tabs__header) { margin: 0; }
  .tabcard :deep(.el-tabs__nav-wrap::after) { display: none; }
</style>
