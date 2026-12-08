<!-- 知识库监控：哪些知识用得多、哪些没人用、看图教学顾客走到哪、顾客想要但资料里没有的（AI 归类、拟稿、重问、发布） -->
<template>
  <div class="pb-6">
    <Top title="知识库监控" note="资料够不够、好不好用，缺什么就在这里补。" />
    <ElRow :gutter="16">
      <ElCol v-for="k in tiles" :key="k.t" :span="6"><ArtStatsCard :title="`${k.t}（${k.u}）`" :count="k.n" :icon="k.i" :icon-style="BG[k.c]" :description="k.s" /></ElCol>
    </ElRow>
    <ElRow :gutter="16" class="mt-4">
      <ElCol :span="15"><ElCard shadow="never" class="h-full"><template #header><div class="flex items-center"><span>顾客想要但没得到的<span class="ml-2 text-xs text-g-500">AI 自动归类，球越大提得越多</span></span><span class="ml-auto"><ElTag v-for="(c, k) in COL" :key="k" :color="c" effect="dark" size="small" class="ml-2 border-0">{{ k }}</ElTag></span></div></template><div class="h-100"><Bubbles :list="bubbles" :sel="n?.id" :unit="live.on ? '次' : '位'" @pick="sel = $event" /></div></ElCard></ElCol>
      <ElCol :span="9">
        <NeedLive v-if="live.on && n" :key="n.id" :n="n" :col="COL[n.kind]" @changed="pollNeeds" />
        <ElCard v-else-if="live.on" shadow="never" class="h-full"><ElEmpty :image-size="60" description="还没有顾客没得到的。顾客问到资料里没有的、或者要办没有的功能时，会自动收到这里。" /></ElCard>
        <ElCard v-else-if="n" shadow="never" class="h-full" :body-style="{ maxHeight: '478px', overflow: 'auto' }">
          <template #header><div class="flex items-center gap-2.5"><ElTag :color="COL[n.kind]" effect="dark" class="border-0">{{ n.kind }}</ElTag><span class="text-xs text-g-600">{{ cnt(n) }} 位顾客提过</span></div></template>
          <h3 class="mb-2 mt-0 text-lg text-g-900">{{ n.t }}</h3>
          <div v-if="!n.draft && !n.rt"><ElAlert v-for="q in n.words" :key="q" type="info" :closable="false" :title="q" class="mb-1.5" /></div>
          <template v-if="n.draft || n.rt">
            <div class="my-2 text-xs text-g-600">AI 拟好的改法，用原话重问一遍</div>
            <div v-for="x in rt" :key="n.id + x.q" class="mb-2.5"><div class="mb-1 text-xs text-g-600">{{ x.q }}</div><ElRow :gutter="8"><ElCol :span="12"><ElAlert type="warning" :closable="false" title="改之前" :description="x.b" /></ElCol><ElCol :span="12"><ElAlert type="success" :closable="false" title="改之后" :description="x.a" /></ElCol></ElRow></div>
          </template>
          <ElAlert v-else type="info" :closable="false" :title="`${n.now}。${n.kind == '听懂了办不了' ? '这需要加功能，交给管理员决定。' : '没有依据，AI 不替你编。'}`" />
          <div class="pt-2.5"><ElButton v-if="n.st == '待看' && n.draft" type="primary" size="large" class="w-full" @click="pub"><ArtSvgIcon icon="ri:check-line" class="mr-1" />发布，顾客马上能问到</ElButton><ElAlert v-else-if="n.st == '已发布'" type="success" :closable="false" show-icon title="已补上，再问就能答" /></div>
        </ElCard>
      </ElCol>
    </ElRow>
    <ElRow :gutter="16" class="mt-4">
      <ElCol :span="8"><ElCard shadow="never" class="h-full"><template #header>哪些知识用得多<span class="ml-2 text-xs text-g-500">近 7 天被客服引用的次数</span></template>
        <div v-for="x in kbUse" :key="x[0]" class="mb-2"><div class="mb-1 truncate text-xs text-g-700">{{ x[0] }}</div><ElProgress :percentage="(Number(x[1]) / Math.max(1, Number(kbUse[0][1]))) * 100" :format="() => `${x[1]}`" /></div></ElCard></ElCol>
      <ElCol :span="8"><ElCard shadow="never" class="h-full"><template #header>看图教学走到哪<span class="ml-2 text-xs text-g-500">页面埋点</span></template>
        <div v-for="x in funnel" :key="x[0]" class="mb-2"><div class="mb-1 text-xs text-g-700">{{ x[0] }}，{{ funnel[0][1] ? Math.round((x[1] / funnel[0][1]) * 100) : 0 }}%</div><ElProgress :percentage="Math.max(2, (x[1] / Math.max(1, funnel[0][1])) * 100)" :format="() => `${x[1]}`" /></div></ElCard></ElCol>
      <ElCol :span="8"><ElCard shadow="never" class="h-full"><template #header>近 7 天没被用到的<span class="ml-2 text-xs text-g-500">可能问法写得和顾客说的对不上</span></template>
        <ElTable :data="idle" max-height="220" size="small" :show-header="false" @row-click="router.push({ path: '/kb', query: { open: $event.id } })">
          <ElTableColumn prop="t" show-overflow-tooltip />
          <ElTableColumn width="90" align="right"><template #default="{ row }"><span class="text-xs text-g-500">{{ row.asks.length }} 种问法</span></template></ElTableColumn>
          <template #empty>在用的资料都被用到过</template>
        </ElTable></ElCard></ElCol>
    </ElRow>
  </div>
