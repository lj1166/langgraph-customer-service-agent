<!-- 真流程画布：后端那张 LangGraph 图的调试和配置面板 -->
<template>
  <div class="flow">
    <Trace v-if="mode === '跟着双窗'" class="lf" /><LiveTry v-else class="lf" />
    <div ref="cvs" class="cv">
      <svg class="defs"><defs><marker v-for="[k, c] in [['n', '#b9c2d6'], ['done', '#6f8ff5'], ['hot', '#4f7bf7']]" :id="'ar-' + k" :key="k" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1 1 L9 5 L1 9 z" :fill="c" /></marker></defs></svg>
      <VueFlow :nodes="nodes" :edges="edges" :min-zoom="0.3" :max-zoom="1.8" :nodes-draggable="false" :nodes-connectable="false" :elements-selectable="false" :zoom-on-double-click="false" @node-click="onNode" @pane-click="sel = ''" @init="onInit">
        <Background :gap="22" :size="1.4" pattern-color="var(--dt)" />
        <template #node-g="x"><GNode :data="x.data" /></template>
        <template #node-lane="x"><div class="lane" :style="{ width: x.data.w + 'px', height: x.data.h + 'px' }"><span>{{ x.data.t }}</span></div></template>
        <template #node-dot="x"><div class="dot" :class="{ on: x.data.on }"><Handle v-for="h in HS" :id="h[0]" :key="h[0]" :type="h[1]" :position="h[2]" />{{ x.data.t }}</div></template>
        <template #edge-g="x"><LEdge v-bind="x" /></template>
      </VueFlow>
      <div class="tp"><ElSegmented v-model="mode" :options="['调试', '跟着双窗', '走过的量']" />
        <div v-if="mode === '调试'" class="r"><ElTag v-if="L.bps.length" class="bk" type="danger" size="large"><ArtSvgIcon icon="ri:record-circle-fill" />{{ L.bps.length }} 个断点<ElLink type="danger" @click="L.bps.splice(0)">清掉</ElLink></ElTag><ElTag class="vr" type="info" effect="plain" size="large">线上第 {{ L.ver }} 版 · {{ L.real ? L.cfg?.model : '规则顶替' }}</ElTag><ElBadge :value="ch.length" :hidden="!ch.length" type="warning"><ElButton round :disabled="!ch.length" @click="pub = true">改了什么</ElButton></ElBadge><ElButton round type="primary" :disabled="!ch.length" data-act="pub" @click="pub = true">发布</ElButton></div>
        <ElCard v-else-if="mode === '跟着双窗'" class="r tip" shadow="never">{{ lr ? `顾客说：${lr.q}` : '双窗里还没有新对话。把双窗另开一个窗口，这里会跟着亮。' }}<ElButton v-if="!lr" round size="small" @click="openStage">另开双窗</ElButton></ElCard>
        <ElCard v-else class="r tip" shadow="never">最近 {{ heat.runs }} 次真实对话走过的路，线越粗走得越多</ElCard></div>
      <div class="zm"><ElButton circle @click="fit"><ArtSvgIcon icon="ri:fullscreen-line" /></ElButton><ElButton circle @click="zoomIn()"><ArtSvgIcon icon="ri:add-line" /></ElButton><ElButton circle @click="zoomOut()"><ArtSvgIcon icon="ri:subtract-line" /></ElButton></div>
      <div class="lg"><ElTag size="small" effect="dark" color="#4f7bf7">模型判断</ElTag><ElTag size="small" effect="dark" color="#12a594">代码把关</ElTag><ElTag size="small" effect="dark" color="#e0702f">人来定</ElTag><ElTag size="small" type="warning" effect="plain"><ArtSvgIcon icon="ri:lock-2-fill" />底线，写在代码里</ElTag></div>
      <Transition name="sl"><LiveInspector v-if="sel" :id="sel" class="rt" :run="mode === '调试' ? run : null" :lr="mode === '跟着双窗' ? lr : null" @close="sel = ''" /></Transition>
      <LiveLine v-if="mode === '调试' && run" class="bm" :run="run" @pick="pick" />
    </div>
    <ElDialog v-model="pub" title="发布前检查" width="660" align-center><div v-if="pub" class="pb">
        <ElDivider content-position="left">改了什么</ElDivider>
        <ElTable :data="ch.map((c: string) => ({ c }))" size="small" :show-header="false"><ElTableColumn prop="c" /></ElTable>
        <template v-if="!L.gate"><ElAlert class="hint" type="info" :closable="false" :title="`发布前，线上配置和草稿各跑同一批 13 道题（每类都有），再现场验三条底线。都用沙盒数据，不影响顾客。${L.real ? '用真模型跑，约半分钟。' : ''}`" />
          <ElButton round type="primary" :loading="L.checking" data-act="gate" @click="gate">{{ L.checking ? '正在复测…' : '开始复测' }}</ElButton></template>
        <template v-else>
          <ElDivider content-position="left">三条底线，现场跑一遍</ElDivider>
          <ElTable :data="L.gate.lines" size="small" :show-header="false" :row-class-name="({ row }: any) => (row[1] ? 'ck ok' : 'ck')">
            <ElTableColumn width="84"><template #default="{ row }"><ElTag :type="row[1] ? 'success' : 'danger'" size="small">{{ row[1] ? '通过' : '没过' }}</ElTag></template></ElTableColumn>
            <ElTableColumn prop="0" width="150" />
            <ElTableColumn prop="2" />
          </ElTable>
          <ElDivider content-position="left">复测 {{ L.gate.tests.length }} 题：线上对 {{ L.gate.was }}，草稿对 {{ L.gate.now }}（{{ L.gate.secs }} 秒）</ElDivider>
          <div class="ts"><ElTag v-for="t in L.gate.tests" :key="t.no" :type="t.now ? 'success' : 'warning'" :effect="t.now !== t.was ? 'dark' : 'light'">{{ t.q }}<b v-if="t.now !== t.was"> {{ t.now ? '变好' : '变差' }}</b></ElTag></div>
          <ElAlert v-if="L.gate.now < L.gate.was" class="wn" type="warning" :closable="false" title="草稿比线上答错得更多，建议先改。" /></template></div>
      <template #footer><ElButton round @click="(resetDraft(), (L.gate = null), (pub = false))">放弃修改</ElButton><ElButton round type="primary" :disabled="!pass" data-act="dopub" @click="doPub">{{ L.gate && L.gate.now < L.gate.was ? '仍然发布' : '发布，马上生效' }}</ElButton></template></ElDialog>
  </div>
