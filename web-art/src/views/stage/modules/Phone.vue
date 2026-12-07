<!-- 顾客手机 -->
<template>
  <div class="phone">
    <div class="screen">
      <header class="ph">
        <div class="pst"><span>{{ clock }}</span><span class="isl"></span><span class="sig"><ArtSvgIcon icon="ri:signal-wifi-fill" /><ArtSvgIcon icon="ri:battery-2-fill" /></span></div>
        <div class="pt"><div class="logo"><ArtSvgIcon icon="ri:router-fill" /></div><div class="nm"><b>{{ SHOP }}旗舰店</b><small><i></i>{{ held ? '人工客服小周为你服务' : '智能客服在线，随时可转人工' }}</small></div><button class="hm" @click="go('转人工')"><ArtSvgIcon icon="ri:customer-service-2-line" />人工</button></div>
        <div v-if="live" class="prog"><template v-for="(t, i) in ['已转给人工', '客服正在看', '已有结果']" :key="t"><i v-if="i" class="ln" :class="{ on: pstep >= i }"></i><span :class="{ on: pstep >= i, cur: pstep == i }"><em><ArtSvgIcon v-if="pstep > i || (i == 2 && pstep == 2)" icon="ri:check-line" /></em>{{ t }}</span></template></div>
      </header>
      <div ref="box" class="pb">
        <div class="hello"><h2>林晓，你好</h2><p>订单的事可以直接点，别的直接说。</p>
          <div v-for="o in orders()" :key="o.id" class="oc" :data-order="o.id"><div class="pic"><DeviceArt :kind="o.kind" /></div><div class="oi"><b>{{ o.item }}</b><span>{{ o.price }} 元，签收 {{ o.days }} 天</span><em>{{ o.st }}</em></div><div class="ob"><button @click="entryOrder('办退货:' + o.id)">退货</button><button @click="entryOrder('约上门:' + o.id)">约上门</button><button @click="entry(o.kind == '套装' ? '卧室信号弱怎么办' : '路由器连不上网')">怎么用</button></div></div>
          <div class="sug"><button v-for="q in sug" :key="q" @click="entry(q)">{{ q }}</button></div>
        </div>
        <div v-for="m in S.chat" :key="m.id" class="m" :class="[m.who, { hit: hit == m.id }]" :data-b="m.id">
          <div v-if="m.who == 'ai' || m.who == 'staff'" class="av" :class="m.who"><ArtSvgIcon :icon="m.who == 'ai' ? 'ri:sparkling-2-fill' : 'ri:user-smile-fill'" /></div>
          <div class="bd"><small v-if="m.who == 'staff'" class="wn">人工客服 小周</small>
            <div class="b" :class="[{ small: m.small, card: ['confirm', 'relay', 'steps', 'rec', 'result', 'plan'].includes(m.type) }]">
              <template v-if="m.type == 'text'"><div v-if="m.media && m.media.length" class="md"><template v-for="x in m.media" :key="x.url"><img v-if="x.kind == 'image'" :src="x.url" @click="pic = x" /><video v-else :src="x.url" controls preload="metadata"></video></template></div><TypeText v-if="m.who == 'ai'" :text="m.text" :ts="m.ts" /><template v-else>{{ m.text }}</template><div v-if="m.src" class="src"><a @click="showSrc(m)"><ArtSvgIcon icon="ri:links-line" />{{ m.src }}</a><a v-if="m.kid && !m.un" @click="unsolved(m)">没解决</a></div><div v-if="m.btn" class="acts"><button v-for="b in m.btn" :key="b" class="pri" :disabled="!!m.used" @click="go(b, m)">{{ b.split(':')[0] }}</button></div></template>
              <div v-else-if="m.type == 'decision'" class="decb"><ArtSvgIcon icon="ri:chat-check-fill" />{{ m.text }}</div>
              <template v-else-if="m.type == 'plan'"><b>你问了 {{ m.items.length }} 件事，我一件件来</b><ul class="plan"><li v-for="i in m.items" :key="i.t" :class="{ ok: i.ok }"><em><ArtSvgIcon v-if="i.ok" icon="ri:check-line" /></em>{{ i.t }}</li></ul></template>
              <template v-else-if="m.type == 'steps'"><b>{{ m.text }}</b><div class="sp"><i v-for="(s, k) in m.steps" :key="k" :class="{ on: k <= m.at_ }"></i></div><p class="st">第 {{ m.at_ + 1 }} 步　{{ m.steps[m.at_].t }}</p><img v-if="m.steps[m.at_].img" class="stpic" :src="m.steps[m.at_].img" @click="zoom = m.steps[m.at_]" /><Shot v-else-if="m.steps[m.at_].s" :s="m.steps[m.at_].s" :b="m.steps[m.at_].b" @zoom="zoom = m.steps[m.at_]" />
                <div v-if="!m.fin" class="acts"><button v-if="m.at_" @click="m.at_--">上一步</button><button class="pri" @click="next(m)">{{ m.at_ < m.steps.length - 1 ? '好了，下一步' : '好了，完成' }}</button><button @click="m.dif = !m.dif">我这里不一样</button></div><div v-else class="fin"><ArtSvgIcon icon="ri:check-double-line" />已完成全部步骤</div>
                <div v-if="m.dif && !m.diff" class="acts"><button v-for="d in ['没这个按钮', '点了没反应', '页面不一样']" :key="d" @click="bad(m, d)">{{ d }}</button></div>
                <div class="src"><a @click="showSrc(m)"><ArtSvgIcon icon="ri:links-line" />{{ m.src }}</a><a v-if="!m.un" @click="unsolved(m)">没解决</a></div></template>
              <template v-else-if="m.type == 'pick'">{{ m.text }}<div class="acts"><button v-for="o in m.opts" :key="o.v" :class="{ sel: m.picked == o.v }" :disabled="!!m.picked" @click="pick(m, o.v)">{{ o.t }}</button></div></template>
              <template v-else-if="m.type == 'try'">{{ m.text }}<div class="acts"><button class="pri" :disabled="!!m.picked" @click="((m.picked = 1), entry('路由器连不上网'))">先试两步</button><button :disabled="!!m.picked" @click="((m.picked = 1), confirmCard('return', m.oid))">直接退货</button></div></template>
              <template v-else-if="m.type == 'orders'">{{ m.text }}<div v-for="o in orders(m.only)" :key="o.id" class="oc in"><div class="pic"><DeviceArt :kind="o.kind" /></div><div class="oi"><b>{{ o.item }}</b><span>{{ o.id }}，签收 {{ o.days }} 天</span><em>{{ o.st }}</em></div></div></template>
              <template v-else-if="m.type == 'confirm'"><div class="ct"><ArtSvgIcon icon="ri:shield-check-fill" />{{ m.title }}</div><dl><template v-for="r in m.rows" :key="r[0]"><dt>{{ r[0] }}</dt><dd>{{ r[1] }}</dd></template></dl><div v-if="!m.off" class="acts"><button class="pri" @click="confirmOp(m, 1)">确认办理</button><button @click="confirmOp(m, 0)">先不办</button></div><div v-else class="fin">{{ m.off }}</div></template>
              <template v-else-if="m.type == 'result'"><div class="rs"><span><ArtSvgIcon icon="ri:check-line" /></span><b>{{ m.title }}</b><small>单号 {{ m.no }}</small></div><p class="st">{{ m.next }}</p></template>
              <template v-else-if="m.type == 'rec'">{{ m.text }}<div v-for="(v, k) in RECF" :key="k" class="rec"><span>{{ k }}</span><button v-for="x in v" :key="x" :class="{ sel: m.f[k] == x }" :disabled="!!m.got" @click="recPick(m, k, x)">{{ x }}</button></div>
                <div v-if="m.got" class="cmp"><div v-for="p in PRODUCTS" :key="p.id" :class="{ best: p.id == m.got }"><em v-if="p.id == m.got">更合适</em><div class="pic"><DeviceArt :kind="p.id == 'p2' ? '套装' : '单台'" /></div><b>{{ p.t }}</b><strong>{{ p.price }} 元</strong><span>{{ p.area }}</span><span>{{ p.dev }}</span><span>{{ p.inst }}</span></div></div><p v-if="m.over" class="warn">你家超过 120 平，资料只写到 120 平，信号我不能保证。</p></template>
              <template v-else-if="m.type == 'relay'"><div class="ct"><ArtSvgIcon icon="ri:file-list-3-fill" />{{ m.text }}</div><template v-for="c in [caseOf(m.cid)]" :key="c.id"><div class="one">{{ c.one }}</div>
                <div v-for="(f, i) in c.facts" :key="i" class="rr" :class="{ ed: f.ed && !m.off }" :data-rl="i" @click="f.ed && !m.off && (editing = m.id + i)"><span>{{ f.k }}</span><input v-if="editing == m.id + i" v-model="f.v" autofocus @blur="editing = ''" @keyup.enter="editing = ''" /><b v-else>{{ f.v }}<ArtSvgIcon v-if="f.ed && !m.off" icon="ri:pencil-line" /></b></div></template>
                <input v-if="m.add && !m.off" v-model="m.addt" class="addi" placeholder="写一句，回车加上" @keyup.enter="addLine(m)" />
                <div v-if="!m.off" class="acts"><button class="pri" data-act="relay" @click="emit('handoff', m)">对，转过去</button><button @click="m.add = !m.add">补充一句</button></div><div v-else class="fin"><ArtSvgIcon icon="ri:check-double-line" />已转告</div></template>
            </div><small v-if="seenOk(m).length" class="seen"><ArtSvgIcon icon="ri:eye-line" />AI 看图：<b>{{ seenOk(m).join('；') }}</b>· 仅供参考</small></div>
        </div>
        <div v-if="S.status" class="m ai"><div class="av ai sp1"><ArtSvgIcon icon="ri:sparkling-2-fill" /></div><div class="bd"><div class="b think"><i></i><i></i><i></i>{{ S.status }}</div></div></div>
      </div>
      <footer class="pf">
        <div v-if="files.length" class="att"><div v-for="(f, i) in files" :key="f.url" class="th"><img v-if="f.kind == 'image'" :src="f.url" /><span v-else><ArtSvgIcon icon="ri:video-line" />视频</span><i v-if="f.busy" class="ld"></i><b @click="files.splice(i, 1)">×</b></div></div>
        <div class="inp"><label class="up" title="发图片或视频"><ArtSvgIcon icon="ri:image-add-line" /><input id="pick" type="file" accept="image/*,video/*" multiple hidden @change="attach" /></label><input id="say" v-model="txt" :placeholder="files.length ? '说说是什么情况（可不填）' : '直接说你的问题'" @keyup.enter="send" /><button :disabled="(!txt.trim() && !files.length) || files.some((f) => f.busy)" @click="send"><ArtSvgIcon icon="ri:arrow-up-line" /></button></div>
      </footer>
    </div>
    <ElDialog :model-value="!!pic" width="640" title="顾客发的图" append-to-body @close="pic = null"><img v-if="pic" :src="pic.url" style="width: 100%; border-radius: 8px" /></ElDialog>
    <ElDialog :model-value="!!zoom" width="620" :title="zoom?.t" append-to-body @close="zoom = null"><img v-if="zoom?.img" :src="zoom.img" style="width: 100%; border-radius: 10px" /><Shot v-else-if="zoom" :s="zoom.s" :b="zoom.b" big /></ElDialog>
    <ElDialog :model-value="!!src" width="460" title="这句话的依据" append-to-body @close="src = null"><div v-if="src"><b>{{ src.t }}</b><p style="margin: 10px 0">{{ src.a }}</p><ElTag type="info">{{ src.src }}</ElTag></div></ElDialog>
  </div>
