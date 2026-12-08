<!-- 运行时调试面板（给开发者）：每一轮按节点分段的瀑布图，节点下面是这一步里调模型、看图、查资料、调工具、回话核对的每一次；
     点任一行看原样的输入输出：发给模型的系统提示和对话、模型回的工具调用和 token、每条资料的两种分数和门槛、工具入参和结果、核对的出处比例 -->
<template>
  <ElCard class="dev" shadow="never">
    <div class="hd">
      <div class="tl"><ArtSvgIcon icon="ri:bug-line" /><b>运行时调试</b><span v-if="live.on">线程 {{ S.thread }}</span></div>
      <ElTabs class="tabs" :model-value="cur?.id" @tab-change="(id: any) => pick(turns.find((t) => t.id === id))">
        <ElTabPane v-for="(t, i) in turns" :key="t.id" :name="t.id"><template #label><span :title="t.q"><ArtSvgIcon v-if="!t.done" icon="ri:loader-4-line" class="animate-spin" /> {{ turns.length - i }}. {{ t.q.slice(0, 12) }}{{ t.q.length > 12 ? '…' : '' }}</span></template></ElTabPane>
      </ElTabs>
      <ElButton size="small" data-act="simple" @click="$emit('close')"><ArtSvgIcon icon="ri:contract-left-right-line" class="mr-1" />简洁版</ElButton>
    </div>
    <ElEmpty v-if="!live.on" class="emp" :image-size="40" description="详细链路要接上后端（双击 启动.bat 起的服务）才有；离线演示只有简洁版。" />
    <ElEmpty v-else-if="!cur" class="emp" :image-size="40" description="顾客说一句，这里按节点列出这一轮的每一次模型调用、检索、工具调用和核对。" />
    <template v-else>
      <div class="kv">
        <ElDescriptions :column="4" direction="vertical" size="small" border>
          <ElDescriptionsItem label="总耗时">{{ fmt(cur.ms ?? Date.now() - cur.t0 * 1000) }}</ElDescriptionsItem>
          <ElDescriptionsItem label="节点">{{ spans.length }}</ElDescriptionsItem>
          <ElDescriptionsItem label="调模型">{{ count('llm') + count('vision') }} 次</ElDescriptionsItem>
          <ElDescriptionsItem label="token 入 / 出">{{ tok.i }} / {{ tok.o }}</ElDescriptionsItem>
          <ElDescriptionsItem label="查资料">{{ count('search') }} 次</ElDescriptionsItem>
          <ElDescriptionsItem label="工具">{{ count('tool') }} 次</ElDescriptionsItem>
          <ElDescriptionsItem label="拦下 / 退回"><ElText :type="blocked ? 'danger' : undefined">{{ blocked }}</ElText></ElDescriptionsItem>
          <ElDescriptionsItem v-if="cur.error" label="出错"><ElText type="danger">{{ cur.error }}</ElText></ElDescriptionsItem>
        </ElDescriptions>
        <ElButton class="cp" link type="primary" title="复制这一轮的完整轨迹 JSON" @click="copy(cur)"><ArtSvgIcon icon="ri:file-copy-line" />JSON</ElButton>
      </div>
      <div class="main">
        <div class="wf">
          <ElTable :data="rows" size="small" row-key="key" :row-class-name="({ row: r }: any) => `${r.lv ? 'ev' : 'sp'} ${r.cls} ${sel == r.key ? 'on' : ''}`" @row-click="(r: any) => (sel = r.key)">
            <ElTableColumn min-width="48"><template #default="{ row: r }"><div class="rw lb" :data-row="r.key" @click="sel = r.key"><ArtSvgIcon class="ic" :icon="r.icon" /><b>{{ r.title }}</b><ElTag v-if="r.tag" size="small" :type="TT[r.tagc] as any">{{ r.tag }}</ElTag></div></template></ElTableColumn>
            <ElTableColumn min-width="52"><template #header><div class="ax"><span v-for="x in ticks" :key="x" :style="{ left: (x / total) * 100 + '%' }">{{ fmt(x) }}</span></div></template><template #default="{ row: r }"><div class="tr"><div class="bar" :style="bar(r)"></div></div></template></ElTableColumn>
            <ElTableColumn width="66" align="right"><template #default="{ row: r }"><ElText size="small" type="info">{{ r.ms == null ? '' : fmt(r.ms) }}</ElText></template></ElTableColumn>
          </ElTable>
          <div v-if="!cur.done" class="run"><ArtSvgIcon icon="ri:loader-4-line" class="spin" />还在跑……</div>
        </div>
        <ElScrollbar class="dt">
          <template v-if="row">
            <h4><ArtSvgIcon class="ic" :icon="row.icon" :class="row.cls" />{{ row.title }}</h4>
            <!-- 节点 -->
            <template v-if="!row.lv">
              <div class="sec"><ElText tag="b" size="small" class="lab">这一步做了什么</ElText>
                <ElTimeline v-if="row.d.steps.length" class="tlv"><ElTimelineItem v-for="(s, i) in row.d.steps" :key="i" :type="s.k == '拦下' ? 'danger' : 'primary'" hollow>{{ s.d }}</ElTimelineItem></ElTimeline>
                <ElText v-else type="info" size="small">（没有记步骤）</ElText></div>
              <div v-if="row.d.wait" class="sec"><ElText tag="b" size="small" class="lab">停下等待</ElText><pre>{{ js(row.d.wait) }}</pre></div>
              <div v-if="row.d.writes.length" class="sec"><ElText tag="b" size="small" class="lab">往对话里写了 {{ row.d.writes.length }} 条</ElText><div v-for="(m, i) in row.d.writes" :key="i" class="msg"><ElTag size="small" :type="(MT[m.type] || 'info') as any">{{ TY[m.type] || m.type }}{{ m.name ? ' · ' + m.name : '' }}</ElTag><pre>{{ m.raw_calls ? js(m.raw_calls) : m.text || '（空）' }}</pre></div></div>
              <div v-if="Object.keys(row.d.set).length" class="sec"><ElText tag="b" size="small" class="lab">状态变化</ElText><pre>{{ js(row.d.set) }}</pre></div>
            </template>
            <!-- 调模型 -->
            <template v-else-if="row.d.kind == 'llm'">
              <ElDescriptions :column="3" direction="vertical" size="small" border>
                <ElDescriptionsItem label="模型">{{ row.d.model }}</ElDescriptionsItem><ElDescriptionsItem label="发散程度">{{ row.d.temp }}</ElDescriptionsItem><ElDescriptionsItem label="耗时">{{ fmt(row.d.ms) }}</ElDescriptionsItem>
                <ElDescriptionsItem label="token 入 / 出">{{ row.d.usage?.input_tokens ?? '—' }} / {{ row.d.usage?.output_tokens ?? '—' }}</ElDescriptionsItem><ElDescriptionsItem label="结束原因">{{ row.d.finish || '—' }}</ElDescriptionsItem><ElDescriptionsItem label="可用工具">{{ row.d.tools.length }} 个</ElDescriptionsItem>
              </ElDescriptions>
              <div class="sec"><ElText tag="b" size="small" class="lab">模型回的（原样）</ElText><pre v-if="row.d.out?.calls" class="hi">{{ js(row.d.out.calls) }}</pre><pre v-else class="hi">{{ row.d.out?.text || row.d.error || '（空）' }}</pre></div>
              <ElCollapse v-model="openNames" class="sec">
                <ElCollapseItem :title="`系统提示 + 系统放进去的上下文（${row.d.system.length} 字）`" name="sys"><pre class="ctx" v-html="ctxHtml(row.d.system)"></pre></ElCollapseItem>
                <ElCollapseItem :title="`发过去的对话（${row.d.input.length} 条${row.d.skipped ? `，更早的 ${row.d.skipped} 条省略` : ''}）`" name="inp"><div v-for="(m, i) in row.d.input" :key="i" class="msg"><ElTag size="small" :type="(MT[m.type] || 'info') as any">{{ TY[m.type] || m.type }}{{ m.name ? ' · ' + m.name : '' }}</ElTag><pre>{{ m.calls ? js(m.calls) : m.text || '（空）' }}</pre></div></ElCollapseItem>
              </ElCollapse>
            </template>
            <!-- 查资料 -->
            <template v-else-if="row.d.kind == 'search'">
              <ElDescriptions :column="3" direction="vertical" size="small" border>
                <ElDescriptionsItem label="谁在查">{{ row.d.why }}</ElDescriptionsItem><ElDescriptionsItem label="查的话">「{{ row.d.q }}」</ElDescriptionsItem><ElDescriptionsItem label="门槛">说法 ≥ {{ row.d.min }}{{ row.d.rerank ? ` 或 重排 ≥ ${row.d.rmin}` : row.d.vector ? ` 或 意思 ≥ ${row.d.vmin}` : '（没有向量）' }}</ElDescriptionsItem>
                <ElDescriptionsItem label="最多取">{{ row.d.topk }} 条</ElDescriptionsItem><ElDescriptionsItem label="耗时">{{ fmt(row.d.ms) }}</ElDescriptionsItem>
              </ElDescriptions>
              <div class="sec"><ElText tag="b" size="small" class="lab">每条资料的分数（前 8）</ElText>
                <ElCard v-for="x in row.d.rows" :key="x.id" class="sc" :class="{ hit: row.d.used.includes(x.t), off: !x.on }" :shadow="row.d.used.includes(x.t) ? 'always' : 'never'">
                  <div class="th"><b>{{ x.t }}</b><ElTag v-if="!x.on" size="small" type="info">已停用</ElTag><ElTag v-if="row.d.used.includes(x.t) || x.hit" size="small" :type="row.d.used.includes(x.t) ? 'success' : 'info'" effect="plain" class="ml-auto">{{ row.d.used.includes(x.t) ? '用上' : '够格没取' }}</ElTag></div>
                  <div class="bs"><span class="bl">说法</span><ElProgress :percentage="pct(x.lex)" :stroke-width="8" :color="x.lex >= row.d.min ? '#12a594' : '#b6bfd3'" :format="() => `${x.lex.toFixed(2)} · 门槛 ${row.d.min}`" /></div>
                  <div v-if="row.d.vector" class="bs"><span class="bl">意思</span><ElProgress :percentage="pct(x.vec)" :stroke-width="8" :color="!row.d.rerank && x.vec >= row.d.vmin ? '#12a594' : '#b6bfd3'" :format="() => Number(x.vec).toFixed(2) + (row.d.rerank ? '' : ` · 门槛 ${row.d.vmin}`)" /></div>
                  <div v-if="row.d.vector && x.bm25 != null" class="bs"><span class="bl">关键词</span><ElProgress :percentage="pct(x.bm25 / Math.max(1, ...row.d.rows.map((y: any) => y.bm25 || 0)))" :stroke-width="8" color="#b6bfd3" :format="() => Number(x.bm25).toFixed(1)" /></div>
                  <div v-if="row.d.rerank" class="bs"><span class="bl">重排</span><ElProgress :percentage="x.rr != null ? pct(x.rr) : 0" :stroke-width="8" :color="x.rr != null && x.rr >= row.d.rmin ? '#12a594' : '#b6bfd3'" :format="() => (x.rr != null ? Number(x.rr).toFixed(2) + ` · 门槛 ${row.d.rmin}` : x.on ? '没进候选' : '过滤')" /></div>
                </ElCard>
                <ElText type="info" size="small" class="mut">说法＝和资料的问法、标题有多少字面重合；意思＝向量相似度；关键词＝BM25 分（jieba 分词，Qdrant 稀疏向量，条形按这几条里最高的算）。{{ row.d.rerank ? '三路名次用 RRF 融合取前几条做候选、停用的过滤掉，再由重排模型打相关分；说法或重排过门槛算找到' : '过一条门槛就算找到' }}，按分数取前 {{ row.d.topk }} 条。</ElText></div>
            </template>
            <!-- 工具 -->
            <template v-else-if="row.d.kind == 'tool'">
              <ElDescriptions :column="3" direction="vertical" size="small" border>
                <ElDescriptionsItem label="工具">{{ row.d.name }}</ElDescriptionsItem><ElDescriptionsItem label="系统把关"><ElTag size="small" :type="TT[row.tagc] as any">{{ row.d.verdict }}</ElTag></ElDescriptionsItem><ElDescriptionsItem v-if="row.d.ms != null" label="耗时">{{ fmt(row.d.ms) }}</ElDescriptionsItem>
              </ElDescriptions>
              <div v-if="row.d.why && row.d.why.length" class="sec"><ElText tag="b" size="small" class="lab">为什么</ElText><ElTimeline class="tlv"><ElTimelineItem v-for="w in row.d.why" :key="w" hollow>{{ w }}</ElTimelineItem></ElTimeline></div>
              <div class="sec"><ElText tag="b" size="small" class="lab">入参（模型给的）</ElText><pre>{{ js(row.d.args) }}</pre></div>
              <div class="sec"><ElText tag="b" size="small" class="lab">结果（回给模型的）</ElText><pre class="hi">{{ js(row.d.result) }}</pre></div>
            </template>
            <!-- 回话核对 -->
            <template v-else-if="row.d.kind == 'check'">
              <ElDescriptions :column="3" direction="vertical" size="small" border>
                <ElDescriptionsItem label="结论"><ElTag size="small" :type="TT[row.tagc] as any">{{ row.d.verdict }}</ElTag></ElDescriptionsItem><ElDescriptionsItem v-if="row.d.g != null" label="有出处的比例">{{ Math.round(row.d.g * 100) }}%（门槛 {{ Math.round(row.d.need * 100) }}%）</ElDescriptionsItem><ElDescriptionsItem v-if="row.d.tries != null" label="第几次核对">{{ row.d.tries + 1 }}</ElDescriptionsItem>
              </ElDescriptions>
              <div v-if="row.d.g != null" class="sec"><ElText tag="b" size="small" class="lab">有出处的比例</ElText><ElProgress :percentage="pct(row.d.g)" :stroke-width="12" :color="row.d.g >= row.d.need ? '#12a594' : '#b6bfd3'" :format="() => `${Math.round(row.d.g * 100)}% · 门槛 ${Math.round(row.d.need * 100)}%`" /><ElText type="info" size="small" class="mut">{{ row.d.long ? '' : '回复不到 40 字，不按比例卡；' }}{{ row.d.ask ? '回复在追问，不按比例卡；' : '' }}比例按两字片段在【参考资料】和这一轮记录里找得到的算。</ElText></div>
              <div v-if="row.d.tokens" class="sec"><ElText tag="b" size="small" class="lab">单号、金额、天数</ElText><p><ElTag v-for="t in row.d.tokens" :key="t" class="tkn" size="small" :type="row.d.bad.includes(t) ? 'danger' : 'success'">{{ t }}</ElTag><ElText v-if="!row.d.tokens.length" type="info" size="small">回复里没有</ElText></p></div>
              <div v-if="row.d.claim" class="sec"><ElText tag="b" size="small" class="lab">还没办却说</ElText><ElAlert type="error" :closable="false" :title="`“${row.d.claim}”`" /></div>
              <div class="sec"><ElText tag="b" size="small" class="lab">被核对的回复</ElText><pre>{{ row.d.reply }}</pre></div>
            </template>
            <!-- 看图 -->
            <template v-else-if="row.d.kind == 'vision'">
              <ElDescriptions :column="2" direction="vertical" size="small" border>
                <ElDescriptionsItem label="模型">{{ row.d.model }}</ElDescriptionsItem><ElDescriptionsItem label="图片">{{ row.d.file }}</ElDescriptionsItem><ElDescriptionsItem label="耗时">{{ fmt(row.d.ms) }}</ElDescriptionsItem><ElDescriptionsItem label="认成">{{ row.d.out }}</ElDescriptionsItem>
              </ElDescriptions>
              <div class="sec"><ElText tag="b" size="small" class="lab">模型原样回的</ElText><pre class="hi">{{ row.d.raw }}</pre></div>
              <ElCollapse v-model="openNames" class="sec"><ElCollapseItem title="看图提示" name="vp"><pre>{{ row.d.prompt }}</pre></ElCollapseItem></ElCollapse>
            </template>
            <ElCollapse v-model="openNames" class="sec raw"><ElCollapseItem title="原始 JSON" name="raw"><pre>{{ js(row.d) }}</pre></ElCollapseItem></ElCollapse>
          </template>
          <ElEmpty v-else :image-size="40" description="点左边一行看详情" />
        </ElScrollbar>
      </div>
    </template>
  </ElCard>
