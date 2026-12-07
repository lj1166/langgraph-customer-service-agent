<!-- 人工客服工作台 -->
<template>
  <div class="desk">
    <div class="tabs"><div v-for="x in list" :key="x.id" class="tb" :class="{ on: S.curCase == x.id, fresh: x.fresh.length }" @click="open(x)"><div class="av">{{ (x.who || '林*')[0] }}</div><div class="ti"><b>{{ x.title }}</b><span>{{ x.who || '林*' }}，{{ x.order ? S.orders[x.order].item : '未关联订单' }}</span></div><em :class="'s' + x.st">{{ x.fresh.length ? x.fresh.slice(-1)[0] : x.st }}</em></div></div>
    <div v-if="c" class="main">
      <div ref="cardEl" class="card">
        <div class="hd"><div class="hl"><small>要你定</small><h3>{{ c.title }}</h3><p>{{ c.one }}</p></div><div v-if="o" class="hr"><div class="pic"><DeviceArt :kind="o.kind" /></div><span v-if="late > 0 && c.intent == 'return'" class="lt">超期 {{ late }} 天</span><span v-else class="lt g">签收 {{ o.days }} 天</span></div></div>
        <div class="rows">
          <div v-for="(f, i) in c.facts" :key="i" class="fr" :class="{ wait: waiting(i), hot: justIn(i), nw: f.isNew }" :data-fact="i" @mouseenter="hover(f.ref, $event)" @mouseleave="$emit('hover', null)" @click="jump(f.ref)"><ArtSvgIcon :icon="ICON[f.k] || 'ri:chat-quote-line'" class="fi" /><span class="k">{{ f.k }}</span><b>{{ f.v }}</b><em :class="f.src">{{ f.src }}</em></div>
          <div v-for="(e, i) in c.extra" :key="'e' + i" class="fr nw" @mouseenter="hover(e.ref, $event)" @mouseleave="$emit('hover', null)" @click="jump(e.ref)"><ArtSvgIcon icon="ri:chat-new-line" class="fi" /><span class="k">补充</span><b>{{ e.t }}</b><em class="顾客">顾客</em></div>
        </div>
        <div v-for="(x, i) in c.clash" :key="'c' + i" class="cl" :class="{ wait: waiting('c') }" data-fact="c"><div class="cs" @mouseenter="hover(x.ra, $event)" @mouseleave="$emit('hover', null)" @click="jump(x.ra)"><small>顾客说</small>{{ x.a.replace('顾客说：', '') }}</div><div class="ne"><span>对不上</span></div><div class="cs" @click="jump(x.rb)"><small>商品页写</small>{{ x.b.replace('商品页写：', '') }}</div><p>{{ x.c }}</p></div>
        <div v-if="c.lack.length" class="lk" :class="{ wait: waiting('l') }" data-fact="l"><span>还缺</span><button v-for="l in c.lack" :key="l.t" :class="{ on: lackOf == l.t }" @click="askLack(l)"><ArtSvgIcon icon="ri:question-line" />{{ l.t }}<i>去问</i></button></div>
        <div class="tri" :class="{ wait: waiting('d') }" data-fact="d"><div><small>AI 已经做了</small>{{ c.did.join('、') || '还没有' }}</div><div><small>卡在哪</small>{{ c.stuck }}</div><div><small>答应过顾客</small>{{ c.prom }}</div></div>
        <div v-if="['等人工', '处理中'].includes(c.st)" class="dec">
          <div class="dt">你的决定</div>
          <div class="opts"><button v-for="d in DECS[c.intent]" :key="d" :class="{ on: dec == d }" @click="choose(d)"><ArtSvgIcon :icon="DICON[d] || 'ri:check-line'" /><b>{{ d }}</b></button></div>
          <div v-if="dec" ref="dw" class="dw"><div class="ch"><button v-for="w in WHYS[dec]" :key="w" :class="{ on: why == w }" @click="why = w">{{ w }}</button></div><ElInput v-model="why" placeholder="理由" /><div class="pv"><small>顾客会看到</small>{{ decText(c, dec, why) }}</div><ElButton type="primary" size="large" class="w-full" :disabled="!why" @click="submit">确认并发给顾客</ElButton></div>
        </div>
        <div v-else-if="c.st == '已决定'" class="dec"><div class="pv ok"><small>已决定</small>{{ c.dec }}，{{ c.why }}</div><div class="kp"><span>要不要留作知识</span><ElRadioGroup v-model="keep"><ElRadioButton v-for="k in ['不用', '改已有', '存为新知识']" :key="k" :value="k" :disabled="c.exc && k != '不用'">{{ k }}</ElRadioButton></ElRadioGroup><ElButton type="primary" @click="closeCase(c, keep)">结案</ElButton></div><small v-if="c.exc" class="hint">破例的决定不能变成知识，免得以后人人照办。</small></div>
        <div v-else class="dec done"><ArtSvgIcon icon="ri:archive-line" />已结案：{{ c.dec }}，{{ c.why }}。留作知识：{{ c.keep }}</div>
      </div>
      <div class="side">
        <div class="sd">{{ doc ? doc.t : '和顾客的对话' }}<a v-if="doc" @click="doc = null">回到对话</a></div>
        <dl v-if="doc"><template v-for="r in doc.rows" :key="r[0]"><dt>{{ r[0] }}</dt><dd>{{ r[1] }}</dd></template></dl>
        <div v-else ref="conv" class="cv"><div v-for="m in c.conv || S.chat" :key="m.id" class="cm" :class="[m.who, { hit: focus == m.id }]" :data-mid="m.id"><small v-if="m.who != 'sys'">{{ WHO[m.who] }}</small><div>{{ brief(m) }}<em v-if="m.picked && m.type == 'pick'">选了 {{ m.picked }}</em></div></div></div>
        <div class="cb"><ElInput id="reply" v-model="draft" type="textarea" :rows="3" resize="none" placeholder="回复顾客，或点“还缺”自动拟好" :disabled="c.st != '处理中'" /><ElButton type="primary" :disabled="!draft" @click="send">发给顾客</ElButton></div>
      </div>
    </div>
    <div v-else class="none"><ArtSvgIcon icon="ri:inbox-2-line" /><b>还没有转过来的事</b><p>智能客服办不了、或顾客要找人时，会整理成交接卡出现在这里。</p></div>
  </div>