</template>
<script setup lang="ts">
  import { S, SHOP, PRODUCTS, say, go0, live as LIVE, upload, push, caseOf, confirmOp, confirmCard, pick, doRec, startRun, startReturn, pickSlot, handoff, noteDiff, noteUnsolved } from '@/demo/ui.js'
  import { ElMessage } from 'element-plus'
  import TypeText from './TypeText.vue'
  import DeviceArt from './DeviceArt.vue'
  import Shot from './Shot.vue'

  defineProps<{ hit?: string }>()
  const emit = defineEmits(['handoff'])
  const RECF: Record<string, string[]> = { 面积: ['80 平以内', '80～120 平', '120 平以上'], 房间: ['1～2 间', '3 间', '4 间以上'], 宽带: ['300M', '500M', '1000M'] }
  const sug = ['怎么改 Wi-Fi 密码', '帮我选一款', '卧室信号弱怎么办', '几天能退']
  const txt = ref(''), box = ref<HTMLElement>(), zoom = ref<any>(null), src = ref<any>(null), editing = ref('')
  const clock = useDateFormat(useNow({ interval: 10000 }), 'HH:mm')
  const live = computed(() => S.cases.find((c: any) => !c.conv && ['等人工', '处理中', '已决定'].includes(c.st)))
  const held = computed(() => S.cases.some((c: any) => !c.conv && c.st === '处理中'))
  const pstep = computed(() => (!live.value ? -1 : live.value.st === '等人工' ? 0 : live.value.st === '处理中' ? 1 : 2))
  const orders = (only?: string) => Object.entries<any>(S.orders).filter(([k, o]) => o.c === S.me && (!only || k === only)).map(([id, o]) => ({ id, ...o }))
  const go = (b: string, m?: any) => go0(b, m)
  const entry = (t: string) => { S.track.点首页入口++; say(t, [], '点快捷问题') }
  const entryOrder = (b: string) => { S.track.点首页入口++; go0(b) }
  const files = ref<any[]>([]), pic = ref<any>(null)
  const seenOk = (m: any) => (m.seen || []).filter((x: string) => /^(指示灯|设置页)[:：]/.test(x)).map((x: string) => x.replace(/^(指示灯|设置页)[:：]\s*/, ''))
  // 选了图片视频：先显示缩略图，同时传到后端
  const attach = async (e: Event) => {
    const el = e.target as HTMLInputElement
    for (const f of Array.from(el.files || []).slice(0, 4 - files.value.length)) {
      const kind = f.type.startsWith('video') ? 'video' : 'image'
      const it = reactive<any>({ url: URL.createObjectURL(f), kind, busy: LIVE.on })
      files.value.push(it)
      if (LIVE.on) upload(f).then((r: any) => Object.assign(it, { url: r.url, busy: false })).catch((err: any) => { files.value.splice(files.value.indexOf(it), 1); ElMessage.warning(err.message) })
    }
    el.value = ''
  }
  const send = () => {
    const t = txt.value, md = files.value.map((f) => ({ url: f.url, kind: f.kind }))
    if (!t.trim() && !md.length) return
    txt.value = ''; files.value = []
    if (LIVE.on || !md.length) return say(t, md)
    push('me', 'text', { text: t, media: md })   // 离线演示：只显示，不识图
    push('ai', 'text', { text: '离线演示看不了图。用后端打开页面，就能认指示灯照片和设置页截图。', small: true })
  }
  const bump = (k: string) => (S.track[k] = (S.track[k] || 0) + 1)
  const next = (m: any) => { S.pref.看图++; if (m.at_ < m.steps.length - 1) { m.at_++; if (m.at_ === 1) bump('翻到第 2 步') } else { m.fin = 1; bump('翻到最后') } }
  const recPick = (m: any, k: any, x: string) => { m.f[k] = x; S.pref.点选++; if (Object.values(m.f).every(Boolean)) doRec(m) }
  const addLine = (m: any) => { if (m.addt) caseOf(m.cid).facts.push({ k: '补充', v: m.addt, src: '顾客', ref: 'm:' + m.id, ed: 1 }); m.add = 0; m.addt = '' }
  const showSrc = (m: any) => { S.track.看依据++; src.value = S.kb.find((k: any) => k.id === m.kid) || { t: '出处', a: m.text, src: m.src } }
  const bad = (m: any, d: string) => noteDiff(m, d)
  const unsolved = (m: any) => noteUnsolved(m)
  onMounted(() => {
    const el = box.value!
    let h = 0
    const keep = () => { if (S.chat.length && (!h || h - el.scrollTop - el.clientHeight < 260)) el.scrollTo({ top: el.scrollHeight, behavior: h ? 'smooth' : 'auto' }); h = el.scrollHeight }
    new MutationObserver(keep).observe(el, { childList: true, subtree: true, characterData: true })
    keep()
  })
