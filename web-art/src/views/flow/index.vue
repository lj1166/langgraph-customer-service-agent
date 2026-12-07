<!-- 工作流画布：这张状态图的调试和配置面板 -->
<template>
  <div class="flow">
    <Trace v-if="mode === '跟着双窗'" class="lf" /><Try v-else class="lf" />
    <div ref="cvs" class="cv" >
      <svg class="defs"><defs><marker v-for="[k, c] in [['n', '#b9c2d6'], ['done', '#6f8ff5'], ['hot', '#4f7bf7']]" :id="'ar-' + k" :key="k" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1 1 L9 5 L1 9 z" :fill="c" /></marker></defs></svg>
      <VueFlow :nodes="nodes" :edges="edges" :min-zoom="0.3" :max-zoom="1.8" :nodes-draggable="false" :nodes-connectable="false" :elements-selectable="false" :zoom-on-double-click="false" @node-click="onNode" @pane-click="sel = ''" @init="onInit">
        <Background :gap="22" :size="1.4" pattern-color="var(--dt)" />
        <template #node-g="x"><GNode :data="x.data" /></template>
        <template #node-lane="x"><div class="lane" :style="{ width: x.data.w + 'px', height: x.data.h + 'px' }"><span>{{ x.data.t }}</span></div></template>
        <template #node-dot="x"><div class="dot"><Handle id="sb" type="source" :position="Position.Bottom" /><Handle id="tb" type="target" :position="Position.Bottom" />{{ x.data.t }}</div></template>
        <template #edge-g="x"><GEdge v-bind="x" /></template>
      </VueFlow>
      <div class="tp"><ElSegmented v-model="mode" :options="['调试', '跟着双窗', '走过的量']" />
        <div v-if="mode === '调试'" class="r"><span v-if="D.bps.length" class="bk"><i></i>{{ D.bps.length }} 个断点<a @click="D.bps.splice(0)">清掉</a></span><span class="vr">线上第 {{ S.flowVer }} 版</span><ElBadge :value="ch.length" :hidden="!ch.length" type="warning"><ElButton round :disabled="!ch.length" @click="pub = true">改了什么</ElButton></ElBadge><ElButton round :disabled="!run" @click="cmp = true">和线上比</ElButton><ElButton round type="primary" :disabled="!ch.length" data-act="pub" @click="pub = true">发布</ElButton></div>
        <div v-else-if="mode === '跟着双窗'" class="r tip">{{ live ? `顾客说：${live.q}` : '双窗里还没有新对话。把双窗另开一个窗口，这里会跟着亮。' }}<ElButton v-if="!live" round size="small" @click="openStage">另开双窗</ElButton></div>
        <div v-else class="r tip">最近 {{ S.runs.length }} 次对话走过的路，线越粗走得越多（含样例数据）</div></div>
      <div class="zm"><button @click="fit"><ArtSvgIcon icon="ri:fullscreen-line" /></button><button @click="zoomIn()"><ArtSvgIcon icon="ri:add-line" /></button><button @click="zoomOut()"><ArtSvgIcon icon="ri:subtract-line" /></button></div>
      <div class="lg"><span class="m"><i></i>模型判断</span><span class="c"><i></i>系统把关</span><span class="h"><i></i>人来定</span><span><ArtSvgIcon icon="ri:lock-2-fill" />底线</span></div>
      <Transition name="sl"><Inspector v-if="sel" :id="sel" class="rt" :run="run" :at="D.at" :live="mode === '调试' ? null : liveSteps" @close="sel = ''" @step="(i: number) => (D.at = i)" @forked="sel = ''" /></Transition>
      <Line v-if="mode === '调试' && run" class="bm" :run="run" @pick="pick" />
    </div>
    <ElDialog v-model="cmp" title="和线上比" width="860" align-center><Compare v-if="cmp && run" :q="run.q" :picks="run.picks" :fault="D.fault" /></ElDialog>
    <ElDialog v-model="pub" title="发布前检查" width="640" align-center><div v-if="pub" class="pb">
        <h4>改了什么</h4><div v-for="c in ch" :key="c" class="cg">{{ c }}</div>
        <h4>三条底线，现场跑一遍</h4><div v-for="l in g.lines" :key="l[0]" class="ck" :class="{ ok: l[1] }"><ArtSvgIcon :icon="l[1] ? 'ri:checkbox-circle-fill' : 'ri:close-circle-fill'" /><b>{{ l[0] }}</b><span>{{ l[2] }}</span></div>
        <h4>复测 {{ g.tests.length }} 题：线上对 {{ g.was }}，草稿对 {{ g.now }}</h4><div class="ts"><span v-for="t in g.tests" :key="t.q" :class="{ ok: t.ok, chg: t.ok !== t.was }">{{ t.q }}<i v-if="t.ok !== t.was">{{ t.ok ? '变好' : '变差' }}</i></span></div>
        <p v-if="g.now < g.was" class="wn">草稿比线上答错得更多，建议先改。</p></div>
      <template #footer><ElButton round @click="(resetDraft(), (pub = false))">放弃修改</ElButton><ElButton round type="primary" :disabled="!pass" data-act="dopub" @click="doPub">{{ g.now < g.was ? '仍然发布' : '发布，马上生效' }}</ElButton></template></ElDialog>
  </div>
