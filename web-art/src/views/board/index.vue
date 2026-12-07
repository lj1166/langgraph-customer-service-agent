<!-- 运行看板 -->
<template>
  <div class="bd">
    <div class="top"><div><h2>运行看板</h2><p>{{ live.on ? `真实对话 ${opt.log.length} 轮（所有窗口合起来，后端重启也在）${opt.sample ? '，叠加了虚构的示例数据' : ''}。` : '样例数据为虚构，双窗演示里发生的对话会实时加进来。' }}</p></div><div class="tr"><label v-if="live.on" class="sw"><ElSwitch v-model="opt.sample" size="small" data-act="sample" />含示例数据</label><ElSegmented v-model="range" :options="['今天', '近 7 天']" /></div></div>
    <div class="kp"><div v-for="k in kpi" :key="k.t" class="cd k"><div class="ki" :style="{ color: k.color, background: k.color + '1c' }"><ArtSvgIcon :icon="k.icon" /></div><div class="kt"><span>{{ k.t }}</span><b><ArtCountTo :target="k.n" :duration="900" /><small v-if="k.good">{{ k.pct }}%</small></b><em v-if="k.good" :class="k.diff * k.good >= 0 ? 'up' : 'dn'"><ArtSvgIcon :icon="k.diff >= 0 ? 'ri:arrow-right-up-line' : 'ri:arrow-right-down-line'" />{{ k.diff ? `比昨天${k.diff > 0 ? '多' : '少'} ${Math.abs(k.diff)} 个百分点` : '和昨天持平' }}</em><em v-else>{{ range }}的对话次数</em></div><svg class="spk" viewBox="0 0 120 40" preserveAspectRatio="none"><path :d="spark(k.line) + ' L120 40 L0 40Z'" :fill="k.color + '1f'" /><path :d="spark(k.line)" fill="none" :stroke="k.color" stroke-width="2" vector-effect="non-scaling-stroke" /></svg></div></div>
    <div class="r1">
      <div class="cd"><div class="ch"><h4>顾客的话去了哪</h4><span>从哪进来，想做什么，最后怎么样</span></div><div class="cb h360"><Echart :option="sankeyOpt" /></div></div>
      <div class="cd feed"><div class="ch"><h4>正在发生</h4><span>点一条，看每一步</span></div><div class="fl"><TransitionGroup name="fd"><div v-for="r in feed" :key="r.id" class="fi" @click="run = r"><i :class="oc(r.res)"></i><div><b>{{ r.q }}</b><span>{{ r.at }}，走了 {{ r.path.length }} 步</span></div><em :class="oc(r.res)">{{ r.res || '进行中' }}</em></div></TransitionGroup></div></div>
    </div>
    <div class="r2">
      <div class="cd"><div class="ch"><h4>顾客想要但没得到的</h4><span>AI 自动归类，球越大提的人越多</span><div class="lg"><span v-for="(c, k) in COL" :key="k"><i :style="{ background: c }"></i>{{ k }}</span></div></div><div class="cb h400"><Bubbles :list="bubbles" :sel="n?.id" :unit="live.on ? '次' : '位'" @pick="sel = $event" /></div></div>
      <NeedLive v-if="live.on && n" :key="n.id" :n="n" :col="COL[n.kind]" @changed="refresh" />
      <div v-else-if="live.on" class="cd need"><div class="lb no">还没有顾客没得到的。顾客问到资料里没有的、或者要办没有的功能时，会自动收到这里。</div></div>
      <div v-else-if="n" class="cd need"><div class="nh"><ElTag :color="COL[n.kind]" effect="dark" style="border: 0">{{ n.kind }}</ElTag><span>{{ cnt(n) }} 位顾客提过</span></div><h3>{{ n.t }}</h3><div v-if="!n.draft && !n.rt" class="qs"><p v-for="q in n.words" :key="q"><ArtSvgIcon icon="ri:double-quotes-l" />{{ q }}</p></div>
        <template v-if="n.draft || n.rt"><div class="lb">AI 拟好的改法，用原话重问一遍</div><TransitionGroup tag="div" name="fd" class="cmp"><div v-for="x in rt" :key="n.id + x.q" class="cr"><div class="q">{{ x.q }}</div><div class="ba"><div class="bf"><small>改之前</small>{{ x.b }}</div><ArtSvgIcon icon="ri:arrow-right-line" /><div class="af"><small>改之后</small>{{ x.a }}</div></div></div></TransitionGroup></template>
        <div v-else class="lb no">{{ n.now }}。{{ n.kind == '听懂了办不了' ? '这需要加功能，交给管理员决定。' : '没有依据，AI 不替你编。' }}</div>
        <div class="nf"><ElButton v-if="n.st == '待看' && n.draft" type="primary" size="large" @click="pub"><ArtSvgIcon icon="ri:check-line" class="mr-1" />发布，顾客马上能问到</ElButton><span v-else-if="n.st == '已发布'" class="ok"><ArtSvgIcon icon="ri:checkbox-circle-fill" />已补上，再问就能答</span></div></div>
    </div>
    <div class="r3">
      <div class="cd"><div class="ch"><h4>转人工和没答上的占比</h4><span>近 7 天</span></div><div class="cb h240"><Echart :option="trendOpt" /></div></div>
      <div class="cd"><div class="ch"><h4>什么时候问得多</h4><span>七天，按小时</span></div><div class="cb h240"><Echart :option="heatOpt" /></div></div>
    </div>
    <div class="r4">
      <div class="cd"><div class="ch"><h4>哪些知识用得多</h4></div><div v-for="x in kbUse" :key="x[0]" class="hb"><span>{{ x[0] }}</span><div><i :style="{ width: (x[1] / Math.max(1, kbUse[0][1])) * 100 + '%' }"></i></div><b>{{ x[1] }}</b></div></div>
      <div class="cd"><div class="ch"><h4>检索和接口</h4></div><div v-for="x in calls" :key="x[0]" class="ca"><div class="rg" :style="{ '--v': ((x[1] - x[2]) / Math.max(1, x[1])) * 100 + '%' }"><b>{{ x[1] ? Math.round(((x[1] - x[2]) / x[1]) * 100) + '%' : '—' }}</b></div><div><b>{{ x[0] }}</b><span>{{ x[1] }} 次，{{ x[3] }} {{ x[2] }} 次</span></div></div></div>
      <div class="cd"><div class="ch"><h4>看图教学走到哪</h4><span>页面埋点</span></div><div v-for="(x, i) in funnel" :key="x[0]" class="fu"><div :style="{ width: Math.max(8, (x[1] / Math.max(1, funnel[0][1])) * 100) + '%', opacity: 1 - i * 0.16 }"><b>{{ x[1] }}</b></div><span>{{ x[0] }}，{{ funnel[0][1] ? Math.round((x[1] / funnel[0][1]) * 100) : 0 }}%</span></div></div>
      <div class="cd"><div class="ch"><h4>顾客习惯</h4><span>只看整体，不看个人</span></div><div v-for="x in prefs" :key="x[0]" class="hb"><span>{{ x[0] }}</span><div><i :style="{ width: (x[1] / Math.max(1, ...prefs.map((p) => p[1]))) * 100 + '%' }"></i></div><b>{{ x[1] }}</b></div><div class="nt"><ArtSvgIcon icon="ri:lightbulb-flash-line" />{{ tip }}</div></div>
    </div>
    <ElDrawer :model-value="!!run" size="420" title="这次对话走过的每一步" append-to-body @close="run = null"><div v-if="run"><h3 style="margin: 0 0 18px">{{ run.q }}</h3><ElTimeline><ElTimelineItem v-for="(p, i) in run.path" :key="i" :timestamp="p.d" type="primary" :hollow="i < run.path.length - 1"><b>{{ p.n }}</b></ElTimelineItem></ElTimeline><ElTag size="large">{{ run.res || '进行中' }}</ElTag></div></ElDrawer>
  </div>