</template>
<script setup lang="ts">
  import { S, caseOf, openCase, staffSay, decide, closeCase, DECS, WHYS, decText } from '@/demo/ui.js'
  import { ElMessage } from 'element-plus'
  import DeviceArt from './DeviceArt.vue'
  const props = defineProps<{ landing: { cid: string; done: any[] } | null }>()
  const emit = defineEmits(['hover'])
  const ICON: Record<string, string> = { 订单: 'ri:shopping-bag-3-line', 退货规则: 'ri:book-2-line', 遇到的问题: 'ri:error-warning-line', 试过什么: 'ri:tools-line', 想约时间: 'ri:calendar-line' }
  const DICON: Record<string, string> = { 同意退货: 'ri:arrow-go-back-line', 不同意退货: 'ri:close-circle-line', 先上门调试: 'ri:tools-line', 已电话约好: 'ri:phone-line', 请顾客换时间: 'ri:calendar-line', 已解答: 'ri:chat-check-line', 不在服务范围: 'ri:close-circle-line' }
  const WHO: Record<string, string> = { me: '顾客', ai: '智能客服', staff: '我' }
  const draft = ref(''), lackOf = ref(''), dec = ref(''), why = ref(''), keep = ref('不用'), doc = ref<any>(null), focus = ref('')
  const conv = ref<HTMLElement>(), dw = ref<HTMLElement>(), cardEl = ref<HTMLElement>()
  const list = computed(() => S.cases.filter((x: any) => x.st !== '待核对'))
  const c = computed<any>(() => caseOf(S.curCase))
  const o = computed<any>(() => c.value && S.orders[c.value.order])
  const late = computed(() => (o.value ? o.value.days - 7 : 0))
  const waiting = (i: any) => !!props.landing && props.landing.cid === c.value.id && !props.landing.done.includes(i)
  const justIn = (i: any) => !!props.landing && props.landing.cid === c.value.id && props.landing.done.includes(i)
  const clearUi = () => { dec.value = ''; draft.value = ''; lackOf.value = ''; doc.value = null; focus.value = '' }
  watch(() => S.curCase, clearUi)
  watch(() => c.value?.fresh.length, (n) => n && setTimeout(() => c.value && (c.value.fresh = []), 2500))
  const open = (x: any) => openCase(x)
  const hover = (ref: string, e: MouseEvent) => ref.startsWith('m:') && !c.value.conv && emit('hover', { id: ref.slice(2), el: e.currentTarget })
  const jump = (r: string) => {
    const [t, id] = r.split(':')
    if (t === 'm') { doc.value = null; focus.value = id; nextTick(() => conv.value?.querySelector(`[data-mid="${id}"]`)?.scrollIntoView({ block: 'center', behavior: 'smooth' })) }
    else if (t === 'o') { const d = S.orders[id]; doc.value = { t: '订单原文', rows: [['单号', id], ['商品', d.item], ['金额', d.price + ' 元'], ['签收', d.days + ' 天前'], ['状态', d.st]] } }
    else { const k = S.kb.find((x: any) => x.id === id); doc.value = { t: '资料原文', rows: [['标题', k.t], ['内容', k.a], ['出处', k.src]] } }
  }
  const askLack = (l: any) => { draft.value = l.q; lackOf.value = l.t }
  const send = () => { staffSay(c.value, draft.value, lackOf.value); draft.value = ''; lackOf.value = '' }
  const choose = (d: string) => { dec.value = d; why.value = WHYS[d][0]; nextTick(() => cardEl.value?.scrollTo({ top: 9999, behavior: 'smooth' })) }
  const submit = async () => { const d = dec.value; dec.value = ''; ElMessage.success('已发给顾客'); await decide(c.value, d, why.value) }
  const brief = (m: any) => m.text || ({ steps: '看图步骤', confirm: m.title, result: m.title + '，' + m.no, plan: '拆成 ' + (m.items || []).length + ' 件事' } as any)[m.type] || ''
  watch(() => [S.chat.length, S.curCase, c.value?.conv?.length], () => nextTick(() => conv.value && (conv.value.scrollTop = conv.value.scrollHeight)), { immediate: true })
