<!-- 问答监控：顾客问了多少、AI 自己解决了多少、转人工和没答上的走势、什么时候问得多、正在发生的对话 -->
<template>
  <div class="bd">
    <Top v-model:range="range" title="问答监控" />
    <div class="kp"><div v-for="k in kpi" :key="k.t" class="cd k"><div class="ki" :style="{ color: k.color, background: k.color + '1c' }"><ArtSvgIcon :icon="k.icon" /></div><div class="kt"><span>{{ k.t }}</span><b><ArtCountTo :target="k.n" :duration="900" /><small v-if="k.good">{{ k.pct }}%</small></b><em v-if="k.good" :class="k.diff * k.good >= 0 ? 'up' : 'dn'"><ArtSvgIcon :icon="k.diff >= 0 ? 'ri:arrow-right-up-line' : 'ri:arrow-right-down-line'" />{{ k.diff ? `比昨天${k.diff > 0 ? '多' : '少'} ${Math.abs(k.diff)} 个百分点` : '和昨天持平' }}</em><em v-else>{{ range }}的对话次数</em></div><svg class="spk" viewBox="0 0 120 40" preserveAspectRatio="none"><path :d="spark(k.line) + ' L120 40 L0 40Z'" :fill="k.color + '1f'" /><path :d="spark(k.line)" fill="none" :stroke="k.color" stroke-width="2" vector-effect="non-scaling-stroke" /></svg></div></div>
    <div class="row r1">
      <div class="cd"><div class="ch"><h4>顾客的话去了哪</h4><span>从哪进来，想做什么，最后怎么样</span></div><div class="h360"><Echart :option="sankeyOpt" /></div></div>
      <div class="cd"><div class="ch"><h4>正在发生</h4><span>点一条，看每一步</span></div><div class="fl h360"><TransitionGroup name="fd"><div v-for="r in feed" :key="r.id" class="fi" @click="run = r"><i :class="oc(r.res)"></i><div><b>{{ r.q }}</b><span>{{ r.at }}，走了 {{ r.path.length }} 步</span></div><em :class="oc(r.res)">{{ r.res || '进行中' }}</em></div></TransitionGroup><div v-if="!feed.length" class="emp">还没有对话</div></div></div>
    </div>
    <div class="row r2">
      <div class="cd"><div class="ch"><h4>转人工和没答上的占比</h4><span>近 7 天</span></div><div class="h240"><Echart :option="trendOpt" /></div></div>
      <div class="cd"><div class="ch"><h4>什么时候问得多</h4><span>七天，按小时</span></div><div class="h240"><Echart :option="heatOpt" /></div></div>
      <div class="cd"><div class="ch"><h4>顾客习惯</h4><span>只看整体，不看个人</span></div><div v-for="x in prefs" :key="x[0]" class="hb"><span>{{ x[0] }}</span><div><i :style="{ width: (x[1] / Math.max(1, ...prefs.map((p) => p[1]))) * 100 + '%' }"></i></div><b>{{ x[1] }}</b></div><div class="nt"><ArtSvgIcon icon="ri:lightbulb-flash-line" />{{ tip }}</div></div>
    </div>
    <ElDrawer :model-value="!!run" size="420" title="这次对话走过的每一步" append-to-body @close="run = null"><div v-if="run"><h3 style="margin: 0 0 18px">{{ run.q }}</h3><ElTimeline><ElTimelineItem v-for="(p, i) in run.path" :key="i" :timestamp="p.d" type="primary" :hollow="i < run.path.length - 1"><b>{{ p.n }}</b></ElTimelineItem></ElTimeline><ElTag size="large">{{ run.res || '进行中' }}</ElTag></div></ElDrawer>
  </div>
