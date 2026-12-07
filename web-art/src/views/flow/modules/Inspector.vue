<!-- 点一个节点：这一步发生了什么、怎么配 -->
<template>
  <div class="ins">
    <div class="hd"><span class="ic" :class="n.kind"><ArtSvgIcon :icon="n.icon" /></span><div><b>{{ n.name }}</b><small>{{ n.role }}，{{ { 模型: '模型判断', 代码: '系统把关', 人: '人来定' }[n.kind as '模型'] }}<code>{{ n.id }}</code></small></div><button class="x" @click="$emit('close')"><ArtSvgIcon icon="ri:close-line" /></button></div>
    <p class="do">{{ n.does }}</p>
    <div v-if="n.lock" class="lk"><ArtSvgIcon icon="ri:lock-2-fill" />底线：{{ n.lock }}。这一步关不掉、绕不过。</div>
    <ElSegmented v-model="tab" :options="['这一步', '配置']" block />
    <div class="bd">
      <template v-if="tab === '这一步'">
        <div v-if="!hits.length" class="no">这一次没走到这里。</div>
        <template v-else>
          <div v-if="hits.length > 1" class="ts"><button v-for="(h, k) in hits" :key="h.i" :class="{ on: h === cur }" @click="$emit('step', h.i)">第 {{ k + 1 }} 次</button></div>
          <div class="why"><ArtSvgIcon icon="ri:lightbulb-flash-line" /><div>{{ cur.s.why }}<small v-if="cur.s.to">接着去：{{ name(cur.s.to) }}<i v-if="cur.s.ms">，模拟耗时 {{ cur.s.ms }} 毫秒</i></small></div></div>
          <template v-if="cur.s.put">
            <h4>它写了什么</h4>
            <div v-for="(v, k) in cur.s.put" :key="k" class="kv"><label>{{ k }}</label><div><s v-if="has(cur.s.before[k]) && str(cur.s.before[k]) !== str(v)">{{ str(cur.s.before[k]) }}</s><b>{{ str(v) }}</b></div></div>
            <div v-if="!Object.keys(cur.s.put).length" class="no sm">这一步只做判断，没有写东西。</div>
            <details><summary>走到这里时手上有什么（{{ bef.length }} 项）</summary><div v-for="[k, v] in bef" :key="k" class="kv"><label>{{ k }}</label><div>{{ str(v) }}</div></div></details>
            <div class="rf"><h4>改几个值，从这一步重跑</h4><div v-for="k in EDITS" :key="k" class="ed"><label>{{ k }}</label><ElSelect v-if="k === '订单' || k === '意图'" v-model="ed[k]" size="small"><ElOption v-for="o in k === '订单' ? Object.keys(S.orders) : Object.keys(INTENT)" :key="o" :value="o" :label="k === '订单' ? `${o}（${S.orders[o].c === S.me ? '本人的' : '别人的'}）` : INTENT[o as 'ask']" /></ElSelect><ElInput v-else v-model="ed[k]" size="small" /></div><ElButton type="primary" round class="w" data-act="fork" @click="doFork"><ArtSvgIcon icon="ri:git-branch-line" class="mr-1" />从这一步重跑</ElButton><small class="nt">原来那次会留着，方便对照。重跑用的是现在的草稿配置。</small></div>
          </template>
        </template>
      </template>
      <template v-else>
        <div v-if="n.sw" class="row"><div><b>这一步开着</b><small>关掉后{{ OFF[n.sw] }}</small></div><ElSwitch v-model="draft.flow[n.sw]" data-act="sw" /></div>
        <div v-if="set('min')" class="fd"><label>最低匹配<b>{{ draft.cfg.min }}</b></label><ElSlider v-model="draft.cfg.min" :min="0.1" :max="1" :step="0.05" /><small>低于这个分数的资料不用。调低容易答偏，调高容易没答上。</small></div>
        <div v-if="set('topk')" class="fd"><label>最多取几条<b>{{ draft.cfg.topk }}</b></label><ElSlider v-model="draft.cfg.topk" :min="1" :max="5" /></div>
        <div v-if="set('retry')" class="fd"><label>没办成最多重试<b>{{ draft.flow.retry }} 次</b></label><ElSlider v-model="draft.flow.retry" :min="0" :max="4" /><small>每次重试前都先查有没有单子。</small></div>
        <div v-if="set('temp')" class="fd"><label>发散程度<b>{{ draft.cfg.temp }}</b></label><ElSlider v-model="draft.cfg.temp" :min="0" :max="1" :step="0.1" /></div>
        <div v-if="n.kind === '模型'" class="fd"><label>模型</label><ElSelect v-model="draft.cfg.model"><ElOption v-for="m in ['通用模型 A', '通用模型 B', '本地模型']" :key="m" :value="m" /></ElSelect></div>
        <div v-if="n.prompt" class="fd"><label>提示词</label><ElInput v-model="draft.talk[n.id]" type="textarea" :rows="4" /><small>现在没接大模型，改提示词、模型和发散程度会存下来，但不会改变试跑结果。</small></div>
        <div v-if="!n.sw && !n.set && !n.prompt" class="no">{{ n.lock ? '底线，没有可以调的。' : '规则写在代码里，没有可以调的。' }}</div>
      </template>
    </div>
  </div>
