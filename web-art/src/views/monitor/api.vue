<!-- 接口监控：查知识库、查订单、办理三类调用，各调了多少次、出了几次问题，每一次调用的明细 -->
<template>
  <div class="pb-6">
    <Top v-model:range="range" title="接口监控" note="客服每一步要调的接口都由系统把关，这里看调用量和出问题的次数。" />
    <ElRow :gutter="16">
      <ElCol v-for="(x, i) in api" :key="x.k" :span="8"><ArtStatsCard :data-api="x.k" :title="`${x.k} · ${x.what}`" :count="x.n" :icon="ICON[i]" :icon-style="BG[COL[i]]" :description="`${x.f} ${x.e} 次，${x.n ? '正常 ' + x.ok + '%' : '还没调过'}`" /></ElCol>
    </ElRow>
    <ElRow :gutter="16" class="mt-4">
      <ElCol :span="12"><ElCard shadow="never" class="h-full"><template #header>每天调了多少次<span class="ml-2 text-xs text-g-500">近 7 天</span></template><ArtLineChart :data="lineData" :x-axis-data="DAY" height="300px" show-legend :colors="COL" /></ElCard></ElCol>
      <ElCol :span="12"><ElCard shadow="never" class="h-full"><template #header>出问题的次数<span class="ml-2 text-xs text-g-500">没找到、越权被拦、办理没回音</span></template><ArtBarChart :data="badData" :x-axis-data="DAY" height="300px" show-legend :colors="COL" /></ElCard></ElCol>
    </ElRow>
    <ElCard shadow="never" class="mt-4">
      <template #header>最近的调用<span class="ml-2 text-xs text-g-500">每一轮对话调了哪些接口，点开看每一步的入参和结果</span></template>
      <ElTable v-if="live.on" :data="recent" max-height="420" size="small" :show-header="false" @row-click="run = $event">
        <ElTableColumn label="对话" min-width="200"><template #default="{ row }"><div class="truncate">{{ row.q || '（顾客点了确认）' }}</div><div class="text-xs text-g-500">{{ row.at.slice(5) }}</div></template></ElTableColumn>
        <ElTableColumn label="调用" min-width="220" align="right"><template #default="{ row }"><ElTag v-for="[k, v] in chips(row)" :key="k" size="small" class="ml-1.5" :type="BAD.includes(k) ? 'warning' : 'success'">{{ k }} ×{{ v }}</ElTag></template></ElTableColumn>
        <template #empty>还没有调用</template>
      </ElTable>
      <ElEmpty v-else :image-size="60" description="离线演示没有逐次明细；接上后端后，每一轮对话调了哪些接口都会列在这里。" />
    </ElCard>
    <ElDrawer :model-value="!!run" size="480" title="这一轮的接口调用" append-to-body @close="run = null"><div v-if="run"><h3 style="margin: 0 0 18px">{{ run.q }}</h3><ElTimeline><ElTimelineItem v-for="(p, i) in run.path" :key="i" :timestamp="p.d" :type="isCall(p) ? (/没有|拦|没回音|失败/.test(p.d) ? 'warning' : 'primary') : 'info'" :hollow="!isCall(p)"><b :style="{ opacity: isCall(p) ? 1 : 0.55 }">{{ p.n }}</b></ElTimelineItem></ElTimeline></div></ElDrawer>
  </div>
</template>
<script setup lang="ts">
  import { live } from '@/demo/ui.js'
  import { DAY, useApi, apiLog, usePoll } from '@/demo/stats'
  import Top from './modules/Top.vue'
  import { BG } from './modules/chart'
  defineOptions({ name: 'MonitorApi' })
  const COL = ['#4F7BF7', '#12A594', '#8B5CF6'], ICON = ['ri:search-2-line', 'ri:file-list-3-line', 'ri:hand-coin-line'], BAD = ['没找到', '越权拦下', '没回音']
  const range = ref('近 7 天'), run = ref<any>(null)
  usePoll()
  const api = useApi(range)
  const recent = computed(() => [...apiLog.value].reverse().slice(0, 40))
  const chips = (r: any) => Object.entries(r.calls).filter(([, v]) => (v as number) > 0) as [string, number][]
  const isCall = (p: any) => p.n === '系统把关' || /要用：/.test(p.d || '')
  const lineData = computed(() => api.value.map((x) => ({ name: x.k, data: x.line })))
  const badData = computed(() => api.value.map((x) => ({ name: x.f, data: x.bad, stack: 'b' })))
</script>