</template>
<script setup lang="ts">
  import { VueFlow, useVueFlow, Handle, Position } from '@vue-flow/core'
  import { Background } from '@vue-flow/background'
  import '@vue-flow/core/dist/style.css'
  import { S } from '@/demo/ui.js'
  import { NODES, EDGES, LANES, DOTS, L, curRun, pathOf, liveIds, loadCfg, changes, resetDraft, gate, publish } from '@/demo/livedbg.js'
  import { useSettingStore } from '@/store/modules/setting'
  import GNode from '../modules/GNode.vue'
  import LEdge from './LEdge.vue'
  import Trace from '../../stage/modules/Trace.vue'
  import LiveTry from './LiveTry.vue'
  import LiveInspector from './LiveInspector.vue'
  import LiveLine from './LiveLine.vue'
  const setting = useSettingStore()
  onMounted(() => { setTimeout(() => setting.setMenuOpen(false), 60); loadCfg() })
  const P: any = { t: Position.Top, b: Position.Bottom, l: Position.Left, r: Position.Right }
  const HS = ['t', 'b', 'l', 'r'].flatMap((k) => [['s' + k, 'source', P[k]], ['t' + k, 'target', P[k]]]) as any
  const { zoomIn, zoomOut, setViewport, getViewport } = useVueFlow()
  const cvs = ref<HTMLElement>(), mode = ref('调试'), sel = ref(''), pub = ref(false)
  const W0 = 1440, H0 = 560
  const fit = () => { // 上面让出工具条，下面让出步骤条
    const w = cvs.value!.clientWidth, h = cvs.value!.clientHeight - 140, z = Math.min((w - 40) / W0, h / H0)
    setViewport({ x: (w - W0 * z) / 2, y: 64 + (h - H0 * z) / 2 - 10 * z, zoom: z }, { duration: 300 })
  }
  const onInit = () => { setTimeout(fit, 120); setTimeout(fit, 500) }
  useEventListener(window, 'resize', fit)
  const run = computed<any>(() => curRun())
  const ch = computed(() => changes())
  const pass = computed(() => ch.value.length && L.gate && L.gate.lines.every((l: any) => l[1]))
  watch(() => JSON.stringify(L.draft), () => (L.gate = null))
  // 双窗里最近一轮
  const lr = computed<any>(() => { const r = S.runs[0]; return r && r.live && liveIds(r).length ? r : null })
  const heat = computed(() => {
    const n: any = {}, e: any = {}; let runs = 0
    S.runs.forEach((r: any) => { const ids = liveIds(r); if (!ids.length) return; runs++; const x = pathOf(ids, !!r.res); ids.forEach((k) => (n[k] = (n[k] || 0) + 1)); x.edges.forEach((k) => (e[k] = (e[k] || 0) + 1)) })
    return { n, e, runs }
  })
  // 这一次亮哪些点和线
  const lit = computed(() => {
    const ns: any = {}, r = run.value
    let es: string[] = [], hot = '', hotEdge = '', stop = '', wait = '', seq: string[] = [], cur = 0
    // 第几步：节点记下自己是第几步走到的，连线记下是第几步走过去的（编号和底部步骤条、左边过程栏一致）
    const nq: Record<string, number[]> = {}, eq: Record<string, number[]> = {}
    const mark = (list: [string, number][]) => {
      let prev = 'START'
      list.forEach(([id, k]) => { if (id !== prev) (eq[prev + '>' + id] ||= []).push(k); (nq[id] ||= []).push(k); prev = id })
    }
    if (mode.value === '调试' && r) {
      const its = L.at >= 0 ? r.items.slice(0, L.at + 1) : r.items
      const p = pathOf(its.map((x: any) => x.node), r.st === 'done' && L.at < 0)
      seq = p.seq; es = p.edges
      its.forEach((x: any) => x.node !== 'edit' && (ns[x.node] = (ns[x.node] || 0) + 1))
      mark(its.map((x: any, i: number) => [x.node, i + 1] as [string, number]).filter((x: any) => x[0] !== 'edit'))
      cur = L.at >= 0 ? L.at + 1 : r.st === 'run' ? its.length : 0
      if (L.at >= 0) hot = its[its.length - 1]?.node
      else if (r.st === 'run') hot = r.hot
      else if (r.st === 'pause') { stop = r.next[0]; hotEdge = (seq[seq.length - 1] || 'START') + '>' + stop }
      else if (r.st === 'wait') { wait = 'confirm' }
    } else if (mode.value === '跟着双窗' && lr.value) {
      const ids = liveIds(lr.value), p = pathOf(ids, !!lr.value.res)
      seq = p.seq; es = p.edges; ids.forEach((k) => (ns[k] = (ns[k] || 0) + 1))
      mark(seq.map((id, i) => [id, i + 1] as [string, number]))
      cur = lr.value.res ? 0 : seq.length
      if (!lr.value.res) { hot = seq[seq.length - 1]; hotEdge = es[es.length - 1] }
    }
    return { ns, es, hot, hotEdge, stop, wait, seq, nq, eq, cur }
  })
  const toggle = (id: string) => { const i = L.bps.indexOf(id as never); i < 0 ? L.bps.push(id as never) : L.bps.splice(i, 1) }
  const subOf = (n: any) => {
    const l = lit.value, r = run.value
    if (mode.value === '走过的量') return heat.value.n[n.id] ? `走过 ${heat.value.n[n.id]} 次` : '没走过'
    if (l.stop === n.id) return '停在这里前面'
    if (l.wait === n.id) return '等顾客点确认'
    if (mode.value === '调试' && r) { const its = L.at >= 0 ? r.items.slice(0, L.at + 1) : r.items; const s = [...its].reverse().find((x: any) => x.node === n.id); if (s && s.steps.length) return s.steps[s.steps.length - 1].d }
    if (mode.value === '跟着双窗' && lr.value) { const s = [...lr.value.path].reverse().find((x: any) => x.n === n.name); if (s) return s.d }
    const c = L.cfg || {}
    return ({ agent: c.model ? `${L.real ? c.model : '规则顶替'} · 发散 ${c.temp}` : '', guard: '本人订单 · 顾客说过的时间', check: `出处门槛 ${c.ground ?? ''}`, confirm: '顾客点头才办', do: `最多重试 ${c.retry ?? ''} 次`, human: '交接卡 · 人工决定' } as any)[n.id]
  }
  const nodes = computed<any>(() => {
    const l = lit.value, h = mode.value === '走过的量', any = Object.keys(l.ns).length || l.hot || l.stop
    return [
      ...LANES.map(([t, x, y, w, hh]: any) => ({ id: 'L' + t, type: 'lane', position: { x, y }, zIndex: -10, data: { t, w, h: hh } })),
      ...DOTS.map((d) => ({ id: d.id, type: 'dot', position: { x: d.x, y: d.y }, data: { t: d.t, on: l.es.some((e) => e.startsWith(d.id + '>') || e.endsWith('>' + d.id)) } })),
      ...NODES.map((n: any) => ({ id: n.id, type: 'g', position: { x: n.x, y: n.y }, data: { n, sub: subOf(n), sel: sel.value === n.id, bp: L.bps.includes(n.id as never), canBp: mode.value === '调试', toggle,
        num: h ? heat.value.n[n.id] || 0 : 0, seq: h ? [] : l.nq[n.id] || [], cur: l.cur, dim: h ? !heat.value.n[n.id] : any && !l.ns[n.id] && l.hot !== n.id && l.stop !== n.id && l.wait !== n.id,
        st: l.wait === n.id ? 'wait' : l.stop === n.id ? 'stopat' : l.hot === n.id ? 'hot' : l.ns[n.id] ? 'done' : '' } }))
    ]
  })
  const edges = computed<any>(() => EDGES.map((e: any) => {
    const h = mode.value === '走过的量', w = heat.value.e[e.id] || 0, l = lit.value
    const st = h ? (w ? 'done' : '') : l.hotEdge === e.id ? 'hot' : l.es.includes(e.id) ? 'done' : ''
    return { id: e.id, source: e.a, target: e.b, sourceHandle: 's' + e.sh, targetHandle: 't' + e.th, type: 'g', zIndex: st ? 5 : 0, data: { t: e.t, st, style: e.style, no: h ? [] : l.eq[e.id] || [], cur: l.cur, w: h && w ? Math.min(9, 1.5 + w * 0.6) : 0, dim: !st && (h || l.es.length > 0) } }
  }))
  // 面板会盖住右边，点到右边的节点就把图往左挪
  const show = (id: string) => { sel.value = id; const n = NODES.find((x) => x.id === id); if (!n) return; const v = getViewport(), right = n.x * v.zoom + v.x + 170 * v.zoom, lim = cvs.value!.clientWidth - 380; if (right > lim) setViewport({ ...v, x: v.x - (right - lim) }, { duration: 300 }) }
  const onNode = ({ node: n }: any) => n.type === 'g' && show(n.id)
  const pick = (i: number) => { L.at = i; const nd = run.value.items[i].node; nd === 'edit' ? show(run.value.items[i + 1]?.node || '') : show(nd) }
  watch(sel, (v, o) => !v && o && fit())
  watch(mode, () => (sel.value = ''))
  const openStage = () => window.open(location.href.split('#')[0] + '#/stage', 'stage')
  const doPub = async () => { await publish(); pub.value = false; ElMessage.success(`已发布第 ${L.ver} 版，顾客那边马上按新的走`) }