</template>
<script setup lang="ts">
  import { S } from '@/demo/ui.js'
  import { node, draft, fork, INTENT, label } from '@/demo/graph.js'
  const p = defineProps<{ id: string; run: any; at: number; live: any[] | null }>()
  const emit = defineEmits(['close', 'step', 'forked'])
  const tab = ref('这一步')
  const n = computed<any>(() => node(p.id))
  const set = (k: string) => n.value.set && n.value.set.includes(k)
  const OFF: any = { plan: '只办顾客说的第一件', rewrite: '第一次没找到就直说没有', check: '回答不再核对依据', ask: '缺了信息直接转人工' }
  const name = (x: string) => (x === 'END' ? '结束' : node(x).name)
  const hits = computed<any[]>(() => (p.live ? p.live.filter((x) => x.node === p.id).map((s, i) => ({ s, i })) : (p.run?.steps || []).map((s: any, i: number) => ({ s, i })).filter((x: any) => x.s.node === p.id)))
  const cur = computed<any>(() => hits.value.find((h) => h.i === p.at) || hits.value[hits.value.length - 1])
  const has = (v: any) => v !== undefined && v !== '' && v !== null
  const one = (v: any): string => (v === true ? '是' : v === false ? '否' : typeof v === 'object' && v ? Object.entries(v).filter(([k, x]) => k !== 'id' && has(x)).map(([k, x]) => `${k} ${k === '意图' ? label(x as string) : Array.isArray(x) ? x.join('、') || '无' : one(x)}`).join('，') : /^(ask|order|return|install|canret|rec|human)(:|$)/.test(v) ? label(v) : String(v))
  const str = (v: any) => (Array.isArray(v) ? (v.length ? v.map(one).join('；') : '空') : has(v) ? one(v) : '空')
  const bef = computed(() => Object.entries(cur.value.s.before).filter(([, v]) => has(v) && !(Array.isArray(v) && !v.length)))
  const EDITS = computed(() => ['检索词', '订单', '意图', '时间', '提交次数'].filter((k) => has(cur.value?.s.before?.[k]) && !(k === '意图' && /^ask/.test(cur.value.s.before[k])) && (k !== '提交次数' || ['submit', 'verify'].includes(p.id))))
  const ed = ref<any>({})
  watch(() => [p.id, cur.value?.i, p.run?.id], () => { ed.value = {}; EDITS.value.forEach((k) => (ed.value[k] = cur.value.s.before[k])) }, { immediate: true })
  const doFork = () => { const b = cur.value.s.before; const e: any = {}; EDITS.value.forEach((k) => { if (String(ed.value[k]) !== String(b[k])) e[k] = typeof b[k] === 'number' ? +ed.value[k] : ed.value[k] }); emit('forked', fork(p.run, cur.value.i, e)) }