</script>
<style scoped lang="scss">
  .phone { --p: #4f7bf7; box-sizing: border-box; height: 100%; padding: 9px; background: linear-gradient(145deg, #2c3242, #11141c); border-radius: 46px; box-shadow: 0 30px 60px -22px rgb(30 48 110 / 45%), inset 0 0 0 2px #454d63; }
  .screen { display: flex; flex-direction: column; height: 100%; overflow: hidden; color: #1d2740; background: #f3f6fd; border-radius: 38px; }
  .ph { flex-shrink: 0; padding: 8px 18px 12px; color: #fff; background: linear-gradient(125deg, #3f6df3, #6a8cff 60%, #86b4ff); }
  .pst { display: flex; align-items: center; justify-content: space-between; height: 22px; padding: 0 8px; font-size: 12px; font-weight: 600; .isl { width: 84px; height: 20px; background: #0b0e16; border-radius: 12px; } .sig { display: flex; gap: 4px; } }
  .pt { display: flex; gap: 10px; align-items: center; margin-top: 10px; .logo { display: grid; place-items: center; width: 38px; height: 38px; font-size: 20px; background: rgb(255 255 255 / 22%); border-radius: 13px; } .nm { flex: 1; min-width: 0; b { display: block; font-size: 15px; } small { display: flex; gap: 5px; align-items: center; font-size: 11.5px; opacity: 0.92; i { width: 6px; height: 6px; background: #7dffc2; border-radius: 50%; } } } .hm { display: flex; gap: 4px; align-items: center; padding: 6px 12px; font-size: 12px; color: #fff; cursor: pointer; background: rgb(255 255 255 / 20%); border: 0; border-radius: 20px; &:hover { background: rgb(255 255 255 / 32%); } } }
  .prog { display: flex; align-items: center; padding: 8px 12px; margin-top: 12px; font-size: 11.5px; background: rgb(255 255 255 / 16%); border-radius: 14px; animation: pop 0.4s; span { display: flex; gap: 5px; align-items: center; opacity: 0.62; em { display: grid; place-items: center; width: 14px; height: 14px; font-size: 10px; font-style: normal; border: 1.5px solid #fff; border-radius: 50%; } &.on { opacity: 1; em { color: #3f6df3; background: #fff; } } &.cur em { animation: pulse 1.4s infinite; } } .ln { flex: 1; height: 2px; margin: 0 7px; background: rgb(255 255 255 / 30%); border-radius: 2px; transition: 0.5s; &.on { background: #fff; } } }
  .pb { flex: 1; min-height: 0; padding: 14px 14px 18px; overflow: hidden auto; scrollbar-width: none; &::-webkit-scrollbar { display: none; } }
  .hello { h2 { margin: 2px 0 2px; font-size: 20px; } p { margin: 0 0 12px; font-size: 12.5px; color: #6b7894; } }
  .oc { display: grid; grid-template-columns: 66px 1fr; gap: 4px 12px; padding: 12px; margin-bottom: 10px; background: #fff; border-radius: 18px; box-shadow: 0 6px 18px -10px rgb(50 80 160 / 28%); .pic { width: 66px; height: 52px; background: linear-gradient(160deg, #eef3ff, #dfe9ff); border-radius: 13px; } .oi { position: relative; b { display: block; font-size: 14px; } span { font-size: 12px; color: #6b7894; } em { position: absolute; top: 0; right: 0; padding: 1px 8px; font-size: 11px; font-style: normal; color: #0c7d70; background: #def6f1; border-radius: 10px; } } .ob { display: flex; grid-column: 1/3; gap: 8px; margin-top: 4px; button { flex: 1; padding: 7px 0; font-size: 12.5px; color: #3560e0; cursor: pointer; background: #eff4ff; border: 0; border-radius: 11px; transition: 0.2s; &:hover { color: #fff; background: var(--p); } } } &.in { margin: 8px 0 0; background: #f5f8ff; box-shadow: none; } }
  .sug { display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 14px; button { padding: 7px 13px; font-size: 12.5px; color: #3c4a6b; cursor: pointer; background: #fff; border: 1px solid #e0e8fa; border-radius: 18px; transition: 0.2s; &:hover { color: var(--p); border-color: var(--p); transform: translateY(-1px); } } }
  .m { display: flex; gap: 8px; margin-bottom: 12px; animation: pop 0.42s cubic-bezier(0.2, 1.2, 0.4, 1); &.me { justify-content: flex-end; } &.sys { justify-content: center; } .bd { max-width: 84%; min-width: 0; } &.me .bd { max-width: 78%; } }
  .av { display: grid; flex-shrink: 0; place-items: center; width: 28px; height: 28px; font-size: 14px; color: #fff; border-radius: 10px; &.ai { background: linear-gradient(135deg, #4f7bf7, #8fb0ff); } &.staff { background: linear-gradient(135deg, #12a594, #58d1c2); } &.sp1 { animation: pulse 1.2s infinite; } }
  .wn { display: block; margin-bottom: 3px; font-size: 11px; color: #6b7894; }
  .b { padding: 10px 13px; font-size: 13.5px; line-height: 1.6; background: #fff; border-radius: 6px 17px 17px; box-shadow: 0 4px 14px -9px rgb(50 80 160 / 30%); transition: box-shadow 0.3s; > b { display: block; } &.small { padding: 6px 12px; font-size: 12px; color: #6b7894; } &.card { width: 100%; } }
  .me .b { color: #fff; background: linear-gradient(125deg, #3f6df3, #6a8cff); border-radius: 17px 6px 17px 17px; }
  .staff .b { background: #e9f9f6; }
  .sys .b { padding: 4px 12px; font-size: 11.5px; color: #6b7894; background: #e6ecf8; border-radius: 12px; box-shadow: none; }
  .hit .b { box-shadow: 0 0 0 3px #ffb547, 0 8px 24px -8px #ffb547; }
  .think { display: flex; gap: 4px; align-items: center; color: #6b7894; i { width: 6px; height: 6px; background: var(--p); border-radius: 50%; animation: hop 1s infinite; &:nth-child(2) { animation-delay: 0.15s; } &:nth-child(3) { margin-right: 5px; animation-delay: 0.3s; } } }
  .acts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; button { padding: 7px 14px; font-size: 12.5px; color: #3560e0; cursor: pointer; background: #eff4ff; border: 0; border-radius: 12px; transition: 0.2s; &:hover:not(:disabled) { transform: translateY(-1px); } &.pri { color: #fff; background: linear-gradient(125deg, #3f6df3, #6a8cff); box-shadow: 0 8px 16px -8px #4f7bf7; } &.sel { color: #fff; background: var(--p); } &:disabled:not(.sel) { cursor: default; opacity: 0.45; box-shadow: none; } } }
  .src { display: flex; gap: 14px; padding-top: 7px; margin-top: 8px; font-size: 11.5px; border-top: 1px dashed #e3eaf8; a { display: flex; gap: 3px; align-items: center; color: #6b7894; cursor: pointer; &:hover { color: var(--p); } } }
  .sp { display: flex; gap: 4px; margin: 8px 0; i { flex: 1; height: 4px; background: #e3eaf8; border-radius: 3px; transition: 0.4s; &.on { background: var(--p); } } } .st { margin: 0 0 8px; font-size: 13px; }
  .fin { display: flex; gap: 5px; align-items: center; margin-top: 9px; font-size: 12px; color: #0c7d70; }
  .plan { padding: 0; margin: 8px 0 0; list-style: none; li { display: flex; gap: 8px; align-items: center; padding: 4px 0; em { display: grid; place-items: center; width: 17px; height: 17px; font-size: 11px; border: 1.5px solid #c9d6f2; border-radius: 50%; transition: 0.3s; } &.ok em { color: #fff; background: #12a594; border-color: #12a594; transform: scale(1.08); } } }
  .ct { display: flex; gap: 6px; align-items: center; padding-bottom: 9px; margin-bottom: 8px; font-weight: 600; color: #3560e0; border-bottom: 1px solid #edf1fb; }
  dl { display: grid; grid-template-columns: auto 1fr; gap: 5px 14px; margin: 0; font-size: 13px; dt { color: #6b7894; } dd { margin: 0; } }
  .rs { display: grid; grid-template-columns: auto 1fr; column-gap: 10px; align-items: center; margin-bottom: 6px; span { display: grid; grid-row: 1/3; place-items: center; width: 36px; height: 36px; font-size: 20px; color: #fff; background: linear-gradient(135deg, #12a594, #58d1c2); border-radius: 50%; animation: pop 0.6s cubic-bezier(0.2, 1.8, 0.4, 1); } small { color: #6b7894; } }
  .rec { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-top: 9px; span { width: 34px; font-size: 12px; color: #6b7894; } button { padding: 5px 9px; font-size: 12px; color: #3c4a6b; cursor: pointer; background: #f3f6fd; border: 0; border-radius: 10px; &.sel { color: #fff; background: var(--p); } } }
  .cmp { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 11px; > div { position: relative; display: flex; flex-direction: column; gap: 2px; padding: 10px; font-size: 11.5px; color: #6b7894; background: #f7f9fe; border: 1.5px solid transparent; border-radius: 14px; b { font-size: 12.5px; color: #1d2740; } strong { font-size: 15px; color: #1d2740; } .pic { height: 44px; } em { position: absolute; top: -8px; right: 8px; padding: 1px 8px; font-size: 10.5px; font-style: normal; color: #fff; background: var(--p); border-radius: 9px; } } .best { background: #eff4ff; border-color: var(--p); } }
  .warn { padding: 7px 10px; margin: 9px 0 0; font-size: 12px; color: #9a4b12; background: #fff1e6; border-radius: 10px; }
  .one { padding: 8px 10px; margin-bottom: 6px; font-size: 12.5px; background: #f3f6fd; border-radius: 10px; }
  .rr { display: flex; gap: 10px; padding: 6px 2px; font-size: 12.5px; border-bottom: 1px solid #f0f3fb; span { flex-shrink: 0; width: 68px; color: #6b7894; } b { font-weight: 500; .art-svg-icon { margin-left: 5px; color: var(--p); } } &.ed { cursor: pointer; border-radius: 6px; &:hover { background: #f3f7ff; } } }
  .rr input, .addi { width: 100%; padding: 4px 8px; font-size: 12.5px; background: #fff; border: 1px solid #b9caf8; border-radius: 8px; outline: none; } .addi { margin-top: 8px; }
  .decb { display: flex; gap: 8px; color: #0b5f55; .art-svg-icon { flex-shrink: 0; margin-top: 4px; font-size: 16px; } }
  .stpic { display: block; width: 100%; max-height: 220px; object-fit: contain; cursor: zoom-in; background: #f3f6fc; border: 1px solid #d5def0; border-radius: 10px; }
  .md { display: flex; flex-wrap: wrap; gap: 6px; margin: -2px -4px 4px; img, video { width: 120px; height: 90px; object-fit: cover; cursor: zoom-in; background: #0002; border-radius: 10px; } video { width: 180px; height: 110px; cursor: auto; } }
  .seen { display: flex; gap: 4px; align-items: center; justify-content: flex-end; margin-top: 4px; font-size: 11px; color: #8a93a8; b { font-weight: 600; color: #4f7bf7; } }
  .att { display: flex; gap: 8px; padding: 0 2px 8px; .th { position: relative; display: grid; place-items: center; width: 54px; height: 54px; overflow: hidden; font-size: 11px; color: #5a6480; background: #eef1f8; border-radius: 10px; img { width: 100%; height: 100%; object-fit: cover; } span { display: grid; place-items: center; gap: 2px; } b { position: absolute; top: 2px; right: 2px; display: grid; place-items: center; width: 16px; height: 16px; font-size: 12px; color: #fff; cursor: pointer; background: #0008; border-radius: 50%; } .ld { position: absolute; inset: 0; background: #fff8 linear-gradient(90deg, transparent, #fff, transparent) 0 0 / 200% 100%; animation: shimmer 1s linear infinite; } } }
  @keyframes shimmer { to { background-position: -200% 0; } }
  .up { display: grid; flex-shrink: 0; place-items: center; width: 30px; height: 30px; margin: 0 4px 0 -8px; font-size: 19px; color: #6b7590; cursor: pointer; border-radius: 50%; &:hover { color: var(--p); background: #e6ecfd; } }
  .pf { flex-shrink: 0; padding: 10px 14px 16px; background: #fff; .inp { display: flex; align-items: center; padding: 4px 4px 4px 16px; background: #f1f4fc; border: 1.5px solid transparent; border-radius: 24px; transition: 0.2s; &:focus-within { background: #fff; border-color: var(--p); box-shadow: 0 0 0 4px #4f7bf71f; } input { flex: 1; min-width: 0; height: 36px; font-size: 13.5px; color: #1d2740; background: none; border: 0; outline: none; } button { display: grid; place-items: center; width: 36px; height: 36px; font-size: 18px; color: #fff; cursor: pointer; background: linear-gradient(125deg, #3f6df3, #6a8cff); border: 0; border-radius: 50%; transition: 0.2s; &:disabled { cursor: default; background: #c8d3ee; } } } }
  @keyframes pop { from { opacity: 0; transform: translateY(12px) scale(0.96); } }
  @keyframes pulse { 50% { box-shadow: 0 0 0 6px rgb(120 160 255 / 25%); } }
  @keyframes hop { 30% { transform: translateY(-4px); } 60% { transform: none; } }
</style>
