<!-- 知识库监控：哪些知识用得多、哪些没人用、看图教学顾客走到哪、顾客想要但资料里没有的（AI 归类、拟稿、重问、发布） -->
<template>
  <div class="bd">
    <Top title="知识库监控" note="资料够不够、好不好用，缺什么就在这里补。" />
    <div class="kp"><div v-for="k in tiles" :key="k.t" class="cd k"><div class="ki" :style="{ color: k.c, background: k.c + '1c' }"><ArtSvgIcon :icon="k.i" /></div><div class="kt"><span>{{ k.t }}</span><b><ArtCountTo :target="k.n" :duration="900" /><small>{{ k.u }}</small></b><em>{{ k.s }}</em></div></div></div>
    <div class="row r1">
      <div class="cd"><div class="ch"><h4>顾客想要但没得到的</h4><span>AI 自动归类，球越大提得越多</span><div class="lg"><span v-for="(c, k) in COL" :key="k"><i :style="{ background: c }"></i>{{ k }}</span></div></div><div class="h400"><Bubbles :list="bubbles" :sel="n?.id" :unit="live.on ? '次' : '位'" @pick="sel = $event" /></div></div>
      <NeedLive v-if="live.on && n" :key="n.id" :n="n" :col="COL[n.kind]" @changed="pollNeeds" />
      <div v-else-if="live.on" class="cd need"><div class="lb no">还没有顾客没得到的。顾客问到资料里没有的、或者要办没有的功能时，会自动收到这里。</div></div>
      <div v-else-if="n" class="cd need"><div class="nh"><ElTag :color="COL[n.kind]" effect="dark" style="border: 0">{{ n.kind }}</ElTag><span>{{ cnt(n) }} 位顾客提过</span></div><h3>{{ n.t }}</h3><div v-if="!n.draft && !n.rt" class="qs"><p v-for="q in n.words" :key="q"><ArtSvgIcon icon="ri:double-quotes-l" />{{ q }}</p></div>
        <template v-if="n.draft || n.rt"><div class="lb">AI 拟好的改法，用原话重问一遍</div><TransitionGroup tag="div" name="fd" class="cmp"><div v-for="x in rt" :key="n.id + x.q" class="cr"><div class="q">{{ x.q }}</div><div class="ba"><div class="bf"><small>改之前</small>{{ x.b }}</div><ArtSvgIcon icon="ri:arrow-right-line" /><div class="af"><small>改之后</small>{{ x.a }}</div></div></div></TransitionGroup></template>
        <div v-else class="lb no">{{ n.now }}。{{ n.kind == '听懂了办不了' ? '这需要加功能，交给管理员决定。' : '没有依据，AI 不替你编。' }}</div>
        <div class="nf"><ElButton v-if="n.st == '待看' && n.draft" type="primary" size="large" @click="pub"><ArtSvgIcon icon="ri:check-line" class="mr-1" />发布，顾客马上能问到</ElButton><span v-else-if="n.st == '已发布'" class="ok"><ArtSvgIcon icon="ri:checkbox-circle-fill" />已补上，再问就能答</span></div></div>
    </div>
    <div class="row r2">
      <div class="cd"><div class="ch"><h4>哪些知识用得多</h4><span>近 7 天被客服引用的次数</span></div><div v-for="x in kbUse" :key="x[0]" class="hb"><span>{{ x[0] }}</span><div><i :style="{ width: (x[1] / Math.max(1, kbUse[0][1])) * 100 + '%' }"></i></div><b>{{ x[1] }}</b></div></div>
      <div class="cd"><div class="ch"><h4>看图教学走到哪</h4><span>页面埋点</span></div><div v-for="(x, i) in funnel" :key="x[0]" class="fu"><div :style="{ width: Math.max(8, (x[1] / Math.max(1, funnel[0][1])) * 100) + '%', opacity: 1 - i * 0.16 }"><b>{{ x[1] }}</b></div><span>{{ x[0] }}，{{ funnel[0][1] ? Math.round((x[1] / funnel[0][1]) * 100) : 0 }}%</span></div></div>
      <div class="cd"><div class="ch"><h4>近 7 天没被用到的</h4><span>可能问法写得和顾客说的对不上</span></div><div class="fl" style="max-height: 220px"><div v-for="k in idle" :key="k.id" class="id" @click="router.push({ path: '/kb', query: { open: k.id } })"><b>{{ k.t }}</b><span>{{ k.asks.length }} 种问法</span><ArtSvgIcon icon="ri:arrow-right-s-line" /></div><div v-if="!idle.length" class="emp">在用的资料都被用到过</div></div></div>
    </div>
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
<style scoped lang="scss">
  @use './modules/m.scss';
  .r1 { grid-template-columns: minmax(0, 1fr) 430px; }
  .r2 { grid-template-columns: repeat(3, 1fr); }
  .fu { display: flex; flex-direction: column; align-items: center; padding: 3px 0; > div { height: 28px; line-height: 28px; text-align: center; background: linear-gradient(90deg, #4f7bf7, #7f9dff); border-radius: 9px; b { font-size: 12.5px; color: #fff; } } span { margin-top: 2px; font-size: 11.5px; color: var(--art-gray-600); } }
  .id { display: flex; gap: 8px; align-items: center; padding: 9px 10px; cursor: pointer; border-radius: 11px; &:hover { background: var(--art-gray-200); } b { flex: 1; overflow: hidden; font-size: 13px; font-weight: 500; color: var(--art-gray-900); text-overflow: ellipsis; white-space: nowrap; } span { font-size: 11.5px; color: var(--art-gray-500); } }
  .need { display: flex; flex-direction: column; max-height: 478px; .nh { display: flex; gap: 10px; align-items: center; font-size: 12.5px; color: var(--art-gray-600); } h3 { margin: 10px 0 8px; font-size: 20px; color: var(--art-gray-900); } .qs p { display: flex; gap: 6px; align-items: center; padding: 7px 12px; margin: 0 0 6px; font-size: 13px; color: var(--art-gray-800); background: var(--art-gray-100); border-radius: 11px; .art-svg-icon { flex-shrink: 0; color: var(--theme-color); } } .lb { margin: 8px 0; font-size: 12.5px; color: var(--art-gray-600); &.no { flex: 1; padding: 12px; line-height: 1.7; background: var(--art-gray-100); border-radius: 12px; } } .cmp { flex: 1; overflow: hidden auto; scrollbar-width: thin; } .cr { margin-bottom: 10px; .q { margin-bottom: 4px; font-size: 12px; color: var(--art-gray-600); } } .ba { display: grid; grid-template-columns: 1fr 18px 1.3fr; gap: 6px; align-items: center; color: var(--art-gray-600); > div { padding: 8px 11px; font-size: 12.5px; line-height: 1.5; border-radius: 11px; small { display: block; opacity: 0.75; } } .bf { color: #9a3412; background: #ffece0; } .af { color: #0b6f63; background: #dcf5f0; } } .nf { padding-top: 10px; .el-button { width: 100%; } .ok { display: flex; gap: 6px; align-items: center; justify-content: center; padding: 10px; font-size: 14px; color: #0b6f63; background: #dcf5f0; border-radius: 12px; } } }
</style>