</template>
<script setup lang="ts">
  import { ElMessage } from 'element-plus'
  import { S, live } from '@/demo/ui.js'
  defineEmits(['close'])
  const TY: Record<string, string> = { human: '顾客', ai: '客服', tool: '工具结果', system: '系统', remove: '删掉一条' }
  const KC: Record<string, string> = { 模型: 'm', 代码: 'c', 人: 'h' }
  const NI: Record<string, string> = { agent: 'ri:sparkling-2-line', guard: 'ri:shield-keyhole-line', check: 'ri:checkbox-multiple-line', confirm: 'ri:checkbox-circle-line', do: 'ri:send-plane-line', human: 'ri:user-voice-line', __interrupt__: 'ri:pause-circle-line', __error__: 'ri:error-warning-line' }
  const EI: Record<string, string> = { llm: 'ri:brain-line', vision: 'ri:eye-line', search: 'ri:search-2-line', tool: 'ri:tools-line', check: 'ri:scales-3-line' }
  const TT: Record<string, string> = { r: 'danger', g: 'success', b: 'primary' }
  const MT: Record<string, string> = { human: 'warning', ai: 'primary', tool: 'success' }
  const openNames = ref<string[]>(['sys'])
  const pct = (v: number) => Math.min(100, Math.max(0, v * 100))
  const turns = ref<any[]>([]), pinned = ref(''), sel = ref('')
  const cur = computed(() => turns.value.find((t) => t.id === pinned.value) || turns.value[0])
  const spans = computed<any[]>(() => (cur.value ? cur.value.spans.filter((s: any) => s.node !== '__interrupt__' || s.wait) : []))
  const evs = computed(() => spans.value.flatMap((s: any) => s.events))
  const count = (k: string) => evs.value.filter((e: any) => e.kind === k).length
  const tok = computed(() => evs.value.reduce((a: any, e: any) => ({ i: a.i + (e.usage?.input_tokens || 0), o: a.o + (e.usage?.output_tokens || 0) }), { i: 0, o: 0 }))
  const bad = (e: any) => /拦下|出错|没回音|没有单子/.test(e.verdict || '') || (e.kind === 'check' && e.verdict !== '通过')
  const blocked = computed(() => evs.value.filter(bad).length)
  const total = computed(() => Math.max(1, cur.value ? (cur.value.ms ?? Date.now() - cur.value.t0 * 1000) : 1))
  const ticks = computed(() => { const st = [50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000].find((x) => total.value / x <= 5) || 30000; return Array.from({ length: Math.floor(total.value / st) + 1 }, (_, i) => i * st) })
  const fmt = (ms: number) => (ms == null ? '' : ms < 1000 ? Math.round(ms) + ' ms' : (ms / 1000).toFixed(ms < 10000 ? 2 : 1) + ' s')
  const js = (x: any) => JSON.stringify(x, null, 2)
  const esc = (t: string) => t.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c] as string)
  const ctxHtml = (t: string) => esc(t).replace(/【[^】]+】/g, (m) => `<b class="sx">${m}</b>`)
  function evTitle(e: any) {
    if (e.kind === 'llm') return `调模型 ${e.model}`
    if (e.kind === 'vision') return `看图 ${e.model}`
    if (e.kind === 'search') return `查资料「${e.q.length > 16 ? e.q.slice(0, 16) + '…' : e.q}」`
    if (e.kind === 'tool') return `工具 ${e.name}(${Object.values(e.args || {}).join(', ')})`
    return '回话核对'
  }
  function evTag(e: any) {
    if (e.kind === 'llm') return e.error ? ['出错', 'r'] : e.out?.calls ? [`要用 ${e.out.calls.map((c: any) => c.name).join('、')}`, 'b'] : ['写回复', 'b']
    if (e.kind === 'search') return e.used.length ? [`用上 ${e.used.length} 条`, 'g'] : ['没找到', 'r']
    if (e.kind === 'vision') return [e.out || '', 'b']
    return [e.verdict, bad(e) ? 'r' : 'g']
  }
  const rows = computed(() => spans.value.flatMap((s: any, i: number) => {
    const k = KC[s.kind] || 'c', red = s.steps.some((x: any) => x.k === '拦下')
    return [{ key: `s${i}`, lv: 0, d: s, title: s.name, icon: NI[s.node] || 'ri:circle-line', cls: k, t0: s.t0, ms: s.ms, tag: s.wait ? '等顾客' : red ? '有拦下' : '', tagc: red ? 'r' : 'b' },
      ...s.events.map((e: any, j: number) => { const [tag, tagc] = evTag(e); return { key: `s${i}e${j}`, lv: 1, d: e, title: evTitle(e), icon: EI[e.kind] || 'ri:circle-line', cls: e.kind === 'llm' || e.kind === 'vision' ? 'm' : 'c', t0: e.t0, ms: e.ms, tag, tagc } })]
  }))
  const row = computed<any>(() => rows.value.find((r) => r.key === sel.value) || null)
  const bar = (r: any) => { const l = ((r.t0 - cur.value.t0) * 1000) / total.value; return { left: Math.max(0, l * 100) + '%', width: r.ms == null ? '6px' : `max(3px, ${(r.ms / total.value) * 100}%)` } }
  const pick = (t: any) => { pinned.value = t.id === turns.value[0]?.id ? '' : t.id; sel.value = '' }
  async function copy(x: any) { try { await navigator.clipboard.writeText(js(x)); ElMessage.success('已复制这一轮的轨迹') } catch { ElMessage.warning('浏览器不让复制') } }

  // 跟着对话刷新：每走一步（简洁链路多一行）就重新拉一次；还在跑时每秒拉一次，耗时条会往前长
  async function load() {
    if (!live.on || !S.thread) return
    try {
      const l = await fetch(`/api/trace/${S.thread}`).then((r) => r.json())
      turns.value = [...l].reverse()
      if (!sel.value || !rows.value.some((r) => r.key === sel.value)) { const last = [...rows.value].reverse().find((r) => r.lv === 1 && r.d.kind === 'llm'); sel.value = last ? last.key : rows.value[0]?.key || '' }
    } catch (e) {}
  }
  watch(() => [S.thread, S.runs[0]?.path?.length, S.runs[0]?.res, S.status], load)
  let tm: any = 0
  onMounted(() => { load(); tm = setInterval(() => cur.value && !cur.value.done && load(), 1000) })
  onUnmounted(() => clearInterval(tm))
  watch(() => cur.value?.id, () => (sel.value = ''))
