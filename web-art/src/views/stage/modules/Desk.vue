<!-- 人工客服工作台 -->
<template>
  <ElCard class="desk" shadow="never">
    <ElTabs :model-value="S.curCase" type="card" class="tabs" @tab-click="onTab">
      <ElTabPane v-for="x in list" :key="x.id" :name="x.id"><template #label><div class="tb" :class="{ on: S.curCase == x.id, fresh: x.fresh.length }"><ElAvatar :size="30">{{ (x.who || '林*')[0] }}</ElAvatar><div class="ti"><b>{{ x.title }}</b><br /><ElText type="info" size="small">{{ x.who || '林*' }}，{{ x.order ? S.orders[x.order].item : '未关联订单' }}</ElText></div><ElTag size="small" :type="STC(x)" :class="'s' + x.st">{{ x.fresh.length ? x.fresh.slice(-1)[0] : x.st }}</ElTag></div></template></ElTabPane>
    </ElTabs>
    <div v-if="c" class="main">
      <div ref="cardEl" class="card">
        <ElCard class="hd" shadow="never">
          <div class="hl"><ElTag type="primary" size="small">要你定</ElTag><h3>{{ c.title }}</h3><p>{{ c.one }}</p></div>
          <div v-if="o" class="hr"><div class="pic"><DeviceArt :kind="o.kind" /></div><ElTag v-if="late > 0 && c.intent == 'return'" class="lt" type="danger" effect="dark">超期 {{ late }} 天</ElTag><ElTag v-else class="lt g" type="success" effect="dark">签收 {{ o.days }} 天</ElTag></div>
        </ElCard>
        <div class="rows">
          <ElCard v-for="(f, i) in c.facts" :key="i" class="fr" :class="{ wait: waiting(i), hot: justIn(i), nw: f.isNew }" :shadow="f.isNew ? 'always' : 'never'" :data-fact="i" @mouseenter="hover(f.ref, $event)" @mouseleave="$emit('hover', null)" @click="jump(f.ref)"><ArtSvgIcon :icon="ICON[f.k] || 'ri:chat-quote-line'" class="fi" /><span class="k">{{ f.k }}</span><b>{{ f.v }}<span v-if="f.media" class="mm"><template v-for="u in f.media" :key="u"><img v-if="f.kind != 'video'" :src="u" @click.stop="see = { url: u, kind: 'image' }" /><ElButton v-else class="vd" circle size="small" type="info" @click.stop="see = { url: u, kind: 'video' }"><ArtSvgIcon icon="ri:play-fill" /></ElButton></template></span></b><ElTag size="small" :type="SRC[f.src] as any" :class="f.src">{{ f.src }}</ElTag></ElCard>
          <ElCard v-for="(e, i) in c.extra" :key="'e' + i" class="fr nw" shadow="always" @mouseenter="hover(e.ref, $event)" @mouseleave="$emit('hover', null)" @click="jump(e.ref)"><ArtSvgIcon icon="ri:chat-new-line" class="fi" /><span class="k">补充</span><b>{{ e.t }}<span v-if="e.media && e.media.length" class="mm"><template v-for="u in e.media" :key="u"><img v-if="e.kind != 'video'" :src="u" @click.stop="see = { url: u, kind: 'image' }" /><ElButton v-else class="vd" circle size="small" type="info" @click.stop="see = { url: u, kind: 'video' }"><ArtSvgIcon icon="ri:play-fill" /></ElButton></template></span></b><ElTag size="small" type="warning" class="顾客">顾客</ElTag></ElCard>
        </div>
        <ElCard v-for="(x, i) in c.clash" :key="'c' + i" class="cl" :class="{ wait: waiting('c') }" shadow="never" data-fact="c">
          <div class="cg">
            <ElCard class="cs" shadow="never" header="顾客说" @mouseenter="hover(x.ra, $event)" @mouseleave="$emit('hover', null)" @click="jump(x.ra)">{{ x.a.replace('顾客说：', '') }}</ElCard>
            <ElTag class="ne" type="danger" effect="dark">对不上</ElTag>
            <ElCard class="cs" shadow="never" header="商品页写" @click="jump(x.rb)">{{ x.b.replace('商品页写：', '') }}</ElCard>
          </div>
          <p>{{ x.c }}</p>
        </ElCard>
        <div v-if="c.lack.length" class="lk" :class="{ wait: waiting('l') }" data-fact="l"><ElText type="info">还缺</ElText><ElButton v-for="l in c.lack" :key="l.t" type="primary" size="small" :plain="lackOf != l.t" :class="{ on: lackOf == l.t }" @click="askLack(l)"><ArtSvgIcon icon="ri:question-line" />{{ l.t }}<ElTag size="small" effect="dark" class="ml-1">去问</ElTag></ElButton></div>
        <ElDescriptions class="tri" :class="{ wait: waiting('d') }" data-fact="d" :column="3" direction="vertical" size="small" border>
          <ElDescriptionsItem label="AI 已经做了">{{ c.did.join('、') || '还没有' }}</ElDescriptionsItem>
          <ElDescriptionsItem label="卡在哪">{{ c.stuck }}</ElDescriptionsItem>
          <ElDescriptionsItem label="答应过顾客">{{ c.prom }}</ElDescriptionsItem>
        </ElDescriptions>
        <ElCard v-if="['等人工', '处理中'].includes(c.st)" class="dec" shadow="always" header="你的决定">
          <div class="opts"><ElButton v-for="d in DECS[c.intent]" :key="d" size="large" :type="dec == d ? 'primary' : ''" @click="choose(d)"><ArtSvgIcon :icon="DICON[d] || 'ri:check-line'" /><b>{{ d }}</b></ElButton></div>
          <div v-if="dec" ref="dw" class="dw"><div class="ch"><ElCheckTag v-for="w in WHYS[dec]" :key="w" :checked="why == w" @change="why = w">{{ w }}</ElCheckTag></div><ElInput v-model="why" placeholder="理由" /><ElAlert class="pv" type="success" :closable="false" title="顾客会看到" :description="decText(c, dec, why)" /><ElButton type="primary" size="large" class="w-full" :disabled="!why" @click="submit">确认并发给顾客</ElButton></div>
        </ElCard>
        <ElCard v-else-if="c.st == '已决定'" class="dec" shadow="always"><ElAlert class="pv ok" type="success" :closable="false" title="已决定" :description="`${c.dec}，${c.why}`" /><div class="kp"><span>要不要留作知识</span><ElRadioGroup v-model="keep"><ElRadioButton v-for="k in ['不用', '改已有', '存为新知识']" :key="k" :value="k" :disabled="c.exc && k != '不用'">{{ k }}</ElRadioButton></ElRadioGroup><ElButton type="primary" @click="closeCase(c, keep)">结案</ElButton></div><ElText v-if="c.exc" type="info" size="small" class="hint">破例的决定不能变成知识，免得以后人人照办。</ElText></ElCard>
        <ElAlert v-else class="dec done" type="success" :closable="false" show-icon :title="`已结案：${c.dec}，${c.why}。留作知识：${c.keep}`" />
      </div>
      <ElCard class="side" shadow="never">
        <template #header><div class="sd">{{ doc ? doc.t : '和顾客的对话' }}<ElLink v-if="doc" type="primary" :underline="false" @click="doc = null">回到对话</ElLink></div></template>
        <ElDescriptions v-if="doc" :column="1" size="small" border><ElDescriptionsItem v-for="r in doc.rows" :key="r[0]" :label="r[0]">{{ r[1] }}</ElDescriptionsItem></ElDescriptions>
        <div v-else ref="conv" class="cv"><div v-for="m in c.conv || S.chat" :key="m.id" class="cm" :class="[m.who, { hit: focus == m.id }]" :data-mid="m.id"><ElText v-if="m.who != 'sys'" type="info" size="small" class="who">{{ WHO[m.who] }}</ElText><ElText v-if="m.who == 'sys'" type="info" size="small" class="sysm">{{ brief(m) }}</ElText><div v-else class="bub"><span v-if="m.media && m.media.length" class="mm"><template v-for="x in m.media" :key="x.url"><img v-if="x.kind == 'image'" :src="x.url" @click.stop="see = x" /><ElButton v-else class="vd" circle size="small" type="info" @click.stop="see = x"><ArtSvgIcon icon="ri:play-fill" /></ElButton></template></span>{{ brief(m) }}<ElText v-if="m.picked && m.type == 'pick'" type="warning" size="small" class="pk">选了 {{ m.picked }}</ElText></div></div></div>
        <div class="cb"><ElInput id="reply" v-model="draft" type="textarea" :rows="3" resize="none" placeholder="回复顾客，或点“还缺”自动拟好" :disabled="c.st != '处理中'" /><ElButton type="primary" :disabled="!draft" @click="send">发给顾客</ElButton></div>
      </ElCard>
    </div>
    <ElEmpty v-else class="none" :image-size="56"><template #image><ArtSvgIcon icon="ri:inbox-2-line" class="text-5xl" /></template><template #description><b>还没有转过来的事</b><br />智能客服办不了、或顾客要找人时，会整理成交接卡出现在这里。</template></ElEmpty>
    <ElDialog :model-value="!!see" width="680" :title="see && see.kind == 'video' ? '顾客发的视频' : '顾客发的图'" append-to-body @close="see = null"><img v-if="see && see.kind == 'image'" :src="see.url" style="width: 100%; border-radius: 8px" /><video v-else-if="see" :src="see.url" controls autoplay style="width: 100%; border-radius: 8px"></video></ElDialog>
  </ElCard>