</template>
<script setup lang="ts">
  import { VueFlow, useVueFlow, Handle, Position } from '@vue-flow/core'
  import { Background } from '@vue-flow/background'
  import '@vue-flow/core/dist/style.css'
  import { S } from '@/demo/ui.js'
  import { NODES, EDGES, LANES, D, curRun, node, draft, changes, resetDraft, publishDraft, gate, livePath } from '@/demo/graph.js'
  import { useSettingStore } from '@/store/modules/setting'
  import GNode from './modules/GNode.vue'
  import GEdge from './modules/GEdge.vue'
  import Trace from '../stage/modules/Trace.vue'
  import Try from './modules/Try.vue'
  import Inspector from './modules/Inspector.vue'
  import Line from './modules/Line.vue'
  import Compare from './modules/Compare.vue'
  defineOptions({ name: 'Flow' })
  const setting = useSettingStore()
  onMounted(() => setTimeout(() => setting.setMenuOpen(false), 60))
  const { fitView, zoomIn, zoomOut, setViewport, getViewport } = useVueFlow()
  const cvs = ref<HTMLElement>(), mode = ref('调试'), sel = ref(''), cmp = ref(false), pub = ref(false)
  const fit = () => { // 上面让出工具条，下面让出步骤条
    const w = cvs.value!.clientWidth, h = cvs.value!.clientHeight - 136, z = Math.min((w - 28) / 1480, h / 742)
    setViewport({ x: (w - 1480 * z) / 2 + 54 * z, y: 60 + (h - 742 * z) / 2 + 92 * z, zoom: z }, { duration: 300 })
  }
  const onInit = () => { setTimeout(fit, 120); setTimeout(fit, 500) }
  useEventListener(window, 'resize', fit)
  const run = computed<any>(() => curRun())
  const ch = computed(() => changes())
  // 这一次走过的路
  const walk = computed(() => { const r = run.value; if (!r) return null; return D.at >= 0 ? r.steps.slice(0, D.at + 1) : r.steps })
  const live = computed<any>(() => (S.runs[0] && S.runs[0].live ? S.runs[0] : null))
  const lp = computed<any>(() => (live.value ? livePath(live.value) : { steps: [], edges: [], hot: '', hotEdge: '' }))
  const liveSteps = computed<any[]>(() => lp.value.steps)
  const heat = computed(() => { const n: any = {}, e: any = {}; S.runs.forEach((r: any) => { const x: any = livePath(r); x.steps.forEach((s: any) => (n[s.node] = (n[s.node] || 0) + 1)); x.edges.forEach((k: string) => (e[k] = (e[k] || 0) + 1)) }); return { n, e } })
  const lit = computed(() => {
    const ns: any = {}, es: any = {}, r = run.value; let hot = '', hotEdge = ''
    if (mode.value === '调试' && r) {
      walk.value!.forEach((s: any, i: number) => { ns[s.node] = (ns[s.node] || 0) + 1; es[(i ? walk.value![i - 1].node : 'START') + '>' + s.node] = 1 })
      const last = walk.value![walk.value!.length - 1]
      if (D.at >= 0) hot = last.node
      else if (r.hot) { hot = r.hot; hotEdge = (last ? last.node : 'START') + '>' + r.hot }
      else if (r.wait) hotEdge = (last ? last.node : 'START') + '>' + r.wait.node
      if (r.st === 'done' && D.at < 0) es['reply>END'] = 1
    } else if (mode.value === '跟着双窗' && live.value) {
      lp.value.steps.forEach((x: any) => (ns[x.node] = (ns[x.node] || 0) + 1)); lp.value.edges.forEach((k: string) => (es[k] = 1)); hot = lp.value.hot; if (hot) hotEdge = lp.value.hotEdge
    }
    return { ns, es, hot, hotEdge }
  })
  const toggle = (id: string) => { const i = D.bps.indexOf(id as never); i < 0 ? D.bps.push(id as never) : D.bps.splice(i, 1) }
  const off = (n: any) => n.sw && !draft.flow[n.sw]
  const subOf = (n: any) => {
    if (off(n)) return '已关'
    if (mode.value === '走过的量') return heat.value.n[n.id] ? `走过 ${heat.value.n[n.id]} 次` : '没走过'
    if (mode.value === '调试' && run.value) { const s = [...walk.value!].reverse().find((x: any) => x.node === n.id); if (s) return s.why.replace(/^第 \d+ 件「.*?」：/, '') ; if (run.value.wait?.node === n.id && D.at < 0) return `等${run.value.wait.who}` }
    if (mode.value === '跟着双窗') { const s = [...liveSteps.value].reverse().find((x: any) => x.node === n.id); if (s) return s.why }
    return n.id === 'retrieve' ? `够 ${draft.cfg.min} 才用，取 ${draft.cfg.topk} 条` : n.id === 'submit' ? `最多重试 ${draft.flow.retry} 次` : n.does
  }
  const nodes = computed<any>(() => {
    const L = lit.value, any = Object.keys(L.ns).length || L.hot, r = run.value, dbg = mode.value === '调试'
    return [
      ...LANES.map(([t, x, y, w, h]: any) => ({ id: 'L' + t, type: 'lane', position: { x, y }, zIndex: -10, data: { t, w, h } })),
      { id: 'START', type: 'dot', position: { x: 50, y: -62 }, data: { t: '开始' } }, { id: 'END', type: 'dot', position: { x: 1300, y: -62 }, data: { t: '结束' } },
      ...NODES.map((n: any) => ({ id: n.id, type: 'g', position: { x: n.x, y: n.y }, data: { n, sub: subOf(n), sel: sel.value === n.id, off: off(n), bp: D.bps.includes(n.id as never), canBp: dbg, toggle, num: mode.value === '走过的量' ? heat.value.n[n.id] || 0 : L.ns[n.id] > 1 ? '×' + L.ns[n.id] : 0, dim: mode.value === '走过的量' ? !heat.value.n[n.id] : any && !L.ns[n.id] && L.hot !== n.id && !(r?.wait?.node === n.id), st: dbg && r && D.at < 0 && r.wait?.node === n.id ? 'wait' : dbg && r && D.at < 0 && r.st === 'pause' && r.next === n.id ? 'stopat' : L.hot === n.id ? 'hot' : L.ns[n.id] ? 'done' : '' } }))
    ]
  })
  const edges = computed<any>(() => EDGES.map((e: any) => { const h = mode.value === '走过的量', w = heat.value.e[e.id] || 0, st = h ? (w ? 'done' : '') : lit.value.hotEdge === e.id ? 'hot' : lit.value.es[e.id] ? 'done' : ''; return { id: e.id, source: e.a, target: e.b, sourceHandle: 's' + e.sh, targetHandle: 't' + e.th, type: 'g', zIndex: st ? 5 : 0, data: { t: e.t, st, style: e.style, w: h && w ? Math.min(9, 1.5 + w * 0.6) : 0, dim: !st && (h || Object.keys(lit.value.es).length > 0) } } }))
  // 面板会盖住右边，点到下面的节点就把图往左挪
  const show = (id: string) => { sel.value = id; const n = node(id)!, v = getViewport(), right = n.x * v.zoom + v.x + 160 * v.zoom, lim = cvs.value!.clientWidth - 380; if (right > lim) setViewport({ ...v, x: v.x - (right - lim) }, { duration: 300 }) }
  const onNode = ({ node: n }: any) => n.type === 'g' && show(n.id)
  const pick = (i: number) => { D.at = i; show(run.value.steps[i].node) }
  watch(sel, (v, o) => !v && o && fit())
  watch(mode, () => (sel.value = ''))
  const openStage = () => window.open(location.href.split('#')[0] + '#/stage', 'stage')
  const g = computed<any>(() => (pub.value ? gate() : { lines: [], tests: [], was: 0, now: 0 }))
  const pass = computed(() => ch.value.length && g.value.lines.every((l: any) => l[1]))
  const doPub = () => { publishDraft(); pub.value = false; ElMessage.success(`已发布第 ${S.flowVer} 版，双窗里马上按新的走`) }
