<!-- 问答监控：顾客问了多少、AI 自己解决了多少、转人工和没答上的走势、什么时候问得多、正在发生的对话 -->
<template>
  <div class="pb-6">
    <Top v-model:range="range" title="问答监控" />
    <ElRow :gutter="16">
      <ElCol v-for="k in kpi" :key="k.t" :span="6"><ArtStatsCard :title="k.t" :count="k.n" :icon="k.icon" :icon-style="BG[k.color]" :description="k.good ? `占 ${k.pct}%，${k.diff ? `比昨天${k.diff > 0 ? '多' : '少'} ${Math.abs(k.diff)} 个百分点` : '和昨天持平'}` : `${range}的对话次数`" /></ElCol>
    </ElRow>
    <ElRow :gutter="16" class="mt-4">
      <ElCol :span="16"><ElCard shadow="never" class="h-full"><template #header>顾客的话去了哪<span class="ml-2 text-xs text-g-500">从哪进来，想做什么，最后怎么样</span></template><div class="h-90"><Echart :option="sankeyOpt" /></div></ElCard></ElCol>
      <ElCol :span="8"><ElCard shadow="never" class="h-full"><template #header>正在发生<span class="ml-2 text-xs text-g-500">点一条，看每一步</span></template>
        <ElTable :data="feed" height="360" size="small" :show-header="false" @row-click="run = $event">
          <ElTableColumn label="对话" min-width="150"><template #default="{ row }"><div class="truncate">{{ row.q }}</div><div class="text-xs text-g-500">{{ row.at }}，走了 {{ row.path.length }} 步</div></template></ElTableColumn>
          <ElTableColumn label="结果" width="86" align="right"><template #default="{ row }"><ElTag size="small" :type="tg(row.res)">{{ row.res || '进行中' }}</ElTag></template></ElTableColumn>
          <template #empty>还没有对话</template>
        </ElTable></ElCard></ElCol>
    </ElRow>
    <ElRow :gutter="16" class="mt-4">
      <ElCol :span="10"><ElCard shadow="never" class="h-full"><template #header>转人工和没答上的占比<span class="ml-2 text-xs text-g-500">近 7 天，单位 %</span></template><ArtLineChart :data="trendData" :x-axis-data="DAY" height="240px" show-legend :colors="['#EE7B3C', '#4F7BF7']" show-area-color /></ElCard></ElCol>
      <ElCol :span="8"><ElCard shadow="never" class="h-full"><template #header>什么时候问得多<span class="ml-2 text-xs text-g-500">七天，按小时</span></template><div class="h-60"><Echart :option="heatOpt" /></div></ElCard></ElCol>
      <ElCol :span="6"><ElCard shadow="never" class="h-full"><template #header>顾客习惯<span class="ml-2 text-xs text-g-500">只看整体，不看个人</span></template>
        <div v-for="x in prefs" :key="x[0]" class="mb-2"><div class="mb-1 text-xs text-g-700">{{ x[0] }}</div><ElProgress :percentage="(x[1] / Math.max(1, ...prefs.map((p) => p[1]))) * 100" :format="() => `${x[1]}`" /></div>
        <ElAlert type="warning" :closable="false" show-icon :title="tip" /></ElCard></ElCol>
    </ElRow>
    <ElDrawer :model-value="!!run" size="420" title="这次对话走过的每一步" append-to-body @close="run = null"><div v-if="run"><h3 style="margin: 0 0 18px">{{ run.q }}</h3><ElTimeline><ElTimelineItem v-for="(p, i) in run.path" :key="i" :timestamp="p.d" type="primary" :hollow="i < run.path.length - 1"><b>{{ p.n }}</b></ElTimelineItem></ElTimeline><ElTag size="large">{{ run.res || '进行中' }}</ElTag></div></ElDrawer>
  </div>