</template>
<script setup lang="ts">
  import { S, caseOf, openCase, staffSay, decide, closeCase, DECS, WHYS, decText } from '@/demo/ui.js'
  import { ElMessage } from 'element-plus'
  import DeviceArt from './DeviceArt.vue'
  const props = defineProps<{ landing: { cid: string; done: any[] } | null }>()
  const emit = defineEmits(['hover'])
  const see = ref<any>(null)
  const ICON: Record<string, string> = { 顾客发的图: 'ri:image-line', 顾客发的视频: 'ri:video-line', 订单: 'ri:shopping-bag-3-line', 退货规则: 'ri:book-2-line', 遇到的问题: 'ri:error-warning-line', 试过什么: 'ri:tools-line', 想约时间: 'ri:calendar-line' }
  const DICON: Record<string, string> = { 同意退货: 'ri:arrow-go-back-line', 不同意退货: 'ri:close-circle-line', 先上门调试: 'ri:tools-line', 已电话约好: 'ri:phone-line', 请顾客换时间: 'ri:calendar-line', 已解答: 'ri:chat-check-line', 不在服务范围: 'ri:close-circle-line', 同意换货: 'ri:exchange-line', 改为保修维修: 'ri:tools-line', 同意免费保修: 'ri:tools-line', 按付费维修: 'ri:money-cny-circle-line' }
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
  const onTab = (p: any) => open(list.value.find((x: any) => x.id === p.paneName))
  const SRC: Record<string, string> = { 系统: 'primary', 资料: 'success', 顾客: 'warning' }
  const STC = (x: any) => (x.st === '已结案' || x.st === '已决定' ? 'success' : 'warning')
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
  .desk { height: 100%; overflow: hidden; border-radius: 22px; > :deep(.el-card__body) { display: flex; flex-direction: column; height: 100%; padding: 0; } }
  .tabs { flex-shrink: 0; padding: 10px 16px 0; :deep(.el-tabs__header) { margin: 0; } :deep(.el-tabs__item) { height: auto; padding: 6px 12px; } }
  .tb { display: flex; gap: 10px; align-items: center; min-width: 230px; &.fresh { animation: gl 1.4s 4; } .ti { flex: 1; min-width: 0; text-align: left; } }
  .none { flex: 1; }
  .main { display: flex; flex: 1; gap: 14px; min-height: 0; padding: 14px 16px 16px; }
  .card { flex: 1; min-width: 0; padding: 0 4px 4px 0; overflow: hidden auto; scrollbar-width: thin; }
  .hd { :deep(.el-card__body) { display: flex; gap: 14px; align-items: center; } .hl { flex: 1; min-width: 0; } h3 { margin: 8px 0 3px; font-size: 22px; font-weight: 700; } p { margin: 0; font-size: 13.5px; } .hr { position: relative; width: 104px; .pic { height: 74px; padding: 4px; background: #fff; border-radius: 12px; } } .lt { position: absolute; right: -6px; bottom: -8px; } }
  .rows { display: flex; flex-direction: column; gap: 6px; padding: 12px 2px 4px; }
  .mm { display: inline-flex; gap: 6px; margin: 0 6px; vertical-align: middle; img { width: 46px; height: 46px; object-fit: cover; cursor: zoom-in; border-radius: 8px; } .vd { width: 46px; height: 46px; border-radius: 8px; } }
  .fr { cursor: pointer; transition: opacity 0.2s; :deep(.el-card__body) { display: flex; gap: 10px; align-items: center; padding: 9px 12px; } .fi { flex-shrink: 0; font-size: 17px; color: var(--theme-color); } .k { flex-shrink: 0; width: 74px; font-size: 12.5px; color: var(--el-text-color-secondary); } b { flex: 1; min-width: 0; font-size: 13.5px; font-weight: 500; } &.hot { animation: land 0.9s; } }
  .wait { opacity: 0; }
  .cl { margin: 8px 2px 10px; transition: opacity 0.4s; .cg { display: grid; grid-template-columns: 1fr 64px 1fr; gap: 8px; align-items: center; } .cs { cursor: pointer; } .ne { justify-self: center; } p { margin: 8px 0 0; font-size: 12.5px; text-align: center; } }
  .lk { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 6px 2px 10px; transition: opacity 0.4s; .el-button { margin: 0; } }
  .tri { padding: 0 2px 12px; transition: opacity 0.4s; }
  .dec { position: sticky; bottom: -4px; z-index: 5; .opts { display: grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap: 10px; .el-button { margin: 0; } } .dw { display: grid; gap: 10px; margin-top: 12px; animation: up 0.3s; } .ch { display: flex; flex-wrap: wrap; gap: 8px; } .kp { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 12px; } .hint { display: block; margin-top: 8px; } }
  .side { display: flex; flex-direction: column; width: 270px; overflow: hidden; :deep(.el-card__header) { padding: 10px 14px; } :deep(.el-card__body) { display: flex; flex: 1; flex-direction: column; min-height: 0; padding: 8px 12px; } .sd { display: flex; justify-content: space-between; font-weight: 600; } }
  .cv { flex: 1; min-height: 0; overflow: hidden auto; scrollbar-width: thin; }
  .cm { margin-bottom: 10px; .who { display: block; } .bub { width: fit-content; max-width: 92%; padding: 6px 10px; font-size: 13px; line-height: 1.55; text-align: left; white-space: pre-wrap; border-radius: 10px; color: var(--el-text-color-primary); background: var(--el-fill-color-light); }
    &.me .bub { background: var(--el-color-warning-light-9); } &.staff .bub { background: var(--el-color-success-light-9); } &.hit .bub { outline: 2px solid var(--el-color-primary); } .pk { display: block; } &.staff { text-align: right; .bub { margin-left: auto; } } &.sys { text-align: center; } }
  .cb { padding-top: 8px; .el-button { width: 100%; margin-top: 8px; } }
  @keyframes land { 0% { transform: scale(1.025); } }
  @keyframes gl { 50% { box-shadow: 0 0 0 4px color-mix(in srgb, var(--theme-color) 28%, transparent); } }
  @keyframes up { from { opacity: 0; transform: translateY(10px); } }
</style>