</template>
<script setup lang="ts">
  import { S, retest, publish, live } from '@/demo/ui.js'
  import { needsList } from '@/demo/live.js'
  import { useStats, DAY, OUT, kbUse, calls, funnel, prefs, opt, loadLive } from '@/demo/stats'
  import { ElMessage } from 'element-plus'
  import Echart from './modules/Echart.vue'
  import Bubbles from './modules/Bubbles.vue'
  import NeedLive from './modules/NeedLive.vue'
  defineOptions({ name: 'Board' })
  const COL: Record<string, string> = { 没资料: '#4F7BF7', 有资料没答好: '#DE6A2B', 听懂了办不了: '#0E9283' }
  const range = ref('近 7 天'), run = ref<any>(null), sel = ref('n1')
  // 有后端：真实记录和需求卡从后端拿，每 5 秒刷新一次（另一个窗口里顾客说的话也会进来）
  const NL = ref<any[]>([])
  async function refresh() { if (!live.on) return; try { await loadLive(); const l = await needsList(); l.forEach((x: any) => { const o = NL.value.find((y: any) => y.id === x.id); if (o && o.rt && !x.rt) x.rt = o.rt }); if (JSON.stringify(l) !== JSON.stringify(NL.value)) NL.value = l   // 没变就不换，免得气泡重排晃动
     ; if (!l.find((x: any) => x.id === sel.value) && l.length) sel.value = (l.find((x: any) => x.st === '待看') || l[0]).id } catch (e) {} }
  let tm: any = 0
  onMounted(() => live.ready && live.ready.then((v: boolean) => { if (v) { refresh(); tm = setInterval(refresh, 5000) } }))
  onUnmounted(() => clearInterval(tm))
  const RES: Record<string, string> = { 'AI 答好': '已回答', 'AI 办好': '已办好', 转人工: '转人工', 没答上: '没资料', 等确认: '等确认', 没办: '没办' }
  const feed = computed(() => (live.on ? [...opt.log].reverse().slice(0, 14).map((r: any) => ({ id: r.id, q: r.q, at: r.at.slice(5), path: r.path, res: RES[r.out] || r.out })) : S.runs.slice(0, 14)))
  const { kpi, sankey, trend, heat } = useStats(range)
  const oc = (r: string) => (/已回答|已办好/.test(r) ? 'a' : /人工|核对/.test(r) ? 'h' : /没资料|拦下/.test(r) ? 'n' : 'w')
  void opt
  const spark = (l: number[]) => { const mx = Math.max(...l), mn = Math.min(...l); return l.map((v, i) => `${i ? 'L' : 'M'}${(i * 120) / (l.length - 1)} ${34 - ((v - mn) / (mx - mn || 1)) * 28}`).join(' ') }
  const cnt = (x: any) => (live.on ? x.cnt : (x.base || 0) + x.who.length)
  const needs = computed<any[]>(() => (live.on ? NL.value.filter((x: any) => x.st !== '不处理') : S.needs))
  const bubbles = computed(() => needs.value.map((x: any) => ({ id: x.id, t: x.t, kind: x.kind, n: cnt(x), done: x.st === '已发布' })))
  const n = computed<any>(() => needs.value.find((x: any) => x.id === sel.value) || needs.value[0])
  const rt = computed(() => (live.on || !n.value ? [] : n.value.st === '待看' ? (n.value.draft ? retest(n.value) : []) : n.value.rt || []))
  const pub = () => { const x = n.value; x.rt = retest(x); publish(x); ElMessage.success('已发布，顾客再问就能答上') }
  const tip = computed(() => `${[...prefs.value].sort((a, b) => b[1] - a[1])[0][0]}最多，${[...prefs.value].sort((a, b) => a[1] - b[1])[0][0]}最少。`)
  const ink = (d: boolean) => ({ t: d ? '#ababba' : '#4d5875', l: d ? 'rgba(255,255,255,.08)' : 'rgba(30,50,110,.08)', bg: d ? '#161618' : '#fff', hi: d ? '#e3e3e8' : '#323251', o: d ? '#D9622B' : '#EE7B3C' })
  const tipStyle = (d: boolean) => ({ backgroundColor: ink(d).bg, borderColor: ink(d).l, textStyle: { color: ink(d).hi, fontSize: 12.5 }, extraCssText: 'border-radius:12px;box-shadow:0 12px 30px -12px rgba(30,50,110,.35)' })
  const sankeyOpt = (d: boolean) => {
    const c: Record<string, string> = { 'AI 答好': '#4F7BF7', 'AI 办好': '#12A594', 转人工: ink(d).o, 没答上: '#7C88A6' }
    const val = (nm: string) => { const i = sankey.value.links.filter((l) => l.target === nm), o = sankey.value.links.filter((l) => l.source === nm); return (i.length ? i : o).reduce((s, l) => s + l.value, 0) }
    return { tooltip: { trigger: 'item', ...tipStyle(d), formatter: (p: any) => (p.dataType === 'edge' ? `${p.data.source} 到 ${p.data.target}：<b>${p.data.value}</b> 次` : `${p.name}：<b>${val(p.name)}</b> 次`) },
      series: [{ type: 'sankey', left: 8, right: 118, top: 12, bottom: 12, nodeWidth: 13, nodeGap: 15, layoutIterations: 64, draggable: false, emphasis: { focus: 'adjacency' }, lineStyle: { color: 'gradient', opacity: 0.3, curveness: 0.52 }, label: { color: ink(d).hi, fontSize: 12.5, formatter: (p: any) => `${p.name}  {v|${val(p.name)}}`, rich: { v: { color: ink(d).t, fontSize: 12 } } },
        data: sankey.value.names.map((x) => ({ name: x, itemStyle: { color: c[x] || (['直接打字', '点订单卡片', '点快捷问题'].includes(x) ? '#9DB5FB' : '#6E90F9'), borderWidth: 0, borderRadius: 5 } })), links: sankey.value.links }] }
  }
  const trendOpt = (d: boolean) => {
    const k = ink(d), cs = [k.o, '#4F7BF7']
    return { color: cs, grid: { left: 4, right: 92, top: 12, bottom: 2, containLabel: true }, legend: { show: false, top: 0, left: 0, icon: 'roundRect', itemWidth: 10, itemHeight: 10, textStyle: { color: k.t } }, tooltip: { trigger: 'axis', valueFormatter: (v: any) => v + '%', ...tipStyle(d) }, xAxis: { type: 'category', data: DAY, boundaryGap: false, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t, margin: 12 } }, yAxis: { type: 'value', splitLine: { lineStyle: { color: k.l } }, axisLabel: { color: k.t, formatter: '{value}%' }, min: 0 },
      series: Object.entries(trend.value).map(([name, data], i) => ({ name, type: 'line', smooth: 0.35, data, symbol: 'circle', symbolSize: 8, showSymbol: false, lineStyle: { width: 2.5 }, endLabel: { show: true, formatter: (p: any) => `${p.seriesName} ${p.value}%`, color: k.hi, fontSize: 12.5 }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: cs[i] + '3a' }, { offset: 1, color: cs[i] + '00' }] } } })) }
  }
  const heatOpt = (d: boolean) => {
    const k = ink(d)
    return { grid: { left: 4, right: 6, top: 6, bottom: 2, containLabel: true }, tooltip: { ...tipStyle(d), formatter: (p: any) => `${DAY[p.value[1]]} ${p.value[0]} 点：<b>${p.value[2]}</b> 次` }, xAxis: { type: 'category', data: Array.from({ length: 24 }, (_, i) => i), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t, interval: 2, formatter: '{value} 点' } }, yAxis: { type: 'category', data: DAY, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t } }, visualMap: { show: false, min: 0, max: 20, inRange: { color: d ? ['#1d2233', '#2b4bb0', '#4F7BF7', '#a9c0ff'] : ['#eef3ff', '#b9ccff', '#6E90F9', '#2f55d4'] } }, series: [{ type: 'heatmap', data: heat.value, itemStyle: { borderColor: k.bg, borderWidth: 3, borderRadius: 6 } }] }
  }
  void OUT
