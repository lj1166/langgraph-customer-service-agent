<!-- 运行时调试面板（给开发者）：每一轮按节点分段的瀑布图，节点下面是这一步里调模型、看图、查资料、调工具、回话核对的每一次；
     点任一行看原样的输入输出：发给模型的系统提示和对话、模型回的工具调用和 token、每条资料的两种分数和门槛、工具入参和结果、核对的出处比例 -->
<template>
  <div class="dev">
    <div class="hd">
      <div class="tl"><ArtSvgIcon icon="ri:bug-line" /><b>运行时调试</b><span v-if="live.on">线程 {{ S.thread }}</span></div>
      <div class="tabs"><button v-for="(t, i) in turns" :key="t.id" :class="{ on: cur && cur.id == t.id }" :title="t.q" @click="pick(t)"><i v-if="!t.done" class="dot"></i>{{ turns.length - i }}. {{ t.q.slice(0, 12) }}{{ t.q.length > 12 ? '…' : '' }}</button></div>
      <ElButton size="small" data-act="simple" @click="$emit('close')"><ArtSvgIcon icon="ri:contract-left-right-line" class="mr-1" />简洁版</ElButton>
    </div>
    <div v-if="!live.on" class="emp">详细链路要接上后端（双击 启动.bat 起的服务）才有；离线演示只有简洁版。</div>
    <div v-else-if="!cur" class="emp">顾客说一句，这里按节点列出这一轮的每一次模型调用、检索、工具调用和核对。</div>
    <template v-else>
      <div class="kv">
        <span><small>总耗时</small><b>{{ fmt(cur.ms ?? Date.now() - cur.t0 * 1000) }}</b></span>
        <span><small>节点</small><b>{{ spans.length }}</b></span>
        <span><small>调模型</small><b>{{ count('llm') + count('vision') }} 次</b></span>
        <span><small>token 入 / 出</small><b>{{ tok.i }} / {{ tok.o }}</b></span>
        <span><small>查资料</small><b>{{ count('search') }} 次</b></span>
        <span><small>工具</small><b>{{ count('tool') }} 次</b></span>
        <span :class="{ red: blocked }"><small>拦下 / 退回</small><b>{{ blocked }}</b></span>
        <span v-if="cur.error" class="red"><small>出错</small><b>{{ cur.error }}</b></span>
        <a class="cp" title="复制这一轮的完整轨迹 JSON" @click="copy(cur)"><ArtSvgIcon icon="ri:file-copy-line" />JSON</a>
      </div>
      <div class="main">
        <div class="wf">
          <div class="ax"><div></div><div class="tk"><div class="tr"><span v-for="x in ticks" :key="x" :style="{ left: (x / total) * 100 + '%' }">{{ fmt(x) }}</span></div><small></small></div></div>
          <div v-for="r in rows" :key="r.key" class="rw" :class="[r.lv ? 'ev' : 'sp', r.cls, { on: sel == r.key }]" :data-row="r.key" @click="sel = r.key">
            <div class="lb"><i class="ic"><ArtSvgIcon :icon="r.icon" /></i><b>{{ r.title }}</b><em v-if="r.tag" :class="r.tagc">{{ r.tag }}</em></div>
            <div class="tk"><div class="tr"><div class="bar" :style="bar(r)"></div></div><small>{{ r.ms == null ? '' : fmt(r.ms) }}</small></div>
          </div>
          <div v-if="!cur.done" class="run"><ArtSvgIcon icon="ri:loader-4-line" class="spin" />还在跑……</div>
        </div>
        <div class="dt">
          <template v-if="row">
            <h4><i class="ic" :class="row.cls"><ArtSvgIcon :icon="row.icon" /></i>{{ row.title }}</h4>
            <!-- 节点 -->
            <template v-if="!row.lv">
              <div class="sec"><label>这一步做了什么</label><p v-for="(s, i) in row.d.steps" :key="i" class="st" :class="{ red: s.k == '拦下' }">{{ s.d }}</p><p v-if="!row.d.steps.length" class="mut">（没有记步骤）</p></div>
              <div v-if="row.d.wait" class="sec"><label>停下等待</label><pre>{{ js(row.d.wait) }}</pre></div>
              <div v-if="row.d.writes.length" class="sec"><label>往对话里写了 {{ row.d.writes.length }} 条</label><div v-for="(m, i) in row.d.writes" :key="i" class="msg"><em :class="m.type">{{ TY[m.type] || m.type }}{{ m.name ? ' · ' + m.name : '' }}</em><pre>{{ m.raw_calls ? js(m.raw_calls) : m.text || '（空）' }}</pre></div></div>
              <div v-if="Object.keys(row.d.set).length" class="sec"><label>状态变化</label><pre>{{ js(row.d.set) }}</pre></div>
            </template>
            <!-- 调模型 -->
            <template v-else-if="row.d.kind == 'llm'">
              <div class="grid"><span><small>模型</small>{{ row.d.model }}</span><span><small>发散程度</small>{{ row.d.temp }}</span><span><small>耗时</small>{{ fmt(row.d.ms) }}</span><span><small>token 入 / 出</small>{{ row.d.usage?.input_tokens ?? '—' }} / {{ row.d.usage?.output_tokens ?? '—' }}</span><span><small>结束原因</small>{{ row.d.finish || '—' }}</span><span><small>可用工具</small>{{ row.d.tools.length }} 个</span></div>
              <div class="sec"><label>模型回的（原样）</label><pre v-if="row.d.out?.calls" class="hi">{{ js(row.d.out.calls) }}</pre><pre v-else class="hi">{{ row.d.out?.text || row.d.error || '（空）' }}</pre></div>
              <details class="sec" open><summary>系统提示 + 系统放进去的上下文（{{ row.d.system.length }} 字）</summary><pre class="ctx" v-html="ctxHtml(row.d.system)"></pre></details>
              <details class="sec"><summary>发过去的对话（{{ row.d.input.length }} 条{{ row.d.skipped ? `，更早的 ${row.d.skipped} 条省略` : '' }}）</summary><div v-for="(m, i) in row.d.input" :key="i" class="msg"><em :class="m.type">{{ TY[m.type] || m.type }}{{ m.name ? ' · ' + m.name : '' }}</em><pre>{{ m.calls ? js(m.calls) : m.text || '（空）' }}</pre></div></details>
            </template>
            <!-- 查资料 -->
            <template v-else-if="row.d.kind == 'search'">
              <div class="grid"><span><small>谁在查</small>{{ row.d.why }}</span><span><small>查的话</small>「{{ row.d.q }}」</span><span><small>门槛</small>说法 ≥ {{ row.d.min }}{{ row.d.rerank ? ` 或 重排 ≥ ${row.d.rmin}` : row.d.vector ? ` 或 意思 ≥ ${row.d.vmin}` : '（没有向量）' }}</span><span><small>最多取</small>{{ row.d.topk }} 条</span><span><small>耗时</small>{{ fmt(row.d.ms) }}</span></div>
              <div class="sec"><label>每条资料的分数（前 8）</label>
                <div v-for="x in row.d.rows" :key="x.id" class="sc" :class="{ hit: row.d.used.includes(x.t), off: !x.on }"><b>{{ x.t }}<small v-if="!x.on">已停用</small></b>
                  <div class="bs"><i class="bl">说法</i><div class="b"><i :style="{ width: x.lex * 100 + '%' }" :class="{ ok: x.lex >= row.d.min }"></i><s :style="{ left: row.d.min * 100 + '%' }"></s></div><span>{{ x.lex.toFixed(2) }}</span></div>
                  <div v-if="row.d.vector" class="bs"><i class="bl">意思</i><div class="b"><i :style="{ width: x.vec * 100 + '%' }" :class="{ ok: !row.d.rerank && x.vec >= row.d.vmin }"></i><s v-if="!row.d.rerank" :style="{ left: row.d.vmin * 100 + '%' }"></s></div><span>{{ Number(x.vec).toFixed(2) }}</span></div>
                  <div v-if="row.d.vector && x.bm25 != null" class="bs"><i class="bl">关键词</i><div class="b"><i :style="{ width: (x.bm25 / Math.max(1, ...row.d.rows.map((y: any) => y.bm25 || 0))) * 100 + '%' }"></i></div><span>{{ Number(x.bm25).toFixed(1) }}</span></div>
                  <div v-if="row.d.rerank" class="bs"><i class="bl">重排</i><div class="b"><i v-if="x.rr != null" :style="{ width: x.rr * 100 + '%' }" :class="{ ok: x.rr >= row.d.rmin }"></i><s :style="{ left: row.d.rmin * 100 + '%' }"></s></div><span>{{ x.rr != null ? Number(x.rr).toFixed(2) : x.on ? '没进候选' : '过滤' }}</span></div>
                  <em>{{ row.d.used.includes(x.t) ? '用上' : x.hit ? '够格没取' : '' }}</em></div>
                <p class="mut">说法＝和资料的问法、标题有多少字面重合；意思＝向量相似度；关键词＝BM25 分（jieba 分词，Qdrant 稀疏向量，条形按这几条里最高的算）。{{ row.d.rerank ? '三路名次用 RRF 融合取前几条做候选、停用的过滤掉，再由重排模型打相关分；说法或重排过红竖线算找到' : '红竖线是门槛，过一条就算找到' }}，按分数取前 {{ row.d.topk }} 条。</p></div>
            </template>
            <!-- 工具 -->
            <template v-else-if="row.d.kind == 'tool'">
              <div class="grid"><span><small>工具</small>{{ row.d.name }}</span><span><small>系统把关</small><b :class="row.tagc">{{ row.d.verdict }}</b></span><span v-if="row.d.ms != null"><small>耗时</small>{{ fmt(row.d.ms) }}</span></div>
              <div v-if="row.d.why && row.d.why.length" class="sec"><label>为什么</label><p v-for="w in row.d.why" :key="w" class="st">{{ w }}</p></div>
              <div class="sec"><label>入参（模型给的）</label><pre>{{ js(row.d.args) }}</pre></div>
              <div class="sec"><label>结果（回给模型的）</label><pre class="hi">{{ js(row.d.result) }}</pre></div>
            </template>
            <!-- 回话核对 -->
            <template v-else-if="row.d.kind == 'check'">
              <div class="grid"><span><small>结论</small><b :class="row.tagc">{{ row.d.verdict }}</b></span><span v-if="row.d.g != null"><small>有出处的比例</small>{{ Math.round(row.d.g * 100) }}%（门槛 {{ Math.round(row.d.need * 100) }}%）</span><span v-if="row.d.tries != null"><small>第几次核对</small>{{ row.d.tries + 1 }}</span></div>
              <div v-if="row.d.g != null" class="sec"><label>有出处的比例</label><div class="b big"><i :style="{ width: row.d.g * 100 + '%' }" :class="{ ok: row.d.g >= row.d.need }"></i><s :style="{ left: row.d.need * 100 + '%' }"></s></div><p class="mut">{{ row.d.long ? '' : '回复不到 40 字，不按比例卡；' }}{{ row.d.ask ? '回复在追问，不按比例卡；' : '' }}比例按两字片段在【参考资料】和这一轮记录里找得到的算。</p></div>
              <div v-if="row.d.tokens" class="sec"><label>单号、金额、天数</label><p><em v-for="t in row.d.tokens" :key="t" class="tkn" :class="{ bad: row.d.bad.includes(t) }">{{ t }}</em><span v-if="!row.d.tokens.length" class="mut">回复里没有</span></p></div>
              <div v-if="row.d.claim" class="sec"><label>还没办却说</label><p class="st red">“{{ row.d.claim }}”</p></div>
              <div class="sec"><label>被核对的回复</label><pre>{{ row.d.reply }}</pre></div>
            </template>
            <!-- 看图 -->
            <template v-else-if="row.d.kind == 'vision'">
              <div class="grid"><span><small>模型</small>{{ row.d.model }}</span><span><small>图片</small>{{ row.d.file }}</span><span><small>耗时</small>{{ fmt(row.d.ms) }}</span><span><small>认成</small>{{ row.d.out }}</span></div>
              <div class="sec"><label>模型原样回的</label><pre class="hi">{{ row.d.raw }}</pre></div>
              <details class="sec"><summary>看图提示</summary><pre>{{ row.d.prompt }}</pre></details>
            </template>
            <details class="sec raw"><summary>原始 JSON</summary><pre>{{ js(row.d) }}</pre></details>
          </template>
          <div v-else class="emp">点左边一行看详情</div>
        </div>
      </div>
    </template>
  </div>
