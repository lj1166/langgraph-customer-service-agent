<!-- 知识库：客服答问题只能用这里的知识。三块：知识条目（分类、用得怎么样、改动记录）、原始资料（上传手册切段、AI 照原文拟成知识）、检索测试（一批问题、换门槛对比） -->
<template>
  <div v-if="live.checked" class="kb">
    <div class="hero">
      <div class="tt">
        <div class="lg"><ArtSvgIcon icon="ri:book-shelf-line" /></div>
        <div><h2>知识库</h2><p>客服回答只能用这里的知识；改完马上生效，顾客下一句就按新的答。资料来自上传的手册，AI 照原文拟稿、人看过才收录。</p>
          <div v-if="live.on && st.vec" class="vs" :class="{ bad: !st.vec.ok || !st.vec.model }" data-act="vec">
            <i /><b>向量数据库 {{ st.vec.engine }}</b>
            <template v-if="st.vec.ok && st.vec.model"><span>已连接，数据存在本机磁盘</span><span>知识 {{ st.vec.kb }} 条</span><span>资料段落 {{ st.vec.chunks }} 段</span><span v-if="st.vec.dim">{{ st.vec.dim }} 维</span><span>关键词 BM25</span><span v-if="st.vec.rerank" :class="{ wn: !st.vec.rerank.on }" :title="st.vec.rerank.err || ''">重排 {{ st.vec.rerank.model }}{{ st.vec.rerank.on ? '' : ' · ' + st.vec.rerank.st }}</span><a :href="st.vec.url + '/dashboard'" target="_blank">打开向量库控制台<ArtSvgIcon icon="ri:external-link-line" /></a></template>
            <span v-else>{{ st.vec.err || '不能用' }}，检索先只看说法重合度</span>
          </div>
        </div>
        <div class="ac"><ElButton size="large" data-act="to-docs" @click="tab = '原始资料'"><ArtSvgIcon icon="ri:upload-2-line" class="mr-1" />上传资料</ElButton><ElButton type="primary" size="large" data-act="new" @click="openEdit()"><ArtSvgIcon icon="ri:add-line" class="mr-1" />新建知识</ElButton></div>
      </div>
      <div class="kp">
        <div v-for="k in tiles" :key="k.t" class="k" :class="{ lk: k.go }" @click="k.go && k.go()"><div class="ki" :style="{ color: k.c, background: k.c + '1c' }"><ArtSvgIcon :icon="k.i" /></div><div class="kt"><span>{{ k.t }}</span><b><ArtCountTo :target="k.n" :duration="800" /><small>{{ k.u }}</small></b><em>{{ k.s }}</em></div></div>
      </div>
    </div>
    <div class="tabs">
      <a v-for="t in TABS" :key="t[0]" :class="{ on: tab === t[0] }" :data-tab="t[0]" @click="tab = t[0]"><ArtSvgIcon :icon="t[1]" />{{ t[0] }}<em v-if="t[0] === '原始资料' && pendingChunks">{{ pendingChunks }} 段待收录</em></a>
      <span v-if="!live.on" class="off">离线演示：改动只留在这个页面里</span>
    </div>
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
      { t: '在用的知识', n: on, u: '条', s: `共 ${S.kb.length} 条，${S.kb.filter((k: any) => k.steps && k.steps.length).length} 条带步骤图`, i: 'ri:book-open-line', c: '#4f7bf7' },
      { t: '顾客问法', n: S.kb.reduce((a: number, k: any) => a + k.asks.length, 0), u: '种', s: '写得越全，顾客越容易问到', i: 'ri:chat-quote-line', c: '#0c9f8a' },
      { t: '被客服用到', n: use, u: '次', s: use ? `用了以后答好 ${Math.round((good / use) * 100)}%` : '顾客问到就会记在这里', i: 'ri:line-chart-line', c: '#8a5cf6' },
      { t: '顾客说没解决', n: un, u: '次', s: un ? '按“没解决多”排在前面' : '还没有人说没解决', i: 'ri:emotion-unhappy-line', c: '#e8603c', go: un ? () => { tab.value = '知识条目'; nextTick(() => items.value?.worst()) } : null },
      { t: '资料待收录', n: pendingChunks.value, u: '段', s: allChunks.value ? `${st.docs.length} 份资料，共 ${allChunks.value} 段` : '上传手册后自动切段', i: 'ri:folder-upload-line', c: '#d48a06', go: () => (tab.value = '原始资料') }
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
  .hero { padding: 22px 24px 18px; margin: 4px 0 14px; background: radial-gradient(120% 140% at 0% 0%, color-mix(in srgb, var(--theme-color) 12%, var(--default-box-color)) 0%, var(--default-box-color) 55%), var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 22px;
    .tt { display: flex; gap: 16px; align-items: center; > div:nth-child(2) { flex: 1; min-width: 0; } h2 { margin: 0; font-size: 24px; color: var(--art-gray-900); } p { max-width: 720px; margin: 4px 0 0; font-size: 13px; line-height: 1.6; color: var(--art-gray-600); } .ac { display: flex; gap: 10px; } }
    .lg { display: grid; flex-shrink: 0; place-items: center; width: 56px; height: 56px; font-size: 28px; color: #fff; background: linear-gradient(135deg, #7f9dff, #4f7bf7); border-radius: 18px; box-shadow: 0 12px 24px -12px #4f7bf7; } }
  .vs .wn { color: #d9622b; } .vs { display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: center; margin-top: 8px; font-size: 12.5px; color: var(--art-gray-600);
    i { width: 8px; height: 8px; background: #19b37d; border-radius: 50%; box-shadow: 0 0 0 4px #19b37d26; } b { font-weight: 600; color: var(--art-gray-800); }
    a { display: inline-flex; gap: 3px; align-items: center; color: var(--theme-color); text-decoration: none; &:hover { text-decoration: underline; } }
    &.bad { i { background: #e8603c; box-shadow: 0 0 0 4px #e8603c26; } } }
  .kp { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-top: 18px; }
  .k { display: flex; gap: 12px; align-items: flex-start; padding: 14px 16px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 16px; transition: 0.2s; &.lk { cursor: pointer; &:hover { border-color: var(--el-color-primary-light-5); transform: translateY(-2px); } }
    .ki { display: grid; flex-shrink: 0; place-items: center; width: 40px; height: 40px; font-size: 20px; border-radius: 13px; }
    .kt { min-width: 0; span { font-size: 12.5px; color: var(--art-gray-600); } b { display: flex; gap: 6px; align-items: baseline; line-height: 1.25; :deep(span) { font-size: 26px; font-weight: 700; color: var(--art-gray-900); } small { font-size: 13px; font-weight: 500; color: var(--art-gray-500); } } em { display: block; overflow: hidden; font-size: 11.5px; font-style: normal; color: var(--art-gray-500); text-overflow: ellipsis; white-space: nowrap; } } }
  .tabs { display: flex; gap: 6px; align-items: center; padding: 5px; margin-bottom: 14px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 16px;
    a { display: flex; gap: 7px; align-items: center; padding: 9px 18px; font-size: 14px; color: var(--art-gray-700); cursor: pointer; border-radius: 12px; transition: 0.15s; svg { font-size: 17px; } em { padding: 1px 8px; font-size: 11.5px; font-style: normal; color: #9a4b12; background: #fff0e2; border-radius: 9px; } &:hover { color: var(--art-gray-900); background: var(--art-gray-100); } &.on { font-weight: 600; color: #fff; background: var(--theme-color); box-shadow: 0 8px 16px -10px var(--theme-color); em { color: var(--theme-color); background: #fff; } } }
    .off { padding: 4px 12px; margin-left: auto; font-size: 12.5px; color: #9a4b12; background: #fff0e2; border-radius: 12px; } }
  @media (width < 1400px) { .kp { grid-template-columns: repeat(3, 1fr); } }
</style>