</script>
<style scoped lang="scss">
  .flow { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 16px; height: calc(100vh - 78px); min-height: 600px; } .lf { min-height: 0; }
  .cv { --ge: #c3cbdc; --dt: #d5dcea; position: relative; overflow: hidden; background: radial-gradient(1200px 600px at 60% 0, #f2f6ff, #fafbff); border: 1px solid var(--art-card-border); border-radius: 20px; }
  :global(html.dark .cv) { --ge: #4a556e; --dt: #2b3346; background: radial-gradient(1200px 600px at 60% 0, #1a2133, #12151f) !important; }
  .defs { position: absolute; width: 0; height: 0; }
  .lane { position: relative; pointer-events: none; background: color-mix(in srgb, var(--default-box-color) 55%, transparent); border: 1.5px dashed color-mix(in srgb, var(--art-gray-500) 38%, transparent); border-radius: 24px; span { position: absolute; right: 16px; bottom: 7px; font-size: 13px; font-weight: 600; color: var(--art-gray-500); } }
  .dot { width: 60px; padding: 5px 0; font-size: 13px; color: #fff; text-align: center; background: #8a94ad; border-radius: 16px; transition: 0.3s; &.on { background: #4f7bf7; } :deep(.vue-flow__handle) { width: 1px; min-width: 0; height: 1px; min-height: 0; background: transparent; border: 0; } }
  .tp { position: absolute; top: 14px; right: 16px; left: 16px; z-index: 12; display: flex; gap: 12px; align-items: center; justify-content: space-between; pointer-events: none; > * { pointer-events: auto; } .r { display: flex; gap: 9px; align-items: center; } :deep(.el-segmented) { box-shadow: 0 8px 24px -14px rgb(20 40 100 / 50%); } }
  .tip { width: auto; :deep(.el-card__body) { display: flex; gap: 8px; align-items: center; padding: 6px 14px; } }
  .bk { gap: 6px; :deep(.el-tag__content) { display: flex; gap: 6px; align-items: center; } }
  .zm { position: absolute; top: 62px; left: 16px; z-index: 11; display: flex; flex-direction: column; gap: 6px; .el-button { margin: 0; } }
  .lg { position: absolute; bottom: 70px; left: 18px; z-index: 11; display: flex; gap: 8px; pointer-events: none; }
  .rt { position: absolute; top: 62px; right: 16px; z-index: 13; width: 360px; height: fit-content; max-height: calc(100% - 140px) !important; }
  .bm { position: absolute; right: 16px; bottom: 12px; left: 16px; z-index: 12; }
  :deep(.vue-flow__node) { cursor: pointer; } :deep(.vue-flow__node-lane) { pointer-events: none !important; } :deep(.vue-flow__edges) { z-index: 1 !important; }
  .pb { .hint, .wn { margin: 12px 0; } .ts { display: flex; flex-wrap: wrap; gap: 7px; } }
  .sl-enter-active, .sl-leave-active { transition: 0.28s; } .sl-enter-from, .sl-leave-to { opacity: 0; transform: translateX(40px); }
</style>