</template>
<script setup lang="ts">
  import { ElMessage } from 'element-plus'
  import { S, live } from '@/demo/ui.js'
  defineEmits(['close'])
  const TY: Record<string, string> = { human: '顾客', ai: '客服', tool: '工具结果', system: '系统', remove: '删掉一条' }
  const KC: Record<string, string> = { 模型: 'm', 代码: 'c', 人: 'h' }
  const NI: Record<string, string> = { agent: 'ri:sparkling-2-line', guard: 'ri:shield-keyhole-line', check: 'ri:checkbox-multiple-line', confirm: 'ri:checkbox-circle-line', do: 'ri:send-plane-line', human: 'ri:user-voice-line', __interrupt__: 'ri:pause-circle-line', __error__: 'ri:error-warning-line' }
  const EI: Record<string, string> = { llm: 'ri:brain-line', vision: 'ri:eye-line', search: 'ri:search-2-line', tool: 'ri:tools-line', check: 'ri:scales-3-line' }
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
  .dev { --m: #4f7bf7; --c: #12a594; --h: #ee7b3c; --r: #d9622b; display: flex; flex-direction: column; height: 100%; min-height: 0; overflow: hidden; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 22px; }
  .hd { display: flex; flex-shrink: 0; gap: 12px; align-items: center; padding: 14px 16px 10px; border-bottom: 1px solid var(--art-card-border);
    .tl { display: flex; flex-shrink: 0; gap: 6px; align-items: center; font-size: 15px; color: var(--art-gray-900); span { margin-left: 4px; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 11.5px; color: var(--art-gray-500); } }
    .tabs { display: flex; flex: 1; gap: 6px; min-width: 0; overflow-x: auto; scrollbar-width: none; button { display: flex; flex-shrink: 0; gap: 5px; align-items: center; padding: 4px 10px; font-size: 12px; color: var(--art-gray-700); cursor: pointer; background: var(--art-gray-100); border: 1px solid transparent; border-radius: 9px; &.on { color: var(--theme-color); background: color-mix(in srgb, var(--theme-color) 10%, var(--default-box-color)); border-color: color-mix(in srgb, var(--theme-color) 40%, transparent); } } .dot { width: 7px; height: 7px; background: var(--m); border-radius: 50%; animation: bl 0.9s infinite; } } }
  .kv { display: flex; flex-shrink: 0; flex-wrap: wrap; gap: 6px 18px; align-items: center; padding: 10px 16px; font-size: 12.5px; border-bottom: 1px solid var(--art-card-border);
    span { display: flex; gap: 6px; align-items: baseline; small { color: var(--art-gray-500); } b { font-family: ui-monospace, Menlo, Consolas, monospace; font-weight: 600; color: var(--art-gray-900); } &.red b { color: var(--r); } }
    .cp { display: flex; gap: 4px; align-items: center; margin-left: auto; color: var(--art-gray-600); cursor: pointer; &:hover { color: var(--theme-color); } } }
  .main { display: grid; flex: 1; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); min-height: 0; }
  .wf { position: relative; padding: 6px 0 14px; overflow: hidden auto; border-right: 1px solid var(--art-card-border); scrollbar-width: thin;
    .ax { position: sticky; top: -6px; z-index: 2; display: grid; grid-template-columns: 48% minmax(0, 1fr); height: 24px; padding: 0 12px 0 14px; background: var(--default-box-color); border-bottom: 1px dashed var(--art-card-border); .tr span { position: absolute; top: 5px; font-size: 10.5px; color: var(--art-gray-500); white-space: nowrap; transform: translateX(-50%); &:first-child { transform: none; } } }
    .tk { display: grid; grid-template-columns: minmax(0, 1fr) 58px; align-items: center; height: 100%; .tr { position: relative; height: 100%; } small { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 11px; color: var(--art-gray-600); text-align: right; } }
    .rw { display: grid; grid-template-columns: 48% minmax(0, 1fr); align-items: center; min-height: 30px; padding: 0 12px 0 14px; cursor: pointer; &:hover { background: var(--art-gray-100); } &.on { background: color-mix(in srgb, var(--theme-color) 9%, var(--default-box-color)); }
      .lb { display: flex; gap: 7px; align-items: center; min-width: 0; b { overflow: hidden; font-size: 12.5px; font-weight: 500; color: var(--art-gray-900); text-overflow: ellipsis; white-space: nowrap; } em { flex-shrink: 0; padding: 0 7px; font-size: 11px; font-style: normal; line-height: 18px; border-radius: 6px; &.b { color: #2f55c9; background: #e6eeff; } &.g { color: #0b6f63; background: #dcf5f0; } &.r { color: #9a3412; background: #ffe9dc; } } }
      &.sp { margin-top: 4px; .lb b { font-weight: 600; } }
      &.ev .lb { padding-left: 22px; b { color: var(--art-gray-700); } }
      .bar { position: absolute; top: 50%; height: 10px; background: var(--k); border-radius: 4px; opacity: 0.85; transform: translateY(-50%); }
      &.sp .bar { height: 14px; opacity: 0.35; } }
    .run { display: flex; gap: 6px; align-items: center; padding: 10px 16px; font-size: 12.5px; color: var(--art-gray-600); } }
  .ic { display: grid; flex-shrink: 0; place-items: center; width: 22px; height: 22px; font-size: 13px; font-style: normal; color: var(--k); background: color-mix(in srgb, var(--k) 13%, var(--default-box-color)); border-radius: 7px; }
  .m { --k: var(--m); } .c { --k: var(--c); } .h { --k: var(--h); }
  .dt { min-width: 0; padding: 12px 16px 18px; overflow: hidden auto; scrollbar-width: thin;
    h4 { display: flex; gap: 8px; align-items: center; margin: 0 0 10px; font-size: 14.5px; color: var(--art-gray-900); }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 8px; margin-bottom: 8px; span { min-width: 0; padding: 7px 10px; font-size: 12.5px; color: var(--art-gray-900); overflow-wrap: anywhere; background: var(--art-gray-100); border-radius: 9px; small { display: block; font-size: 11px; color: var(--art-gray-500); } } b.r { color: var(--r); } b.g { color: #0b6f63; } }
    .sec { margin-top: 10px; label, summary { display: block; margin-bottom: 5px; font-size: 12px; font-weight: 600; color: var(--art-gray-700); cursor: default; } summary { cursor: pointer; } }
    pre { max-height: 340px; padding: 9px 11px; margin: 0; overflow: auto; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 11.5px; line-height: 1.55; color: var(--art-gray-800); white-space: pre-wrap; overflow-wrap: anywhere; background: var(--art-gray-100); border-radius: 9px; &.hi { background: color-mix(in srgb, #4f7bf7 8%, var(--default-box-color)); } &.ctx :deep(.sx) { color: #2f55c9; } }
    .st { padding: 5px 9px; margin: 0 0 4px; font-size: 12.5px; color: var(--art-gray-800); background: var(--art-gray-100); border-radius: 8px; &.red { color: #9a3412; background: #ffe9dc; } }
    .mut { margin: 4px 0 0; font-size: 11.5px; color: var(--art-gray-500); }
    .msg { margin-bottom: 6px; em { display: inline-block; margin-bottom: 3px; font-size: 11px; font-style: normal; color: var(--art-gray-600); &.human { color: #9a4b12; } &.ai { color: #2f55c9; } &.tool { color: #0b6f63; } } }
    .sc { display: grid; grid-template-columns: minmax(0, 1fr) 66px; gap: 2px 8px; align-items: center; padding: 6px 8px; margin-bottom: 4px; border-radius: 8px; b { grid-column: 1; font-size: 12.5px; font-weight: 500; color: var(--art-gray-800); small { margin-left: 6px; color: var(--art-gray-500); } } em { grid-row: 1; grid-column: 2; font-size: 11px; font-style: normal; color: #0b6f63; text-align: right; } .bs { display: flex; grid-column: 1 / 3; gap: 8px; align-items: center; .bl { width: 26px; font-size: 10.5px; font-style: normal; color: var(--art-gray-500); } span { width: 32px; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 11px; color: var(--art-gray-600); } } &.hit { background: #dcf5f0; } &.off { opacity: 0.55; } }
    .b { position: relative; flex: 1; height: 7px; background: var(--art-gray-200); border-radius: 4px; i { display: block; height: 100%; background: #b6bfd3; border-radius: 4px; &.ok { background: var(--c); } } s { position: absolute; top: -3px; width: 2px; height: 13px; background: var(--r); } &.big { height: 10px; s { height: 16px; } } }
    .tkn { display: inline-block; padding: 1px 8px; margin: 0 6px 4px 0; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 12px; font-style: normal; color: #0b6f63; background: #dcf5f0; border-radius: 6px; &.bad { color: #9a3412; text-decoration: line-through; background: #ffe9dc; } }
    .raw { margin-top: 16px; } }
  .emp { padding: 40px 20px; font-size: 13px; line-height: 1.7; color: var(--art-gray-500); text-align: center; }
  .spin { animation: sp 1s linear infinite; } @keyframes sp { to { transform: rotate(360deg); } } @keyframes bl { 50% { opacity: 0.25; } }
</style>
