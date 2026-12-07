<!-- 双窗演示 -->
<template>
  <div class="stage">
    <div class="bar"><ElSegmented v-model="mode" :options="['双窗', '只看顾客', '只看客服']" /><span class="sp"></span>
      <ElPopover v-model:visible="pop" trigger="click" width="290" placement="bottom-end"><template #reference><ElButton type="primary"><ArtSvgIcon icon="ri:play-circle-line" class="mr-1" />演示场景</ElButton></template><div class="scs"><div v-for="s in SCENES" :key="s[0]" @click="((pop = false), s[2]())"><b>{{ s[0] }}</b><span>{{ s[1] }}</span></div></div></ElPopover>
      <ElPopover trigger="click" width="280" placement="bottom-end"><template #reference><ElButton>办理接口：{{ ['正常', '没回音一次', '一直失败'][S.fault] }}</ElButton></template><ElRadioGroup v-model="S.fault"><ElRadioButton :value="0">正常</ElRadioButton><ElRadioButton :value="1">没回音一次</ElRadioButton><ElRadioButton :value="2">一直失败</ElRadioButton></ElRadioGroup></ElPopover>
      <ElButton @click="popout"><ArtSvgIcon icon="ri:external-link-line" class="mr-1" />顾客窗口单独打开</ElButton><ElButton @click="reset"><ArtSvgIcon icon="ri:restart-line" class="mr-1" />从头开始</ElButton></div>
    <div class="body" :class="['v' + mode, { vdev: dev }]">
      <div v-if="mode != '只看客服'" class="pw"><Phone :hit="link?.id" @handoff="onHandoff" /></div>
      <DevTrace v-if="dev" class="xw" @close="dev = false" />
      <Trace v-else class="tw" @dev="dev = true" />
      <Desk v-if="mode != '只看顾客' && !dev" class="dw" :landing="landing" @hover="onHover" />
    </div>
    <svg v-if="link" class="lk"><path :d="link.d" /><circle :cx="link.x" :cy="link.y" r="5" /></svg>
  </div>
</template>
<script setup lang="ts">
  import { S, SCENES, relayOk, caseOf, openCase, reset } from '@/demo/ui.js'
  import { useSettingStore } from '@/store/modules/setting'
  import Phone from './modules/Phone.vue'
  import Trace from './modules/Trace.vue'
  import Desk from './modules/Desk.vue'
  import DevTrace from './modules/DevTrace.vue'
  defineOptions({ name: 'Stage' })
  onMounted(() => setTimeout(() => useSettingStore().setMenuOpen(false), 60))
  const mode = ref('双窗'), pop = ref(false)
  // 详细链路（开发者调试面板）：开着时客服台先收起来，刷新页面还记得
  const dev = ref((() => { try { return localStorage.getItem('stage-dev') === '1' } catch { return false } })())
  watch(dev, (v) => { try { localStorage.setItem('stage-dev', v ? '1' : '') } catch {} })
  const landing = ref<{ cid: string; done: any[] } | null>(null)
  const link = ref<any>(null)
  const popout = () => window.open(location.href.split('#')[0] + '#/customer', 'customer', 'width=430,height=880')

  // 原话飞进交接卡
  const fly = (from: DOMRect, to: DOMRect, text: string, delay: number, done: () => void) => {
    const el = document.createElement('div')
    el.className = 'flychip'
    el.textContent = text
    document.body.appendChild(el)
    const w = el.offsetWidth, h = el.offsetHeight
    const a = { x: from.left + from.width / 2 - w / 2, y: from.top + from.height / 2 - h / 2 }, b = { x: to.left + 30, y: to.top + to.height / 2 - h / 2 }
    const mid = { x: (a.x + b.x) / 2, y: Math.min(a.y, b.y) - 130 }
    const frames = Array.from({ length: 25 }, (_, i) => { const t = i / 24, u = 1 - t; return { transform: `translate(${u * u * a.x + 2 * u * t * mid.x + t * t * b.x}px, ${u * u * a.y + 2 * u * t * mid.y + t * t * b.y}px) scale(${1 + Math.sin(t * Math.PI) * 0.22})`, opacity: t < 0.04 ? 0 : 1 } })
    const an = el.animate(frames, { duration: 980, delay, easing: 'cubic-bezier(.45,.05,.3,1)', fill: 'both' })
    an.onfinish = () => { el.remove(); done() }
  }
  const onHandoff = async (m: any) => {
    const c = caseOf(m.cid)
    const card = document.querySelector(`[data-b="${m.id}"]`)
    const from = [...(card?.querySelectorAll('[data-rl]') || [])].map((e) => e.getBoundingClientRect())
    const whole = card?.getBoundingClientRect()
    if (mode.value !== '双窗' || !whole) return relayOk(m)
    landing.value = { cid: c.id, done: [] }
    relayOk(m)
    openCase(c)
    await nextTick()
    await new Promise((r) => setTimeout(r, 120))
    const orb = document.querySelector('[data-orb]')?.getBoundingClientRect() || whole
    const jobs: any[] = c.facts.map((f: any, i: number) => [i, from[i] || whole, f.v.length > 16 ? f.v.slice(0, 16) + '…' : f.v])
    if (c.clash.length) jobs.push(['c', orb, '两边说法对不上'])
    if (c.lack.length) jobs.push(['l', orb, '还缺 ' + c.lack.length + ' 项'])
    jobs.push(['d', orb, 'AI 做过什么'])
    jobs.forEach(([k, f, t], n) => {
      const to = document.querySelector(`.desk [data-fact="${k}"]`)?.getBoundingClientRect()
      const ok = () => { landing.value?.done.push(k); if (n === jobs.length - 1) setTimeout(() => (landing.value = null), 1000) }
      if (to) fly(f, to, t, n * 190, ok); else ok()
    })
  }
  // 鼠标放到事实上，连线到顾客原话
  const onHover = (p: any) => {
    if (!p || mode.value !== '双窗') return (link.value = null)
    const b = document.querySelector(`.phone [data-b="${p.id}"]`)
    if (!b) return
    b.scrollIntoView({ block: 'nearest' })
    const r = (b.querySelector('.b') || b).getBoundingClientRect(), t = p.el.getBoundingClientRect()
    const x1 = t.left, y1 = t.top + t.height / 2, x2 = r.right, y2 = r.top + r.height / 2
    link.value = { id: p.id, x: x2, y: y2, d: `M${x1} ${y1} C${x1 - 130} ${y1} ${x2 + 130} ${y2} ${x2} ${y2}` }
  }