</script>
<style scoped lang="scss">
  .bd { padding-bottom: 24px; }
  .top .tr { display: flex; gap: 14px; align-items: center; .sw { display: flex; gap: 6px; align-items: center; font-size: 12.5px; color: var(--art-gray-700); } }
  .top { display: flex; align-items: flex-end; justify-content: space-between; margin: 4px 0 16px; h2 { margin: 0; font-size: 22px; color: var(--art-gray-900); } p { margin: 3px 0 0; font-size: 12.5px; color: var(--art-gray-600); } }
  .cd { min-width: 0; padding: 18px 20px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 20px; }
  .ch { display: flex; flex-wrap: wrap; gap: 2px 10px; align-items: baseline; margin-bottom: 12px; h4 { margin: 0; font-size: 15.5px; font-weight: 600; color: var(--art-gray-900); } > span { font-size: 12px; color: var(--art-gray-600); } .lg { display: flex; gap: 14px; margin-left: auto; font-size: 12px; color: var(--art-gray-700); span { display: flex; gap: 5px; align-items: center; } i { width: 10px; height: 10px; border-radius: 50%; } } }
  .kp { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
  .k { position: relative; display: flex; gap: 14px; align-items: flex-start; overflow: hidden; transition: 0.25s; &:hover { transform: translateY(-3px); box-shadow: 0 18px 30px -22px rgb(40 70 160 / 60%); } .ki { display: grid; flex-shrink: 0; place-items: center; width: 46px; height: 46px; font-size: 22px; border-radius: 15px; } .kt { z-index: 1; span { font-size: 13px; color: var(--art-gray-700); } b { display: flex; gap: 8px; align-items: baseline; line-height: 1.25; :deep(span) { font-size: 30px; font-weight: 700; color: var(--art-gray-900); } color: var(--art-gray-900); small { font-size: 14px; font-weight: 500; color: var(--art-gray-600); } } em { display: flex; gap: 3px; align-items: center; font-size: 12px; font-style: normal; color: var(--art-gray-600); &.up { color: #0c8f7f; } &.dn { color: #c2500f; } } } .spk { position: absolute; top: 18px; right: 18px; width: 32%; height: 44px; } }
  .r1 { display: grid; grid-template-columns: minmax(0, 1fr) 350px; gap: 16px; margin-top: 16px; } .r2 { display: grid; grid-template-columns: minmax(0, 1fr) 430px; gap: 16px; margin-top: 16px; } .r3 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; } .r4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-top: 16px; }
  .h360 { height: 360px; } .h400 { height: 400px; } .h240 { height: 240px; }
  .feed { display: flex; flex-direction: column; } .fl { position: relative; height: 360px; overflow: hidden auto; scrollbar-width: none; }
  .fi { display: flex; gap: 11px; align-items: center; padding: 10px 8px; cursor: pointer; border-radius: 13px; &:hover { background: var(--art-gray-200); } > i { flex-shrink: 0; width: 9px; height: 9px; border-radius: 50%; } > div { flex: 1; min-width: 0; b { display: block; overflow: hidden; font-size: 13px; font-weight: 500; color: var(--art-gray-900); text-overflow: ellipsis; white-space: nowrap; } span { font-size: 11.5px; color: var(--art-gray-600); } } em { flex-shrink: 0; padding: 2px 9px; font-size: 11.5px; font-style: normal; border-radius: 10px; } i.a { background: #4f7bf7; } i.h { background: #ee7b3c; } i.n, i.w { background: #7c88a6; } em.a { color: #2f55c9; background: #e6eeff; } em.h { color: #9a4b12; background: #fff0e2; } em.n, em.w { color: #4d5875; background: #e9edf5; } }
  .need { display: flex; flex-direction: column; max-height: 478px; .nh { display: flex; gap: 10px; align-items: center; font-size: 12.5px; color: var(--art-gray-600); } h3 { margin: 10px 0 8px; font-size: 20px; color: var(--art-gray-900); } .qs p { display: flex; gap: 6px; align-items: center; padding: 7px 12px; margin: 0 0 6px; font-size: 13px; color: var(--art-gray-800); background: var(--art-gray-100); border-radius: 11px; .art-svg-icon { flex-shrink: 0; color: var(--theme-color); } } .lb { margin: 8px 0; font-size: 12.5px; color: var(--art-gray-600); &.no { flex: 1; padding: 12px; line-height: 1.7; background: var(--art-gray-100); border-radius: 12px; } } .cmp { flex: 1; overflow: hidden auto; scrollbar-width: thin; } .cr { margin-bottom: 10px; .q { margin-bottom: 4px; font-size: 12px; color: var(--art-gray-600); } } .ba { display: grid; grid-template-columns: 1fr 18px 1.3fr; gap: 6px; align-items: center; color: var(--art-gray-600); > div { padding: 8px 11px; font-size: 12.5px; line-height: 1.5; border-radius: 11px; small { display: block; opacity: 0.75; } } .bf { color: #9a3412; background: #ffece0; } .af { color: #0b6f63; background: #dcf5f0; animation: gr 0.7s; } } .nf { padding-top: 10px; .el-button { width: 100%; } .ok { display: flex; gap: 6px; align-items: center; justify-content: center; padding: 10px; font-size: 14px; color: #0b6f63; background: #dcf5f0; border-radius: 12px; } } }
  .hb { display: grid; grid-template-columns: minmax(0, 104px) 1fr 40px; gap: 10px; align-items: center; padding: 6px 0; font-size: 12.5px; span { overflow: hidden; color: var(--art-gray-700); text-overflow: ellipsis; white-space: nowrap; } > div { height: 9px; background: var(--art-gray-200); border-radius: 5px; i { display: block; height: 100%; background: linear-gradient(90deg, #7f9dff, #4f7bf7); border-radius: 5px; transition: width 0.8s; } } b { color: var(--art-gray-900); text-align: right; } }
  .ca { display: flex; gap: 14px; align-items: center; padding: 6px 0; .rg { display: grid; place-items: center; width: 54px; height: 54px; background: radial-gradient(closest-side, var(--default-box-color) 74%, transparent 76%), conic-gradient(#4f7bf7 var(--v), var(--art-gray-300) 0); border-radius: 50%; b { font-size: 12.5px; color: var(--art-gray-900); } } > div:last-child { b { display: block; font-size: 13.5px; color: var(--art-gray-900); } span { font-size: 12px; color: var(--art-gray-600); } } }
  .fu { display: flex; flex-direction: column; align-items: center; padding: 3px 0; > div { height: 28px; line-height: 28px; text-align: center; background: linear-gradient(90deg, #4f7bf7, #7f9dff); border-radius: 9px; b { font-size: 12.5px; color: #fff; } } span { margin-top: 2px; font-size: 11.5px; color: var(--art-gray-600); } }
  .nt { display: flex; gap: 6px; align-items: center; padding: 10px 12px; margin-top: 14px; font-size: 12.5px; color: var(--art-gray-800); background: color-mix(in srgb, #ffb547 16%, var(--default-box-color)); border-radius: 12px; }
  .fd-enter-active { transition: 0.5s cubic-bezier(0.2, 1.2, 0.4, 1); } .fd-enter-from { opacity: 0; transform: translateY(-14px); } .fd-move { transition: 0.4s; }
  @media (width < 1500px) { .spk { width: 22% !important; } }
  @keyframes gr { from { background: #ffece0; transform: scale(0.96); } }
</style>