</template>
<script setup lang="ts">
  import { S, retest, publish, live } from '@/demo/ui.js'
  import { needsList } from '@/demo/live.js'
  import { kbUse, kbMap, funnel, usePoll } from '@/demo/stats'
  import { ElMessage } from 'element-plus'
  import Bubbles from './modules/Bubbles.vue'
  import NeedLive from './modules/NeedLive.vue'
  import Top from './modules/Top.vue'
  import { BG } from './modules/chart'
  defineOptions({ name: 'MonitorKb' })
  const router = useRouter()
  const COL: Record<string, string> = { 没资料: '#4F7BF7', 有资料没答好: '#DE6A2B', 听懂了办不了: '#0E9283' }
  const sel = ref('n1'), NL = ref<any[]>([])
  // 需求卡从后端拿；重问结果只在本页，刷新时留住
  async function pollNeeds() {
    const l = await needsList()
    l.forEach((x: any) => { const o = NL.value.find((y: any) => y.id === x.id); if (o && o.rt && !x.rt) x.rt = o.rt })
    if (JSON.stringify(l) !== JSON.stringify(NL.value)) NL.value = l // 没变就不换，免得气泡重排晃动
    if (!l.find((x: any) => x.id === sel.value) && l.length) sel.value = (l.find((x: any) => x.st === '待看') || l[0]).id
  }
  usePoll(pollNeeds)
  const cnt = (x: any) => (live.on ? x.cnt : (x.base || 0) + x.who.length)
  const needs = computed<any[]>(() => (live.on ? NL.value.filter((x: any) => x.st !== '不处理') : S.needs))
  const bubbles = computed(() => needs.value.map((x: any) => ({ id: x.id, t: x.t, kind: x.kind, n: cnt(x), done: x.st === '已发布' })))
  const n = computed<any>(() => needs.value.find((x: any) => x.id === sel.value) || needs.value[0])
  const rt = computed(() => (live.on || !n.value ? [] : n.value.st === '待看' ? (n.value.draft ? retest(n.value) : []) : n.value.rt || []))
  const pub = () => { const x = n.value; x.rt = retest(x); publish(x); ElMessage.success('已发布，顾客再问就能答上') }
  const idle = computed(() => S.kb.filter((k: any) => k.on !== false && !kbMap.value[k.t]))
  const tiles = computed(() => {
    const on = S.kb.filter((k: any) => k.on !== false).length, used = Object.values(kbMap.value).reduce((a: number, b: any) => a + b, 0)
    const todo = needs.value.filter((x: any) => x.st === '待看').length, f = funnel.value
    return [
      { t: '知识条数', n: S.kb.length, u: '条', s: `在用 ${on} 条，带图 ${S.kb.filter((k: any) => k.steps && k.steps.length).length} 条`, i: 'ri:book-open-line', c: '#4F7BF7' },
      { t: '近 7 天被引用', n: used, u: '次', s: `用到了 ${Object.keys(kbMap.value).length} 条`, i: 'ri:links-line', c: '#12A594' },
      { t: '看完图没再问', n: f[0][1] ? Math.round((f[3][1] / f[0][1]) * 100) : 0, u: '%', s: `看到步骤图 ${f[0][1]} 次`, i: 'ri:image-2-line', c: '#8B5CF6' },
      { t: '等你补的', n: todo, u: '件', s: '顾客想要但资料里没有', i: 'ri:inbox-unarchive-line', c: '#EE7B3C' }
    ]
  })
</script>
