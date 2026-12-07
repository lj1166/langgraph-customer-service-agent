<!-- 接口监控：查知识库、查订单、办理三类调用，各调了多少次、出了几次问题，每一次调用的明细 -->
<template>
  <div class="bd">
    <Top v-model:range="range" title="接口监控" note="客服每一步要调的接口都由系统把关，这里看调用量和出问题的次数。" />
    <div class="kp c3"><div v-for="(x, i) in api" :key="x.k" class="cd k" :data-api="x.k"><div class="ki" :style="{ color: COL[i], background: COL[i] + '1c' }"><ArtSvgIcon :icon="ICON[i]" /></div><div class="kt"><span>{{ x.k }} · {{ x.what }}</span><b><ArtCountTo :target="x.n" :duration="900" /><small>次</small></b><em :class="x.e ? 'dn' : 'up'">{{ x.f }} {{ x.e }} 次，{{ x.n ? '正常 ' + x.ok + '%' : '还没调过' }}</em></div><svg class="spk" viewBox="0 0 120 40" preserveAspectRatio="none"><path :d="spark(x.line) + ' L120 40 L0 40Z'" :fill="COL[i] + '1f'" /><path :d="spark(x.line)" fill="none" :stroke="COL[i]" stroke-width="2" vector-effect="non-scaling-stroke" /></svg></div></div>
    <div class="row r1">
      <div class="cd"><div class="ch"><h4>每天调了多少次</h4><span>近 7 天</span><div class="lg"><span v-for="(x, i) in api" :key="x.k"><i :style="{ background: COL[i] }"></i>{{ x.k }}</span></div></div><div class="h300"><Echart :option="lineOpt" /></div></div>
      <div class="cd"><div class="ch"><h4>出问题的次数</h4><span>没找到、越权被拦、办理没回音</span></div><div class="h300"><Echart :option="badOpt" /></div></div>
    </div>
    <div class="cd row lst">
      <div class="ch"><h4>最近的调用</h4><span>每一轮对话调了哪些接口，点开看每一步的入参和结果</span></div>
      <div v-if="live.on" class="fl" style="max-height: 420px"><TransitionGroup name="fd"><div v-for="r in recent" :key="r.id" class="fi" @click="run = r"><i :class="bad(r) ? 'h' : 'a'"></i><div><b>{{ r.q || '（顾客点了确认）' }}</b><span>{{ r.at.slice(5) }}</span></div><span class="cs"><em v-for="[k, v] in chips(r)" :key="k" :class="BAD.includes(k) ? 'h' : 'a'">{{ k }} ×{{ v }}</em></span></div></TransitionGroup><div v-if="!recent.length" class="emp">还没有调用</div></div>
      <div v-else class="emp">离线演示没有逐次明细；接上后端后，每一轮对话调了哪些接口都会列在这里。</div>
    </div>
    <ElDrawer :model-value="!!run" size="480" title="这一轮的接口调用" append-to-body @close="run = null"><div v-if="run"><h3 style="margin: 0 0 18px">{{ run.q }}</h3><ElTimeline><ElTimelineItem v-for="(p, i) in run.path" :key="i" :timestamp="p.d" :type="isCall(p) ? (/没有|拦|没回音|失败/.test(p.d) ? 'warning' : 'primary') : 'info'" :hollow="!isCall(p)"><b :style="{ opacity: isCall(p) ? 1 : 0.55 }">{{ p.n }}</b></ElTimelineItem></ElTimeline></div></ElDrawer>
  </div>
</template>
<script setup lang="ts">
  import { live } from '@/demo/ui.js'
  import { DAY, useApi, apiLog, usePoll } from '@/demo/stats'
  import Echart from './modules/Echart.vue'
  import Top from './modules/Top.vue'
  import { ink, tipStyle, spark } from './modules/chart'
  defineOptions({ name: 'MonitorApi' })
  const COL = ['#4F7BF7', '#12A594', '#8B5CF6'], ICON = ['ri:search-2-line', 'ri:file-list-3-line', 'ri:hand-coin-line'], BAD = ['没找到', '越权拦下', '没回音']
  const range = ref('近 7 天'), run = ref<any>(null)
  usePoll()
  const api = useApi(range)
  const recent = computed(() => [...apiLog.value].reverse().slice(0, 40))
  const bad = (r: any) => BAD.some((k) => r.calls[k])
  const chips = (r: any) => Object.entries(r.calls).filter(([, v]) => (v as number) > 0) as [string, number][]
  const isCall = (p: any) => p.n === '系统把关' || /要用：/.test(p.d || '')
  const lineOpt = (d: boolean) => {
    const k = ink(d)
    return { color: COL, grid: { left: 4, right: 12, top: 12, bottom: 2, containLabel: true }, tooltip: { trigger: 'axis', ...tipStyle(d), valueFormatter: (v: any) => v + ' 次' }, xAxis: { type: 'category', data: DAY, boundaryGap: false, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t, margin: 12 } }, yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: k.l } }, axisLabel: { color: k.t } },
      series: api.value.map((x) => ({ name: x.k, type: 'line', smooth: 0.35, data: x.line, symbol: 'circle', symbolSize: 8, showSymbol: false, lineStyle: { width: 2 } })) }
  }
  const badOpt = (d: boolean) => {
    const k = ink(d)
    return { color: COL, grid: { left: 4, right: 12, top: 30, bottom: 2, containLabel: true }, legend: { top: 0, right: 0, icon: 'roundRect', itemWidth: 10, itemHeight: 10, textStyle: { color: k.t }, data: api.value.map((x) => x.f) }, tooltip: { trigger: 'axis', ...tipStyle(d), valueFormatter: (v: any) => v + ' 次' }, xAxis: { type: 'category', data: DAY, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t } }, yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: k.l } }, axisLabel: { color: k.t } },
      series: api.value.map((x) => ({ name: x.f, type: 'bar', stack: 'b', data: x.bad, barWidth: 18, itemStyle: { borderRadius: 4, borderColor: k.bg, borderWidth: 1 } })) }
  }
</script>
<style scoped lang="scss">
  @use './modules/m.scss';
  .r1 { grid-template-columns: 1fr 1fr; }
  .lst .cs { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end; em { margin: 0; } }
</style>