</script>
<style scoped lang="scss">
  .flow { display: grid; grid-template-columns: 286px minmax(0, 1fr); gap: 16px; height: calc(100vh - 78px); min-height: 600px; } .lf { min-height: 0; }
  .cv { --ge: #c3cbdc; --dt: #d5dcea; position: relative; overflow: hidden; background: radial-gradient(1200px 600px at 60% 0, #f2f6ff, #fafbff); border: 1px solid var(--art-card-border); border-radius: 20px; }
  :global(html.dark .cv) { --ge: #4a556e; --dt: #2b3346; background: radial-gradient(1200px 600px at 60% 0, #1a2133, #12151f) !important; }
  .defs { position: absolute; width: 0; height: 0; }
  .lane { position: relative; pointer-events: none; background: color-mix(in srgb, var(--default-box-color) 55%, transparent); border: 1.5px dashed color-mix(in srgb, var(--art-gray-500) 38%, transparent); border-radius: 24px; span { position: absolute; right: 16px; bottom: 7px; font-size: 13px; font-weight: 600; color: var(--art-gray-500); } }
  .dot { width: 60px; padding: 5px 0; font-size: 13px; color: #fff; text-align: center; background: #5b6785; border-radius: 16px; :deep(.vue-flow__handle) { width: 1px; min-width: 0; height: 1px; min-height: 0; background: transparent; border: 0; } }
  .tp { position: absolute; top: 14px; right: 16px; left: 16px; z-index: 12; display: flex; gap: 12px; align-items: center; justify-content: space-between; pointer-events: none; > * { pointer-events: auto; } .r { display: flex; gap: 9px; align-items: center; } .vr { font-size: 12.5px; color: var(--art-gray-600); } .tip { padding: 7px 14px; font-size: 13px; color: var(--art-gray-800); background: var(--default-box-color); border-radius: 14px; } :deep(.el-segmented) { box-shadow: 0 8px 24px -14px rgb(20 40 100 / 50%); } }
  .bk { display: flex; gap: 6px; align-items: center; padding: 5px 11px; font-size: 12.5px; color: #c62a2f; background: rgb(229 72 77 / 12%); border-radius: 12px; i { width: 9px; height: 9px; background: #e5484d; border-radius: 50%; } a { cursor: pointer; text-decoration: underline; } }
  .zm { position: absolute; top: 62px; left: 16px; z-index: 11; display: flex; flex-direction: column; overflow: hidden; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 13px; button { display: grid; place-items: center; width: 34px; height: 34px; font-size: 16px; color: var(--art-gray-700); cursor: pointer; background: none; border: 0; &:hover { color: var(--theme-color); background: var(--art-gray-200); } } }
  .lg { position: absolute; bottom: 70px; left: 18px; z-index: 11; display: flex; gap: 13px; font-size: 12px; color: var(--art-gray-600); pointer-events: none; span { display: flex; gap: 5px; align-items: center; } i { width: 9px; height: 9px; border-radius: 3px; } .m i { background: #4f7bf7; } .c i { background: #12a594; } .h i { background: #e0702f; } }
  .rt { position: absolute; top: 62px; right: 16px; bottom: 70px; z-index: 13; width: 344px; max-height: none !important; height: fit-content; max-height: calc(100% - 140px) !important; }
  .bm { position: absolute; right: 16px; bottom: 12px; left: 16px; z-index: 12; }
  :deep(.vue-flow__node) { cursor: pointer; } :deep(.vue-flow__node-lane) { pointer-events: none !important; } :deep(.vue-flow__edges) { z-index: 1 !important; }
  .pb { h4 { margin: 16px 0 8px; font-size: 14px; color: var(--art-gray-900); &:first-child { margin-top: 0; } } .cg { padding: 7px 12px; margin-bottom: 6px; font-size: 13px; background: var(--art-gray-200); border-radius: 11px; } .wn { margin: 12px 0 0; font-size: 13px; color: #d9622b; } }
  .ck { display: flex; gap: 9px; align-items: center; padding: 8px 0; font-size: 13px; color: #d9622b; border-bottom: 1px dashed var(--art-card-border); &.ok { color: #0e9283; } b { color: var(--art-gray-900); } span { color: var(--art-gray-600); } :deep(svg) { font-size: 18px; } }
  .ts { display: flex; flex-wrap: wrap; gap: 7px; span { padding: 4px 11px; font-size: 12.5px; color: #b4441a; background: rgb(217 98 43 / 13%); border-radius: 10px; &.ok { color: #0b7a6d; background: rgb(18 165 148 / 13%); } &.chg { outline: 2px solid currentcolor; } i { margin-left: 5px; font-style: normal; font-weight: 700; } } }
  .sl-enter-active, .sl-leave-active { transition: 0.28s; } .sl-enter-from, .sl-leave-to { opacity: 0; transform: translateX(40px); }
</style>