</template>
<script setup lang="ts">
  import { S, live } from '@/demo/ui.js'
  import { useStats, DAY, prefs, opt, usePoll } from '@/demo/stats'
  import Echart from './modules/Echart.vue'
  import Top from './modules/Top.vue'
  import { ink, tipStyle, spark } from './modules/chart'
  defineOptions({ name: 'MonitorQa' })
  const range = ref('近 7 天'), run = ref<any>(null)
  usePoll()
  const RES: Record<string, string> = { 'AI 答好': '已回答', 'AI 办好': '已办好', 转人工: '转人工', 没答上: '没资料', 等确认: '等确认', 没办: '没办' }
  const feed = computed(() => (live.on ? [...opt.log].reverse().slice(0, 30).map((r: any) => ({ id: r.id, q: r.q, at: r.at.slice(5), path: r.path, res: RES[r.out] || r.out })) : S.runs.slice(0, 30)))
  const { kpi, sankey, trend, heat } = useStats(range)
  const oc = (r: string) => (/已回答|已办好/.test(r) ? 'a' : /人工|核对/.test(r) ? 'h' : /没资料|拦下/.test(r) ? 'n' : 'w')
  const tip = computed(() => `${[...prefs.value].sort((a, b) => b[1] - a[1])[0][0]}最多，${[...prefs.value].sort((a, b) => a[1] - b[1])[0][0]}最少。`)
  const sankeyOpt = (d: boolean) => {
    const c: Record<string, string> = { 'AI 答好': '#4F7BF7', 'AI 办好': '#12A594', 转人工: ink(d).o, 没答上: '#7C88A6' }
    const val = (nm: string) => { const i = sankey.value.links.filter((l) => l.target === nm), o = sankey.value.links.filter((l) => l.source === nm); return (i.length ? i : o).reduce((s, l) => s + l.value, 0) }
    return { tooltip: { trigger: 'item', ...tipStyle(d), formatter: (p: any) => (p.dataType === 'edge' ? `${p.data.source} 到 ${p.data.target}：<b>${p.data.value}</b> 次` : `${p.name}：<b>${val(p.name)}</b> 次`) },
      series: [{ type: 'sankey', left: 8, right: 118, top: 12, bottom: 12, nodeWidth: 13, nodeGap: 15, layoutIterations: 64, draggable: false, emphasis: { focus: 'adjacency' }, lineStyle: { color: 'gradient', opacity: 0.3, curveness: 0.52 }, label: { color: ink(d).hi, fontSize: 12.5, formatter: (p: any) => `${p.name}  {v|${val(p.name)}}`, rich: { v: { color: ink(d).t, fontSize: 12 } } },
        data: sankey.value.names.map((x) => ({ name: x, itemStyle: { color: c[x] || (['直接打字', '点订单卡片', '点快捷问题'].includes(x) ? '#9DB5FB' : '#6E90F9'), borderWidth: 0, borderRadius: 5 } })), links: sankey.value.links }] }
  }
  const trendOpt = (d: boolean) => {
    const k = ink(d), cs = [k.o, '#4F7BF7']
    return { color: cs, grid: { left: 4, right: 92, top: 12, bottom: 2, containLabel: true }, tooltip: { trigger: 'axis', valueFormatter: (v: any) => v + '%', ...tipStyle(d) }, xAxis: { type: 'category', data: DAY, boundaryGap: false, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t, margin: 12 } }, yAxis: { type: 'value', splitLine: { lineStyle: { color: k.l } }, axisLabel: { color: k.t, formatter: '{value}%' }, min: 0 },
      series: Object.entries(trend.value).map(([name, data], i) => ({ name, type: 'line', smooth: 0.35, data, symbol: 'circle', symbolSize: 8, showSymbol: false, lineStyle: { width: 2.5 }, endLabel: { show: true, formatter: (p: any) => `${p.seriesName} ${p.value}%`, color: k.hi, fontSize: 12.5 }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: cs[i] + '3a' }, { offset: 1, color: cs[i] + '00' }] } } })) }
  }
  const heatOpt = (d: boolean) => {
    const k = ink(d)
    return { grid: { left: 4, right: 6, top: 6, bottom: 2, containLabel: true }, tooltip: { ...tipStyle(d), formatter: (p: any) => `${DAY[p.value[1]]} ${p.value[0]} 点：<b>${p.value[2]}</b> 次` }, xAxis: { type: 'category', data: Array.from({ length: 24 }, (_, i) => i), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t, interval: 3, formatter: '{value} 点' } }, yAxis: { type: 'category', data: DAY, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t } }, visualMap: { show: false, min: 0, max: 20, inRange: { color: d ? ['#1d2233', '#2b4bb0', '#4F7BF7', '#a9c0ff'] : ['#eef3ff', '#b9ccff', '#6E90F9', '#2f55d4'] } }, series: [{ type: 'heatmap', data: heat.value, itemStyle: { borderColor: k.bg, borderWidth: 3, borderRadius: 6 } }] }
  }
</script>
<style scoped lang="scss">
  @use './modules/m.scss';
  .r1 { grid-template-columns: minmax(0, 1fr) 360px; }
  .r2 { grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr) 320px; }
</style>