</template>
<script setup lang="ts">
  import { S, live } from '@/demo/ui.js'
  import { useStats, DAY, prefs, opt, usePoll } from '@/demo/stats'
  import Echart from './modules/Echart.vue'
  import Top from './modules/Top.vue'
  import { ink, tipStyle, BG } from './modules/chart'
  defineOptions({ name: 'MonitorQa' })
  const range = ref('近 7 天'), run = ref<any>(null)
  usePoll()
  const RES: Record<string, string> = { 'AI 答好': '已回答', 'AI 办好': '已办好', 转人工: '转人工', 没答上: '没资料', 等确认: '等确认', 没办: '没办' }
  const feed = computed(() => (live.on ? [...opt.log].reverse().slice(0, 30).map((r: any) => ({ id: r.id, q: r.q, at: r.at.slice(5), path: r.path, res: RES[r.out] || r.out })) : S.runs.slice(0, 30)))
  const { kpi, sankey, trend, heat } = useStats(range)
  const tg = (r: string) => (/已回答|已办好/.test(r) ? 'success' : /人工|核对/.test(r) ? 'warning' : /没资料|拦下/.test(r) ? 'info' : 'primary')
  const tip = computed(() => `${[...prefs.value].sort((a, b) => b[1] - a[1])[0][0]}最多，${[...prefs.value].sort((a, b) => a[1] - b[1])[0][0]}最少。`)
  const sankeyOpt = (d: boolean) => {
    const c: Record<string, string> = { 'AI 答好': '#4F7BF7', 'AI 办好': '#12A594', 转人工: ink(d).o, 没答上: '#7C88A6' }
    const val = (nm: string) => { const i = sankey.value.links.filter((l) => l.target === nm), o = sankey.value.links.filter((l) => l.source === nm); return (i.length ? i : o).reduce((s, l) => s + l.value, 0) }
    return { tooltip: { trigger: 'item', ...tipStyle(d), formatter: (p: any) => (p.dataType === 'edge' ? `${p.data.source} 到 ${p.data.target}：<b>${p.data.value}</b> 次` : `${p.name}：<b>${val(p.name)}</b> 次`) },
      series: [{ type: 'sankey', left: 8, right: 118, top: 12, bottom: 12, nodeWidth: 13, nodeGap: 15, layoutIterations: 64, draggable: false, emphasis: { focus: 'adjacency' }, lineStyle: { color: 'gradient', opacity: 0.3, curveness: 0.52 }, label: { color: ink(d).hi, fontSize: 12.5, formatter: (p: any) => `${p.name}  {v|${val(p.name)}}`, rich: { v: { color: ink(d).t, fontSize: 12 } } },
        data: sankey.value.names.map((x) => ({ name: x, itemStyle: { color: c[x] || (['直接打字', '点订单卡片', '点快捷问题'].includes(x) ? '#9DB5FB' : '#6E90F9'), borderWidth: 0, borderRadius: 5 } })), links: sankey.value.links }] }
  }
  const trendData = computed(() => Object.entries(trend.value).map(([name, data]) => ({ name, data })))
  const heatOpt = (d: boolean) => {
    const k = ink(d)
    return { grid: { left: 4, right: 6, top: 6, bottom: 2, containLabel: true }, tooltip: { ...tipStyle(d), formatter: (p: any) => `${DAY[p.value[1]]} ${p.value[0]} 点：<b>${p.value[2]}</b> 次` }, xAxis: { type: 'category', data: Array.from({ length: 24 }, (_, i) => i), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t, interval: 3, formatter: '{value} 点' } }, yAxis: { type: 'category', data: DAY, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: k.t } }, visualMap: { show: false, min: 0, max: 20, inRange: { color: d ? ['#1d2233', '#2b4bb0', '#4F7BF7', '#a9c0ff'] : ['#eef3ff', '#b9ccff', '#6E90F9', '#2f55d4'] } }, series: [{ type: 'heatmap', data: heat.value, itemStyle: { borderColor: k.bg, borderWidth: 3, borderRadius: 6 } }] }
  }
</script>