</script>
<style scoped lang="scss">
  .desk { display: flex; flex-direction: column; height: 100%; overflow: hidden; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 22px; }
  .tabs { display: flex; flex-shrink: 0; gap: 10px; padding: 14px 16px 0; overflow-x: auto; scrollbar-width: none; }
  .tb { display: flex; flex: 0 0 auto; gap: 10px; align-items: center; min-width: 250px; padding: 9px 12px; cursor: pointer; background: var(--art-gray-100); border: 1.5px solid transparent; border-radius: 15px; transition: 0.25s; &:hover { background: var(--art-gray-200); } &.on { background: color-mix(in srgb, var(--theme-color) 9%, var(--default-box-color)); border-color: color-mix(in srgb, var(--theme-color) 55%, transparent); } &.fresh { animation: gl 1.4s 4; } .av { display: grid; flex-shrink: 0; place-items: center; width: 36px; height: 36px; font-size: 14px; color: #fff; background: linear-gradient(135deg, #7b9bff, #4f7bf7); border-radius: 12px; } .ti { flex: 1; min-width: 0; b { display: block; font-size: 13.5px; color: var(--art-gray-900); } span { font-size: 12px; color: var(--art-gray-600); white-space: nowrap; } } em { padding: 2px 9px; font-size: 11px; font-style: normal; color: #9a4b12; background: #fff0e2; border-radius: 10px; &.s已结案, &.s已决定 { color: #0b6f63; background: #dcf5f0; } } }
  .none { display: grid; flex: 1; place-content: center; justify-items: center; gap: 6px; color: var(--art-gray-600); text-align: center; .art-svg-icon { font-size: 40px; color: var(--art-gray-400); } b { font-size: 15px; color: var(--art-gray-800); } p { max-width: 300px; margin: 0; font-size: 13px; line-height: 1.6; } }
  .main { display: flex; flex: 1; gap: 14px; min-height: 0; padding: 14px 16px 16px; }
  .card { flex: 1; min-width: 0; padding: 0 4px 4px 0; overflow: hidden auto; scrollbar-width: thin; }
  .hd { display: flex; gap: 14px; align-items: center; padding: 18px 20px; color: #fff; background: linear-gradient(120deg, #2f55d4, #5b84ff 62%, #7fb2ff); border-radius: 18px; box-shadow: 0 16px 30px -20px #3f6df3; .hl { flex: 1; min-width: 0; } small { padding: 2px 10px; font-size: 11.5px; background: rgb(255 255 255 / 22%); border-radius: 10px; } h3 { margin: 8px 0 3px; font-size: 24px; font-weight: 700; color: #fff; letter-spacing: 1px; } p { margin: 0; font-size: 13.5px; opacity: 0.94; } .hr { position: relative; width: 104px; .pic { height: 74px; padding: 4px; background: rgb(255 255 255 / 92%); border-radius: 15px; } } .lt { position: absolute; right: -6px; bottom: -8px; padding: 2px 10px; font-size: 12px; font-weight: 600; color: #fff; background: #e8590c; border-radius: 11px; &.g { color: #0b6f63; background: #dcf5f0; } } }
  .rows { padding: 12px 2px 4px; }
  .fr { display: flex; gap: 10px; align-items: center; padding: 9px 12px; margin-bottom: 6px; cursor: pointer; background: var(--art-gray-100); border: 1.5px solid transparent; border-radius: 13px; transition: opacity 0.2s, background 0.3s, border-color 0.2s; &:hover { border-color: #ffb547; } .fi { flex-shrink: 0; font-size: 17px; color: var(--theme-color); } .k { flex-shrink: 0; width: 74px; font-size: 12.5px; color: var(--art-gray-600); } b { flex: 1; min-width: 0; font-size: 13.5px; font-weight: 500; color: var(--art-gray-900); } em { padding: 1px 9px; font-size: 11px; font-style: normal; border-radius: 9px; &.系统 { color: #2f55c9; background: #e6eeff; } &.资料 { color: #0b6f63; background: #dcf5f0; } &.顾客 { color: #9a4b12; background: #fff0e2; } } &.hot { animation: land 0.9s; } &.nw { background: color-mix(in srgb, #ffb547 16%, var(--default-box-color)); } }
  .wait { opacity: 0; }
  .cl { display: grid; grid-template-columns: 1fr 64px 1fr; align-items: stretch; padding: 12px; margin: 4px 2px 10px; background: color-mix(in srgb, #ee7b3c 9%, var(--default-box-color)); border: 1.5px solid color-mix(in srgb, #ee7b3c 40%, transparent); border-radius: 15px; transition: opacity 0.4s; .cs { padding: 9px 12px; font-size: 13px; color: var(--art-gray-900); cursor: pointer; background: var(--default-box-color); border-radius: 11px; small { display: block; margin-bottom: 2px; color: var(--art-gray-600); } } .ne { position: relative; display: grid; place-items: center; &::before { position: absolute; inset: 50% 0 auto; content: ''; border-top: 2px dashed #ee7b3c; } span { z-index: 1; padding: 4px 8px; font-size: 11.5px; color: #fff; background: #d9622b; border-radius: 10px; } } p { grid-column: 1/4; margin: 8px 0 0; font-size: 12.5px; color: var(--art-gray-700); text-align: center; } }
  .lk { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 0 2px 10px; transition: opacity 0.4s; span { font-size: 13px; color: var(--art-gray-600); } button { display: flex; gap: 5px; align-items: center; padding: 6px 12px; font-size: 13px; color: var(--theme-color); cursor: pointer; background: transparent; border: 1.5px dashed color-mix(in srgb, var(--theme-color) 60%, transparent); border-radius: 12px; transition: 0.2s; i { padding: 0 7px; font-size: 11px; font-style: normal; color: #fff; background: var(--theme-color); border-radius: 7px; } &:hover, &.on { background: color-mix(in srgb, var(--theme-color) 10%, transparent); } } }
  .tri { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; padding: 0 2px 12px; transition: opacity 0.4s; div { padding: 10px 12px; font-size: 12.5px; line-height: 1.55; color: var(--art-gray-900); background: var(--art-gray-100); border-radius: 13px; } small { display: block; margin-bottom: 2px; color: var(--art-gray-600); } }
  .dec { position: sticky; bottom: -4px; z-index: 5; padding: 12px 4px 6px; background: var(--default-box-color); border-top: 1px solid var(--art-card-border); .dt { margin-bottom: 9px; font-size: 13.5px; font-weight: 600; color: var(--art-gray-900); } .opts { display: grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap: 10px; button { display: flex; gap: 8px; align-items: center; justify-content: center; padding: 13px 8px; font-size: 15px; color: var(--art-gray-800); cursor: pointer; background: var(--default-box-color); border: 1.5px solid var(--default-border); border-radius: 15px; transition: 0.22s; b { font-size: 13.5px; font-weight: 600; } &:hover { border-color: var(--theme-color); transform: translateY(-2px); box-shadow: 0 12px 20px -14px var(--theme-color); } &.on { color: #fff; background: linear-gradient(125deg, #3f6df3, #6a8cff); border-color: transparent; } } } .dw { display: grid; gap: 10px; margin-top: 12px; animation: up 0.3s; } .ch { display: flex; flex-wrap: wrap; gap: 8px; button { padding: 5px 12px; font-size: 12.5px; color: var(--art-gray-700); cursor: pointer; background: var(--art-gray-200); border: 0; border-radius: 11px; &.on { color: var(--theme-color); background: color-mix(in srgb, var(--theme-color) 14%, transparent); } } } .pv { padding: 11px 14px; font-size: 13.5px; color: var(--art-gray-900); background: color-mix(in srgb, #12a594 11%, var(--default-box-color)); border-radius: 6px 15px 15px; small { display: block; color: var(--art-gray-600); } } .kp { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 12px; font-size: 13px; color: var(--art-gray-700); } .hint { display: block; margin-top: 8px; color: var(--art-gray-600); } &.done { display: flex; gap: 8px; align-items: center; font-size: 13px; color: #0b6f63; } }
  .side { display: flex; flex-direction: column; width: 270px; overflow: hidden; background: var(--art-gray-100); border-radius: 18px; .sd { display: flex; justify-content: space-between; padding: 13px 16px 9px; font-size: 13.5px; font-weight: 600; color: var(--art-gray-900); a { font-weight: 400; color: var(--theme-color); cursor: pointer; } } dl { display: grid; flex: 1; grid-template-columns: auto 1fr; gap: 10px 14px; align-content: start; padding: 6px 16px; margin: 0; font-size: 13px; dt { color: var(--art-gray-600); } dd { margin: 0; color: var(--art-gray-900); } } }
  .cv { flex: 1; min-height: 0; padding: 4px 13px; overflow: hidden auto; scrollbar-width: thin; }
  .cm { margin-bottom: 10px; font-size: 12.5px; line-height: 1.55; color: var(--art-gray-900); small { display: block; margin-bottom: 2px; font-size: 11px; color: var(--art-gray-600); } > div { display: inline-block; max-width: 92%; padding: 7px 11px; text-align: left; background: var(--default-box-color); border-radius: 5px 13px 13px; transition: 0.3s; } em { display: block; font-style: normal; color: #b4540f; } &.staff { text-align: right; > div { color: #0b5f55; background: #dcf5f0; border-radius: 13px 5px 13px 13px; } } &.me > div { background: #fff3e6; color: #6b3a10; } &.sys { text-align: center; > div { padding: 2px 10px; font-size: 11px; color: var(--art-gray-600); background: transparent; } } &.hit > div { box-shadow: 0 0 0 3px #ffb547; } }
  .cb { padding: 10px 12px 12px; :deep(.el-textarea__inner) { border-radius: 12px; } .el-button { width: 100%; margin-top: 8px; border-radius: 12px; } }
  @keyframes land { 0% { background: #ffe3b0; transform: scale(1.025); box-shadow: 0 0 0 4px #ffb54766; } }
  @keyframes gl { 50% { box-shadow: 0 0 0 4px color-mix(in srgb, var(--theme-color) 28%, transparent); } }
  @keyframes up { from { opacity: 0; transform: translateY(10px); } }
</style>
