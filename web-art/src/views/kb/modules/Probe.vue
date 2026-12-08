<!-- 检索测试：一次试一批问题，看每句能找到哪条；可以换一组门槛，和现在的门槛并排比，调之前先知道会多找到还是少找到 -->
<template>
  <div class="pb">
    <ElCard shadow="never" class="in">
      <template #header><div class="flex items-baseline gap-2"><b class="text-base">要试的问题</b><span class="text-xs text-g-600">一行一句</span></div></template>
      <ElInput v-model="text" type="textarea" :rows="11" placeholder="一行一句，像顾客那样说" data-act="qs" />
      <div class="my-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[12.5px]"><span class="text-g-500">填入：</span><ElLink type="primary" underline="never" data-act="asked" @click="useAsked"><ArtSvgIcon icon="ri:chat-history-line" class="mr-1" />顾客最近真问过的</ElLink><ElLink type="primary" underline="never" @click="text = STD.join('\n')"><ArtSvgIcon icon="ri:list-check-3" class="mr-1" />一组标准题</ElLink><ElLink type="primary" underline="never" @click="text = ''">清空</ElLink></div>
      <ElCard shadow="never" body-class="!p-3">
        <div class="flex items-center gap-2 text-[13px]"><ElSwitch v-model="trial" size="small" data-act="trial" />换一组门槛对比<span class="ml-auto text-[11.5px] text-g-500">现在：说法 {{ cfg.min }}{{ cfg.rmin != null ? ` · 重排 ${cfg.rmin}` : cfg.vmin != null ? ` · 意思 ${cfg.vmin}` : '' }}</span></div>
        <template v-if="trial">
          <div class="sl"><span>说法重合门槛</span><ElSlider v-model="tmin" :min="0.1" :max="1" :step="0.05" :show-tooltip="false" /><b>{{ tmin.toFixed(2) }}</b></div>
          <div v-if="cfg.rmin != null" class="sl"><span>重排分门槛</span><ElSlider v-model="trmin" :min="0.02" :max="0.9" :step="0.01" :show-tooltip="false" /><b>{{ trmin.toFixed(2) }}</b></div>
          <div v-else-if="cfg.vmin != null" class="sl"><span>意思相近门槛</span><ElSlider v-model="tvmin" :min="0.2" :max="0.9" :step="0.02" :show-tooltip="false" /><b>{{ tvmin.toFixed(2) }}</b></div>
          <p class="m-0 mt-2 text-[11.5px] text-g-500">只在这里试，不改客服正在用的门槛；试好了去画布「配置」里改。</p>
        </template>
      </ElCard>
      <ElButton type="primary" size="large" class="mt-3 w-full" :loading="busy" :disabled="!qs.length || !live.on" data-act="run" @click="run"><ArtSvgIcon icon="ri:play-line" class="mr-1" />试这 {{ qs.length }} 句</ElButton>
      <p v-if="!live.on" class="m-0 mt-2 text-center text-xs text-[var(--el-color-warning)]">离线演示试不了，要连上后端</p>
      <div v-if="hist.length" class="mt-4"><div class="mb-1 text-xs text-g-500">最近试过</div><ElButton v-for="h in hist" :key="h.at" text :type="res === h.res ? 'primary' : undefined" class="!ml-0 !flex !h-auto w-full !justify-start gap-2 !py-1.5" @click="res = h.res"><b>{{ h.at }}</b><span>{{ h.n }} 句，找到 {{ h.got }}{{ h.tg != null ? ` → ${h.tg}` : '' }}</span></ElButton></div>
    </ElCard>

    <div v-if="res" class="out">
      <div class="grid grid-cols-3 gap-4">
        <ArtStatsCard icon="ri:search-eye-line" icon-style="bg-[#4f7bf7]" title="找到资料的" :count="hit(res.now)" :description="`/ ${res.now.length} 句`" />
        <ArtStatsCard icon="ri:question-line" icon-style="bg-[#e8603c]" title="一条都没找到的" :count="res.now.length - hit(res.now)" description="句 · 客服会直说资料里没有" />
        <ArtStatsCard v-if="res.trial" icon="ri:equalizer-line" icon-style="bg-[#8a5cf6]" title="换门槛以后" :count="hit(res.trial)" :description="`/ ${res.trial.length} 句 · 多找到 ${gain.length} · 少找到 ${loss.length} · 换了别的 ${swap.length}`" />
        <ArtStatsCard v-else icon="ri:bar-chart-2-line" icon-style="bg-[#0c9f8a]" title="平均最高分" :count="avg === '-' ? undefined : Number(avg)" :decimals="2" :description="avg === '-' ? '没有可算的句子' : '每句排第一的那条的分数'" />
      </div>
      <ElCard shadow="never">
        <template #header><div class="flex flex-wrap items-baseline gap-x-2"><b class="text-base">每句的结果</b><span class="text-xs text-g-600">{{ res.trial ? `左边是现在的门槛（说法 ${res.min}），右边是试用门槛（说法 ${res.tmin}${res.trmin != null ? ' · 重排 ' + res.trmin : res.tvmin != null ? ' · 意思 ' + res.tvmin : ''}）` : '排第一的那条和它的分数' }}</span>
          <ElSegmented v-if="res.trial" v-model="only" :options="['全部', '有变化的']" size="small" class="ml-auto" /></div></template>
        <ElTable :data="rows" size="small" :row-class-name="({ row }: any) => (res.trial && diff(idx(row)) ? 'warning-row' : '')">
          <ElTableColumn label="顾客问" min-width="150"><template #default="{ row }"><span :data-q="row.q">{{ row.q }}</span></template></ElTableColumn>
          <ElTableColumn label="现在找到" min-width="170"><template #default="{ row }"><div class="flex flex-wrap gap-1"><ElTag v-for="u in row.used" :key="u.id" size="small" class="cursor-pointer" @click="openKb(u.id)">{{ u.t }}</ElTag><ElTag v-if="!row.used.length" size="small" type="warning" effect="plain">没找到</ElTag></div></template></ElTableColumn>
          <ElTableColumn v-if="res.trial" label="换门槛后" min-width="170"><template #default="{ row }"><div class="flex flex-wrap gap-1"><ElTag v-for="u in res.trial[idx(row)].used" :key="u.id" size="small" :type="row.used.some((x: any) => x.id === u.id) ? 'primary' : 'success'" class="cursor-pointer" @click="openKb(u.id)">{{ u.t }}</ElTag><ElTag v-if="!res.trial[idx(row)].used.length" size="small" type="warning" effect="plain">没找到</ElTag></div></template></ElTableColumn>
          <ElTableColumn v-else :label="`最高分（说法 / ${res.rerank ? '重排' : '意思'}）`" min-width="170"><template #default="{ row }"><template v-if="row.top">{{ row.top.lex.toFixed(2) }} / {{ sem(row.top) != null ? sem(row.top).toFixed(2) : '-' }}<div class="truncate text-[11.5px] text-g-500">《{{ row.top.t }}》</div></template><template v-else>-</template></template></ElTableColumn>
          <ElTableColumn label="" width="90"><template #default="{ row }"><ElLink v-if="!row.used.length" type="primary" underline="never" @click="openEdit(null, row.q)">补成一条</ElLink></template></ElTableColumn>
        </ElTable>
      </ElCard>
    </div>
    <ElCard v-else shadow="never"><ElEmpty description="还没试：左边填一批问题点“试”。改了知识、调门槛之前都可以来这里跑一遍，看哪些句子能找到、哪些找不到。" /></ElCard>
  </div>