</script>
<style scoped lang="scss">
  .stage { position: relative; display: flex; flex-direction: column; height: calc(100vh - 78px); min-height: 600px; }
  .bar { display: flex; flex-shrink: 0; gap: 4px; align-items: center; padding-bottom: 12px; .sp { flex: 1; } }
  .body { display: grid; flex: 1; grid-template-columns: 372px 236px minmax(0, 1fr); gap: 18px; min-height: 0; &.v只看顾客 { grid-template-columns: 390px 300px; justify-content: center; } &.v只看客服 { grid-template-columns: 236px minmax(0, 1fr); } }
  .pw { min-height: 0; } .tw, .dw, .xw { min-height: 0; }
  .body.vdev { grid-template-columns: 372px minmax(0, 1fr); justify-content: stretch; &.v只看客服 { grid-template-columns: minmax(0, 1fr); } }
  .lk { position: fixed; inset: 0; z-index: 2000; width: 100vw; height: 100vh; pointer-events: none; path { fill: none; stroke: #ffa928; stroke-width: 2.5; stroke-dasharray: 7 6; animation: ds 0.6s linear infinite; } circle { fill: #ffa928; } }
  .scs > div { padding: 9px 12px; cursor: pointer; border-radius: 10px; &:hover { background: var(--art-gray-200); } b { display: block; font-size: 13.5px; color: var(--art-gray-900); } span { font-size: 12px; color: var(--art-gray-600); } }
  @media (width < 1380px) { .body { grid-template-columns: 350px minmax(0, 1fr); .tw { display: none; } &.vdev { grid-template-columns: 350px minmax(0, 1fr); } } }
  @keyframes ds { to { stroke-dashoffset: 13; } }
</style>
<style>
  .flychip { position: fixed; top: 0; left: 0; z-index: 3000; max-width: 300px; padding: 8px 15px; font-size: 13px; color: #fff; white-space: nowrap; pointer-events: none; background: linear-gradient(125deg, #3f6df3, #7f9dff); border-radius: 14px; box-shadow: 0 14px 34px -8px #3f6df3, 0 0 0 4px rgb(127 157 255 / 25%); }
</style>
