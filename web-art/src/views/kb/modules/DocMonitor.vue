<!-- 一份资料的监控：向量库里存得怎样、被检索了几次、收成的知识被客服用得怎样。用模板自带的统计卡片、柱状图和 Element Plus 表格 -->
<template>
  <div v-loading="!m" class="min-h-60">
    <template v-if="m">
      <ElRow :gutter="16">
        <ElCol :span="6"><ArtStatsCard icon="ri:database-2-line" icon-style="bg-[#4f7bf7]" :count="m.vq.points" :description="`向量库里的点 · 共 ${m.chunks} 段`" /></ElCol>
        <ElCol :span="6"><ArtStatsCard icon="ri:search-eye-line" icon-style="bg-[#12a594]" :count="m.hits.search + m.hits.basis" :description="`次被检索到 · 搜资料 ${m.hits.search} · 需求卡 ${m.hits.basis}`" /></ElCol>
        <ElCol :span="6"><ArtStatsCard icon="ri:book-marked-line" icon-style="bg-[#7c5ce0]" :count="m.kb.n" :description="`段已收成知识 · 共 ${m.chunks} 段`" /></ElCol>
        <ElCol :span="6"><ArtStatsCard icon="ri:customer-service-2-line" icon-style="bg-[#e0702f]" :count="m.kb.use" :description="`次被客服用上 · 答好 ${m.kb.good}${m.kb.un ? ' · 没解决 ' + m.kb.un : ''}`" /></ElCol>
      </ElRow>

      <ElRow :gutter="16" class="mt-4">
        <ElCol :span="14">
          <ElCard shadow="never" header="近 7 天被检索次数">
            <ArtBarChart :data="m.hits.days" :x-axis-data="m.hits.dates" height="236px" bar-width="34%" :is-empty="!m.hits.days.some((x: number) => x)" />
          </ElCard>
        </ElCol>
        <ElCol :span="10">
          <ElCard shadow="never" header="向量库">
            <ElDescriptions :column="1" size="small" border>
              <ElDescriptionsItem label="状态"><ElTag :type="m.vq.ok ? 'success' : 'danger'" size="small" effect="light">{{ m.vq.ok ? '已连接 Qdrant' : m.vq.err }}</ElTag></ElDescriptionsItem>
              <ElDescriptionsItem label="集合">chunks（按资料编号 {{ m.id }} 过滤）</ElDescriptionsItem>
              <ElDescriptionsItem label="稠密向量">{{ m.vq.dim || '-' }} 维 · 智谱 embedding-3</ElDescriptionsItem>
              <ElDescriptionsItem label="稀疏向量">BM25 · jieba 分词 · IDF 由库里统计</ElDescriptionsItem>
              <ElDescriptionsItem label="入库进度"><ElProgress :percentage="pct" :stroke-width="10" :status="pct === 100 ? 'success' : 'warning'" /></ElDescriptionsItem>
              <ElDescriptionsItem label="最近被搜">{{ m.hits.last || '还没有' }}</ElDescriptionsItem>
            </ElDescriptions>
          </ElCard>
        </ElCol>
      </ElRow>

      <ElCard shadow="never" class="mt-4">
        <template #header><div class="flex-cb"><span>每一段</span><ElButton size="small" :loading="busy" @click="load"><ArtSvgIcon icon="ri:refresh-line" class="mr-1" />刷新</ElButton></div></template>
        <ElTable :data="m.rows" size="small" stripe>
          <ElTableColumn label="#" width="52"><template #default="{ row }">{{ row.i + 1 }}</template></ElTableColumn>
          <ElTableColumn prop="t" label="段落" min-width="150" show-overflow-tooltip />
          <ElTableColumn prop="cite" label="出处" min-width="120" show-overflow-tooltip />
          <ElTableColumn prop="len" label="字数" width="70" sortable />
          <ElTableColumn label="向量" width="96"><template #default="{ row }"><ElTag size="small" :type="row.vec ? 'success' : 'info'">{{ row.vec ? '已入库' : '未入库' }}</ElTag></template></ElTableColumn>
          <ElTableColumn label="关键词数" width="90"><template #default="{ row }">{{ row.terms ?? '-' }}</template></ElTableColumn>
          <ElTableColumn prop="hits" label="被检索" width="84" sortable />
          <ElTableColumn label="收成的知识" min-width="150"><template #default="{ row }"><ElLink v-if="row.kid" type="primary" @click="openKb(row.kid)">《{{ title(row.kid) }}》</ElLink><ElTag v-else size="small" type="warning">待收录</ElTag></template></ElTableColumn>
          <ElTableColumn prop="use" label="被客服用" width="90" sortable />
          <ElTableColumn label="答好率" width="110"><template #default="{ row }"><span v-if="!row.use" class="text-g-500">-</span><ElProgress v-else :percentage="Math.round((row.good / row.use) * 100)" :stroke-width="6" /></template></ElTableColumn>
        </ElTable>
      </ElCard>

      <ElCard v-if="m.hits.qs.length" shadow="never" header="最近搜到这份资料的话" class="mt-4">
        <div class="flex flex-wrap gap-2"><ElTag v-for="q in m.hits.qs" :key="q" effect="plain" round>{{ q }}</ElTag></div>
      </ElCard>
    </template>
  </div>
</template>
<script setup lang="ts">
  import { S } from '@/demo/ui.js'
  import * as L from '@/demo/live.js'
  import * as K from '@/demo/kb.js'
  import { ElMessage } from 'element-plus'
  import { openEdit } from './store'
  const p = defineProps<{ id: string }>()
  const m = ref<any>(null), busy = ref(false)
  const pct = computed(() => (m.value ? Math.round((m.value.rows.filter((r: any) => r.vec).length / Math.max(1, m.value.chunks)) * 100) : 0))
  const title = (id: string) => S.kb.find((k: any) => k.id === id)?.t || id
  const openKb = (id: string) => { const k = S.kb.find((x: any) => x.id === id); if (k) openEdit(k) }
  async function load() {
    busy.value = true
    try { m.value = await L.docMonitor(p.id) } catch (e: any) { ElMessage.error(K.why(e)) } finally { busy.value = false }
  }
  watch(() => p.id, () => { m.value = null; load() }, { immediate: true })
</script>