</template>
<script setup lang="ts">
  import { S, live } from '@/demo/ui.js'
  import * as L from '@/demo/live.js'
  import * as K from '@/demo/kb.js'
  import { ElMessage } from 'element-plus'
  import { openEdit } from './store'
  const STD = ['怎么改无线密码', '路由器没网了', '红灯一直亮', '卧室信号不好', '几天能退', '来客人了怎么连网', '上门安装收钱吗', '坏了能保修吗', '换货运费谁出', '子路由亮黄灯', '120 平买哪个', '能开发票吗']
  const text = ref(STD.join('\n')), busy = ref(false), res = ref<any>(null), only = ref('全部')
  const cfg = ref<any>({ min: S.cfg?.min ?? 0.5, vmin: null })
  if (live.on) L.cfgNow().then((c: any) => (cfg.value = c)).catch(() => {})
  const trial = ref(false), tmin = ref(0.5), tvmin = ref(0.52), trmin = ref(0.15)
  watch(trial, (v) => { if (v) { tmin.value = cfg.value.min ?? 0.5; tvmin.value = cfg.value.vmin ?? 0.52; trmin.value = cfg.value.rmin ?? 0.15 } })
  const sem = (t: any) => (t.rr != null ? t.rr : t.vec || null)   // 有重排分看重排分，否则看意思相近度
  const qs = computed(() => [...new Set(text.value.split('\n').map((x) => x.trim()).filter(Boolean))].slice(0, 40))
  const hit = (l: any[]) => l.filter((r) => r.used.length).length
  const avg = computed(() => { const l = res.value.now.filter((r: any) => r.top); return l.length ? (l.reduce((a: number, r: any) => a + Math.max(r.top.lex, sem(r.top) || 0), 0) / l.length).toFixed(2) : '-' })
  const ids = (r: any) => r.used.map((u: any) => u.id).join(',')
  const diff = (i: number) => ids(res.value.now[i]) !== ids(res.value.trial[i])
  const gain = computed(() => res.value.now.filter((r: any, i: number) => !r.used.length && res.value.trial[i].used.length))
  const loss = computed(() => res.value.now.filter((r: any, i: number) => r.used.length && !res.value.trial[i].used.length))
  const swap = computed(() => res.value.now.filter((r: any, i: number) => r.used.length && res.value.trial[i].used.length && diff(i)))
  const idx = (r: any) => res.value.now.indexOf(r)
  const rows = computed(() => (res.value.trial && only.value === '有变化的' ? res.value.now.filter((_: any, i: number) => diff(i)) : res.value.now))
  const openKb = (id: string) => { const k = S.kb.find((x: any) => x.id === id); if (k) openEdit(k) }

  // 最近几次结果记在这个浏览器里，方便来回对比
  const HK = 'kb-probe-hist'
  const hist = ref<any[]>(JSON.parse(localStorage.getItem(HK) || '[]'))
  async function useAsked() {
    try { const l = await L.kbAsked(); if (!l.length) return ElMessage.info('顾客还没问过问题'); text.value = l.join('\n') } catch (e: any) { ElMessage.error(K.why(e)) }
  }
  async function run() {
    busy.value = true
    try {
      res.value = await L.kbBatch(qs.value, trial.value ? { min: tmin.value, vmin: cfg.value.vmin != null ? tvmin.value : undefined, rmin: cfg.value.rmin != null ? trmin.value : undefined } : undefined)
      only.value = '全部'
      const d = new Date(), at = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`
      hist.value = [{ at, n: res.value.now.length, got: hit(res.value.now), tg: res.value.trial ? hit(res.value.trial) : null, res: res.value }, ...hist.value].slice(0, 6)
      try { localStorage.setItem(HK, JSON.stringify(hist.value)) } catch {}
    } catch (e: any) { ElMessage.error('试不了：' + K.why(e)) } finally { busy.value = false }
  }
</script>
<style scoped lang="scss">
  .pb { display: grid; grid-template-columns: 340px minmax(0, 1fr); gap: 16px; align-items: start; }
  .in { position: sticky; top: 12px; }
  .sl { display: grid; grid-template-columns: 84px 1fr 36px; gap: 10px; align-items: center; margin-top: 8px; font-size: 12px; b { font-weight: 500; text-align: right; } }
  .out { display: flex; flex-direction: column; gap: 14px; min-width: 0; }
  :deep(.warning-row) { --el-table-tr-bg-color: var(--el-color-warning-light-9); }
</style>
