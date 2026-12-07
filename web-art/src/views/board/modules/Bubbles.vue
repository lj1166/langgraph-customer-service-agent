<!-- 需求气泡：一颗是一类需求，大小是提过的顾客数 -->
<template>
  <div ref="box" class="bb">
    <svg :width="w" :height="h">
      <defs><radialGradient v-for="(c, k) in COL" :id="'bg' + k" :key="k" cx="32%" cy="26%" r="82%"><stop offset="0" :stop-color="c" stop-opacity=".78" /><stop offset="1" :stop-color="c" stop-opacity=".98" /></radialGradient></defs>
      <g v-for="b in bs" :key="b.id" class="b" :class="{ on: sel == b.id, done: b.done }" :transform="`translate(${b.x} ${b.y})`" @click="$emit('pick', b.id)"><circle :r="b.r + 5" class="halo" :style="{ stroke: COL[b.k] }" /><circle :r="b.r" :fill="`url(#bg${b.k})`" /><text v-for="(t, i) in b.lines" :key="i" :y="(i - (b.lines.length - 1) / 2) * 15 - 5" class="t">{{ t }}</text><text :y="b.lines.length * 8 + 9" class="n">{{ b.done ? '已补上' : b.n + ' ' + (unit || '位') }}</text></g>
      <g v-for="p in ps" :key="p.id" :transform="`translate(${p.x} ${p.y})`" class="p"><circle r="4" :fill="COL[p.k]" /></g>
    </svg>
  </div>
</template>
<script setup lang="ts">
  const props = defineProps<{ list: any[]; sel: string; unit?: string }>()
  defineEmits(['pick'])
  const COL: Record<string, string> = { 没资料: '#4F7BF7', 有资料没答好: '#DE6A2B', 听懂了办不了: '#0E9283', 中途走了: '#7C88A6' }
  const box = ref<HTMLElement>()
  const { width: w, height: h } = useElementSize(box)
  const bs = ref<any[]>([]), ps = ref<any[]>([])
  let pid = 0
  const cut = (t: string, r: number) => { const tk = t.match(/[A-Za-z0-9-]+|./g) || [t], len = (x: string) => (/^[\w-]+$/.test(x) ? x.length * 0.55 : 1), all = tk.reduce((s, x) => s + len(x), 0), max = Math.max(3, (r * 1.6) / 13), k = Math.min(3, Math.ceil(all / max)), per = all / k + 0.4; const out = ['']; let c = 0; tk.forEach((x) => { if (c + len(x) > per && out.length < k) { out.push(''); c = 0 } out[out.length - 1] += x; c += len(x) }); return out.map((x) => x.trim()) }
  const radius = (n: number) => Math.min(w.value, h.value) * (0.085 + 0.05 * Math.sqrt(n))
  const spark = (b: any, n: number) => { for (let i = 0; i < n; i++) { const a = Math.random() * 6.28, d = Math.max(w.value, h.value) * 0.6; ps.value.push({ id: ++pid, k: b.k, to: b.id, x: w.value / 2 + Math.cos(a) * d, y: h.value / 2 + Math.sin(a) * d, v: 0.02 + Math.random() * 0.03, left: 120 }) } }
  watch([() => props.list, w, h], () => {
    if (!w.value) return
    props.list.forEach((x, i) => {
      let b = bs.value.find((y) => y.id === x.id)
      if (!b) { const a = i * 2.4; b = { id: x.id, x: w.value / 2 + Math.cos(a) * 150, y: h.value / 2 + Math.sin(a) * 90, vx: 0, vy: 0, r: 4, n: 0 }; bs.value.push(b); spark({ ...b, k: x.kind }, Math.min(8, x.n)) }
      else if (x.n > b.n) spark(b, 6)
      Object.assign(b, { k: x.kind, n: x.n, done: x.done, tr: radius(x.n) })
      b.lines = cut(x.t, b.tr)
    })
    bs.value = bs.value.filter((b) => props.list.some((x) => x.id === b.id))
  }, { deep: true, immediate: true })
  let t = 0
  useRafFn(() => {
    t++
    const L = bs.value, W = w.value, H = h.value
    if (!W) return
    for (const b of L) {
      b.r += (b.tr - b.r) * 0.06
      b.vx += (W / 2 - b.x) * 0.0005 + Math.sin(t / 70 + b.tr) * 0.006
      b.vy += (H / 2 - b.y) * 0.0022 + Math.cos(t / 80 + b.tr * 2) * 0.006
    }
    for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) {
      const a = L[i], b = L[j], dx = b.x - a.x || 0.1, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, o = a.r + b.r + 8 - d
      if (o > 0) { const f = (o / d) * 0.05; a.vx -= dx * f; a.vy -= dy * f; b.vx += dx * f; b.vy += dy * f }
    }
    for (const b of L) { b.vx *= 0.88; b.vy *= 0.88; b.x = Math.min(W - b.r - 4, Math.max(b.r + 4, b.x + b.vx)); b.y = Math.min(H - b.r - 4, Math.max(b.r + 4, b.y + b.vy)) }
    for (const p of ps.value) { const b = L.find((x) => x.id === p.to); if (b) { p.x += (b.x - p.x) * p.v; p.y += (b.y - p.y) * p.v; p.v *= 1.02; if (Math.hypot(b.x - p.x, b.y - p.y) < b.r * 0.5) p.left = 0 } p.left-- }
    if (ps.value.length) ps.value = ps.value.filter((p) => p.left > 0)
  })
</script>
<style scoped lang="scss">
  .bb { position: relative; width: 100%; height: 100%; overflow: hidden; svg { display: block; } }
  .b { cursor: pointer; .halo { fill: none; stroke-width: 2.5; opacity: 0; transition: opacity 0.25s; } &:hover .halo { opacity: 0.45; } &.on .halo { opacity: 1; } &.done { opacity: 0.42; } }
  .t { font-size: 12.5px; font-weight: 600; text-anchor: middle; fill: #fff; } .n { font-size: 11px; text-anchor: middle; fill: #ffffffd9; }
  text { pointer-events: none; }
</style>