</script>
<style scoped lang="scss">
  .ins { display: flex; flex-direction: column; max-height: 100%; padding: 16px; overflow: hidden; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 20px; box-shadow: 0 22px 60px -22px rgb(20 40 100 / 45%); }
  .hd { display: flex; gap: 11px; align-items: center; .ic { --k: #12a594; display: grid; flex-shrink: 0; place-items: center; width: 42px; height: 42px; font-size: 21px; color: #fff; background: var(--k); border-radius: 14px; &.模型 { --k: #4f7bf7; } &.人 { --k: #e0702f; } } div { flex: 1; min-width: 0; } b { font-size: 16px; color: var(--art-gray-900); } small { display: block; font-size: 12px; color: var(--art-gray-600); } code { padding: 0 6px; margin-left: 7px; font-size: 11px; background: var(--art-gray-200); border-radius: 6px; } .x { align-self: flex-start; font-size: 19px; color: var(--art-gray-600); cursor: pointer; background: none; border: 0; } }
  .do { margin: 10px 0; font-size: 13px; color: var(--art-gray-700); }
  .lk { display: flex; gap: 7px; align-items: center; padding: 8px 11px; margin-bottom: 10px; font-size: 12.5px; color: var(--art-gray-800); background: var(--art-gray-200); border-radius: 12px; }
  .bd { flex: 1; min-height: 0; padding-top: 12px; overflow: hidden auto; scrollbar-width: thin; }
  .no { padding: 22px 0; font-size: 13px; color: var(--art-gray-600); text-align: center; &.sm { padding: 4px 0 8px; text-align: left; } }
  .ts { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; button { padding: 3px 12px; font-size: 12px; color: var(--art-gray-700); cursor: pointer; background: var(--art-gray-200); border: 0; border-radius: 10px; &.on { color: #fff; background: var(--theme-color); } } }
  .why { display: flex; gap: 9px; padding: 11px 12px; font-size: 13.5px; line-height: 1.5; color: var(--art-gray-900); background: color-mix(in srgb, #4f7bf7 10%, var(--default-box-color)); border-radius: 14px; small { display: block; margin-top: 3px; font-size: 12px; color: var(--art-gray-600); } i { font-style: normal; } :deep(svg) { flex-shrink: 0; margin-top: 3px; color: #4f7bf7; } }
  h4 { margin: 14px 0 6px; font-size: 13px; font-weight: 600; color: var(--art-gray-900); }
  .kv { display: grid; grid-template-columns: 66px 1fr; gap: 8px; padding: 6px 0; font-size: 12.5px; line-height: 1.5; border-bottom: 1px dashed var(--art-card-border); label { color: var(--art-gray-600); } div { min-width: 0; color: var(--art-gray-800); overflow-wrap: anywhere; } s { display: block; color: var(--art-gray-500); } b { font-weight: 600; color: #0e8f80; } }
  details { margin-top: 10px; summary { font-size: 12.5px; color: var(--theme-color); cursor: pointer; } }
  .rf { padding: 2px 12px 12px; margin-top: 14px; background: var(--art-gray-100); border: 1px solid var(--art-card-border); border-radius: 15px; } .ed { display: grid; grid-template-columns: 62px 1fr; align-items: center; margin-bottom: 7px; font-size: 12.5px; color: var(--art-gray-700); } .w { width: 100%; margin-top: 4px; } .nt { display: block; margin-top: 7px; font-size: 11.5px; line-height: 1.5; color: var(--art-gray-600); }
  .row { display: flex; align-items: center; justify-content: space-between; padding: 11px 12px; margin-bottom: 14px; background: var(--art-gray-100); border-radius: 14px; b { display: block; font-size: 13.5px; color: var(--art-gray-900); } small { font-size: 12px; color: var(--art-gray-600); } }
  .fd { margin-bottom: 15px; label { display: flex; justify-content: space-between; margin-bottom: 5px; font-size: 13px; color: var(--art-gray-800); b { color: var(--theme-color); } } small { display: block; margin-top: 4px; font-size: 12px; line-height: 1.5; color: var(--art-gray-600); } :deep(.el-slider) { padding: 0 8px; } }
</style>