</script>
<style scoped lang="scss">
  .dev { --m: #4f7bf7; --c: #12a594; --h: #ee7b3c; height: 100%; overflow: hidden; border-radius: 22px; > :deep(.el-card__body) { display: flex; flex-direction: column; height: 100%; min-height: 0; padding: 0; } }
  .hd { display: flex; flex-shrink: 0; gap: 12px; align-items: center; padding: 10px 16px 0; .tl { display: flex; flex-shrink: 0; gap: 6px; align-items: center; span { margin-left: 4px; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 11.5px; color: var(--el-text-color-secondary); } } .tabs { flex: 1; min-width: 0; :deep(.el-tabs__header) { margin: 0; } } }
  .kv { display: flex; flex-shrink: 0; gap: 12px; align-items: flex-start; padding: 10px 16px; .el-descriptions { flex: 1; } }
  .main { display: grid; flex: 1; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); min-height: 0; }
  .wf { position: relative; overflow: hidden auto; border-right: 1px solid var(--el-border-color-lighter); scrollbar-width: thin;
    .lb { display: flex; gap: 7px; align-items: center; min-width: 0; cursor: pointer; b { overflow: hidden; font-weight: 500; text-overflow: ellipsis; white-space: nowrap; } }
    :deep(.ev .lb) { padding-left: 20px; }
    :deep(.sp .lb b) { font-weight: 600; }
    :deep(.on td) { background: color-mix(in srgb, var(--theme-color) 9%, transparent) !important; }
    :deep(.el-table__row) { cursor: pointer; }
    .ax { position: relative; height: 16px; span { position: absolute; font-size: 10.5px; font-weight: 400; white-space: nowrap; transform: translateX(-50%); &:first-child { transform: none; } } }
    .tr { position: relative; height: 18px; }
    .bar { position: absolute; top: 50%; height: 10px; background: var(--k); border-radius: 4px; opacity: 0.85; transform: translateY(-50%); }
    :deep(.sp .bar) { height: 14px; opacity: 0.35; }
    .run { display: flex; gap: 6px; align-items: center; padding: 10px 16px; font-size: 12.5px; } }
  .m { --k: var(--m); } .c { --k: var(--c); } .h { --k: var(--h); }
  .ic { color: var(--k); font-size: 15px; }
  .dt { min-width: 0; padding: 0 16px; :deep(.el-scrollbar__view) { padding: 12px 0 18px; } h4 { display: flex; gap: 8px; align-items: center; margin: 0 0 10px; font-size: 14.5px; }
    .sec { margin-top: 10px; } .lab { display: block; margin-bottom: 5px; }
    pre { max-height: 340px; padding: 9px 11px; margin: 0; overflow: auto; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 11.5px; line-height: 1.55; white-space: pre-wrap; overflow-wrap: anywhere; background: var(--el-fill-color-light); border-radius: 6px; &.ctx :deep(.sx) { color: var(--theme-color); } }
    .tlv { padding-left: 2px; margin-top: 6px; }
    .msg { margin-bottom: 6px; }
    .sc { margin-bottom: 6px; &.off { opacity: 0.55; } :deep(.el-card__body) { padding: 8px 10px; } .th { display: flex; gap: 6px; align-items: center; font-size: 12.5px; } .bs { display: flex; gap: 8px; align-items: center; .bl { flex-shrink: 0; width: 38px; font-size: 10.5px; color: var(--el-text-color-secondary); } .el-progress { flex: 1; } :deep(.el-progress__text) { min-width: 120px !important; font-size: 11px !important; } } }
    .mut { display: block; margin-top: 4px; }
    .tkn { margin: 0 6px 4px 0; font-family: ui-monospace, Menlo, Consolas, monospace; }
    .raw { margin-top: 16px; } }
  .emp { flex: 1; }
  .spin { animation: sp 1s linear infinite; } @keyframes sp { to { transform: rotate(360deg); } }
</style>
