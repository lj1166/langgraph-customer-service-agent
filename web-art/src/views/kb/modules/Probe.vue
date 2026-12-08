<!-- 检索测试：一次试一批问题，看每句能找到哪条；可以换一组门槛，和现在的门槛并排比，调之前先知道会多找到还是少找到 -->
<template>
  <div class="pb">
    <div class="cd in">
      <div class="ch"><h4>要试的问题</h4><span>一行一句</span></div>
      <ElInput v-model="text" type="textarea" :rows="11" placeholder="一行一句，像顾客那样说" data-act="qs" />
      <div class="fill"><span>填入：</span><a data-act="asked" @click="useAsked"><ArtSvgIcon icon="ri:chat-history-line" />顾客最近真问过的</a><a @click="text = STD.join('\n')"><ArtSvgIcon icon="ri:list-check-3" />一组标准题</a><a @click="text = ''">清空</a></div>
      <div class="th">
        <div class="tt"><ElSwitch v-model="trial" size="small" data-act="trial" />换一组门槛对比<em>现在：说法 {{ cfg.min }}{{ cfg.rmin != null ? ` · 重排 ${cfg.rmin}` : cfg.vmin != null ? ` · 意思 ${cfg.vmin}` : '' }}</em></div>
        <template v-if="trial">
          <div class="sl"><span>说法重合门槛</span><ElSlider v-model="tmin" :min="0.1" :max="1" :step="0.05" :show-tooltip="false" /><b>{{ tmin.toFixed(2) }}</b></div>
          <div v-if="cfg.rmin != null" class="sl"><span>重排分门槛</span><ElSlider v-model="trmin" :min="0.02" :max="0.9" :step="0.01" :show-tooltip="false" /><b>{{ trmin.toFixed(2) }}</b></div>
          <div v-else-if="cfg.vmin != null" class="sl"><span>意思相近门槛</span><ElSlider v-model="tvmin" :min="0.2" :max="0.9" :step="0.02" :show-tooltip="false" /><b>{{ tvmin.toFixed(2) }}</b></div>
          <p>只在这里试，不改客服正在用的门槛；试好了去画布「配置」里改。</p>
        </template>
      </div>
      <ElButton type="primary" size="large" class="go" :loading="busy" :disabled="!qs.length || !live.on" data-act="run" @click="run"><ArtSvgIcon icon="ri:play-line" class="mr-1" />试这 {{ qs.length }} 句</ElButton>
      <p v-if="!live.on" class="off">离线演示试不了，要连上后端</p>
      <div v-if="hist.length" class="hs"><div class="hh">最近试过</div><a v-for="(h, i) in hist" :key="h.at" :class="{ on: res === h.res }" @click="res = h.res"><b>{{ h.at }}</b><span>{{ h.n }} 句，找到 {{ h.got }}{{ h.tg != null ? ` → ${h.tg}` : '' }}</span></a></div>
    </div>

    <div v-if="res" class="out">
      <div class="tl">
        <div class="cd t"><span>找到资料的</span><b>{{ hit(res.now) }}<small> / {{ res.now.length }} 句</small></b><div class="pg"><i :style="{ width: pct(hit(res.now)) }"></i></div></div>
        <div class="cd t"><span>一条都没找到的</span><b :class="{ bad: res.now.length - hit(res.now) }">{{ res.now.length - hit(res.now) }}<small> 句</small></b><em>客服会直说资料里没有</em></div>
        <div v-if="res.trial" class="cd t cmp"><span>换门槛以后</span><b>{{ hit(res.trial) }}<small> / {{ res.trial.length }} 句</small></b><em><i class="u">多找到 {{ gain.length }} 句</i><i class="d">少找到 {{ loss.length }} 句</i><i>换了别的 {{ swap.length }} 句</i></em></div>
        <div v-else class="cd t"><span>平均最高分</span><b>{{ avg }}</b><em>每句排第一的那条的分数</em></div>
      </div>
      <div class="cd tb">
        <div class="ch"><h4>每句的结果</h4><span>{{ res.trial ? `左边是现在的门槛（说法 ${res.min}），右边是试用门槛（说法 ${res.tmin}${res.trmin != null ? ' · 重排 ' + res.trmin : res.tvmin != null ? ' · 意思 ' + res.tvmin : ''}）` : '排第一的那条和它的分数' }}</span>
          <ElSegmented v-if="res.trial" v-model="only" :options="['全部', '有变化的']" size="small" class="sg" /></div>
        <div class="row hdr" :class="{ two: res.trial }"><span>顾客问</span><span>现在找到</span><span v-if="res.trial">换门槛后</span><span v-else>最高分（说法 / {{ res.rerank ? '重排' : '意思' }}）</span><span></span></div>
        <div v-for="(r, i) in rows" :key="r.q" class="row" :class="{ two: res.trial, ch: res.trial && diff(i) }" :data-q="r.q">
          <span class="q">{{ r.q }}</span>
          <span class="hs2"><em v-for="u in r.used" :key="u.id" @click="openKb(u.id)">{{ u.t }}</em><i v-if="!r.used.length" class="no">没找到</i></span>
          <span v-if="res.trial" class="hs2"><em v-for="u in res.trial[idx(r)].used" :key="u.id" :class="{ nw: !r.used.some((x: any) => x.id === u.id) }" @click="openKb(u.id)">{{ u.t }}</em><i v-if="!res.trial[idx(r)].used.length" class="no">没找到</i></span>
          <span v-else class="sc">{{ r.top ? `${r.top.lex.toFixed(2)} / ${sem(r.top) != null ? sem(r.top).toFixed(2) : '-'}` : '-' }}<small v-if="r.top">《{{ r.top.t }}》</small></span>
          <span class="op"><a v-if="!r.used.length" @click="openEdit(null, r.q)">补成一条</a></span>
        </div>
      </div>
    </div>
    <div v-else class="cd emp"><ArtSvgIcon icon="ri:flask-line" /><b>还没试</b><span>左边填一批问题点“试”。改了知识、调门槛之前都可以来这里跑一遍，看哪些句子能找到、哪些找不到。</span></div>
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
  const pct = (n: number) => (n / Math.max(1, res.value.now.length)) * 100 + '%'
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
  .cd { min-width: 0; padding: 16px 18px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 18px; }
  .ch { display: flex; flex-wrap: wrap; gap: 2px 10px; align-items: baseline; margin-bottom: 12px; h4 { margin: 0; font-size: 15.5px; color: var(--art-gray-900); } span { font-size: 12px; color: var(--art-gray-600); } .sg { margin-left: auto; } }
  .pb { display: grid; grid-template-columns: 340px minmax(0, 1fr); gap: 16px; align-items: start; }
  .in { position: sticky; top: 12px;
    .fill { display: flex; flex-wrap: wrap; gap: 6px 12px; align-items: center; margin: 10px 0; font-size: 12.5px; span { color: var(--art-gray-500); } a { display: inline-flex; gap: 3px; align-items: center; color: var(--theme-color); cursor: pointer; } }
    .th { padding: 12px; background: var(--art-gray-100); border-radius: 12px; .tt { display: flex; gap: 8px; align-items: center; font-size: 13px; color: var(--art-gray-800); em { margin-left: auto; font-size: 11.5px; font-style: normal; color: var(--art-gray-500); } }
      .sl { display: grid; grid-template-columns: 84px 1fr 36px; gap: 10px; align-items: center; margin-top: 8px; font-size: 12px; color: var(--art-gray-700); b { font-weight: 500; text-align: right; } }
      p { margin: 6px 0 0; font-size: 11.5px; color: var(--art-gray-500); } }
    .go { width: 100%; margin-top: 14px; } .off { margin: 8px 0 0; font-size: 12px; color: #c2500f; text-align: center; }
    .hs { margin-top: 16px; .hh { margin-bottom: 4px; font-size: 12px; color: var(--art-gray-500); } a { display: flex; gap: 10px; padding: 7px 10px; font-size: 12.5px; cursor: pointer; border-radius: 10px; b { font-weight: 500; color: var(--art-gray-800); } span { color: var(--art-gray-600); } &:hover { background: var(--art-gray-100); } &.on { background: color-mix(in srgb, var(--theme-color) 9%, transparent); } } } }
  .out { display: flex; flex-direction: column; gap: 14px; min-width: 0; }
  .tl { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
  .t { span { font-size: 13px; color: var(--art-gray-600); } b { display: block; margin: 4px 0; font-size: 30px; line-height: 1.2; color: var(--art-gray-900); small { font-size: 14px; font-weight: 500; color: var(--art-gray-500); } &.bad { color: #d4541c; } } em { display: flex; flex-wrap: wrap; gap: 4px 10px; font-size: 12px; font-style: normal; color: var(--art-gray-600); i { font-style: normal; } .u { color: #128a5a; } .d { color: #c2500f; } }
    .pg { height: 8px; background: var(--art-gray-200); border-radius: 4px; i { display: block; height: 100%; background: linear-gradient(90deg, #7f9dff, #4f7bf7); border-radius: 4px; transition: width 0.6s; } } &.cmp { background: color-mix(in srgb, #4f7bf7 5%, var(--default-box-color)); } }
  .tb { padding-bottom: 8px; }
  .row { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1.6fr) minmax(0, 1.3fr) 70px; gap: 12px; align-items: center; padding: 9px 8px; font-size: 13px; border-top: 1px solid var(--art-gray-200); &.two { grid-template-columns: minmax(0, 1.2fr) minmax(0, 1.5fr) minmax(0, 1.5fr) 70px; }
    &.hdr { font-size: 12px; color: var(--art-gray-500); border-top: 0; } &.ch { background: color-mix(in srgb, #ffb547 12%, transparent); border-radius: 10px; }
    .q { color: var(--art-gray-900); } .hs2 { display: flex; flex-wrap: wrap; gap: 4px; em { padding: 1px 8px; font-size: 12px; font-style: normal; color: #2f55c9; cursor: pointer; background: #e6eeff; border-radius: 8px; &.nw { color: #0f7a50; background: #dcf5e9; } } .no { font-size: 12px; font-style: normal; color: #c2500f; } }
    .sc { font-variant-numeric: tabular-nums; color: var(--art-gray-800); small { display: block; overflow: hidden; font-size: 11.5px; color: var(--art-gray-500); text-overflow: ellipsis; white-space: nowrap; } } .op a { font-size: 12px; color: var(--theme-color); cursor: pointer; } }
  .emp { display: flex; flex-direction: column; gap: 6px; align-items: center; padding: 80px 40px; text-align: center; svg { font-size: 36px; color: var(--art-gray-400); } b { font-size: 15px; color: var(--art-gray-800); } span { max-width: 420px; font-size: 13px; line-height: 1.6; color: var(--art-gray-600); } }
</style>
