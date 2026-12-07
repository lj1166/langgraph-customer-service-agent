// 看板的样例数据（虚构）：所有图都由同一份数据算出来，数字对得上；演示里新发生的对话实时叠加
import { S, live } from './ui.js'

const NOW = new Date()
export const DAY = [6, 5, 4, 3, 2, 1, 0].map((n) => (n ? '周' + '日一二三四五六'[(NOW.getDay() - n + 7) % 7] : '今天'))
const ENTRY: [string, number][] = [['直接打字', 0.52], ['点订单卡片', 0.28], ['点快捷问题', 0.2]]
// 意图：每天基数、去向占比 [AI 答好, AI 办好, 转人工, 没答上]
const INTENT: [string, number, number[]][] = [
  ['怎么用', 46, [0.83, 0, 0.06, 0.11]],
  ['退货', 18, [0.17, 0.58, 0.25, 0]],
  ['约上门', 15, [0.1, 0.72, 0.18, 0]],
  ['查订单', 22, [0.96, 0, 0.04, 0]],
  ['选购', 13, [0.85, 0, 0.1, 0.05]],
  ['其他', 11, [0.3, 0, 0.22, 0.48]]
]
export const OUT = ['AI 答好', 'AI 办好', '转人工', '没答上']
const HOUR = [2, 1, 1, 1, 1, 1, 1, 2, 4, 7, 9, 8, 6, 6, 8, 9, 8, 7, 8, 11, 13, 12, 8, 4]
const hw = HOUR.reduce((a, b) => a + b, 0)
const TODAY = HOUR.map((v, h) => (h <= NOW.getHours() ? v : 0)) // 今天只到现在
const FACTOR = [0.9, 0.96, 1.28, 1.34, 0.92, 1.02, Math.max(0.2, TODAY.reduce((a, b) => a + b, 0) / hw)]
// 去向改善：补知识后没答上逐天减少
const LEARN = [1.35, 1.3, 1.2, 1.05, 0.95, 0.85, 0.75]

const split = (n: number, shares: number[]) => {
  const t = shares.reduce((a, b) => a + b, 0)
  const r = shares.map((s) => Math.floor((n * s) / t))
  let left = n - r.reduce((a, b) => a + b, 0)
  const order = shares.map((s, i) => [((n * s) / t) % 1, i]).sort((a, b) => b[0] - a[0])
  for (let k = 0; left > 0; k = (k + 1) % order.length) if (shares[order[k][1]] > 0) { r[order[k][1]]++; left-- }
  return r
}
// BASE[天][意图] = 四个去向的次数
const BASE = FACTOR.map((f, d) => INTENT.map(([, n, sh]) => split(Math.round(n * f), [sh[0], sh[1], sh[2], sh[3] * LEARN[d]])))

// ---- 真实记录：有后端时从后端拿（所有窗口、重启后都在）；离线时用演示里刚发生的对话 ----
export const opt = reactive({ sample: true, log: [] as any[], track: {} as Record<string, number> })
const OI: Record<string, number> = { 'AI 答好': 0, 'AI 办好': 1, 转人工: 2, 没答上: 3, 没办: 0 }
const dayOf = (at: string) => { const d = new Date(at.replace(' ', 'T') + ':00+08:00'), t = new Date(); const n = Math.round((new Date(t.toDateString()).getTime() - new Date(d.toDateString()).getTime()) / 864e5); return 6 - n }
export async function loadLive() {
  const r = await fetch('/api/log').then((x) => x.json())
  // 没变就不换，免得图表每次刷新都重画
  if (JSON.stringify(r.log) !== JSON.stringify(opt.log)) opt.log = r.log
  if (JSON.stringify(r.track || {}) !== JSON.stringify(opt.track)) opt.track = r.track || {}
}
const IMAP: Record<string, string> = { 提问: '怎么用', 要退货: '退货', 约上门: '约上门', 查订单: '查订单', 选购: '选购', 找人工: '其他', 问能不能退: '退货' }
const OMAP: Record<string, number> = { 已回答: 0, 已办好: 1, 等顾客核对: 2, 没资料: 3 }
/** 演示中新发生的、已经有结果的对话 */
export const liveRuns = computed(() => S.runs.filter((r: any) => r.live && OMAP[r.res] !== undefined).map((r: any) => {
  const it = (r.path.find((p: any) => p.n === '意图识别') || {}).d || ''
  const nm = r.path.some((p: any) => p.n === '提交办理') ? (/退货/.test(r.q) ? '退货' : '约上门') : IMAP[it.split('、')[0]] || (/退货/.test(r.q) ? '退货' : /上门|选时段/.test(r.q) ? '约上门' : '其他')
  return { intent: INTENT.findIndex((x) => x[0] === nm), out: OMAP[r.res] }
}))
/** 真实记录统一成 {d 第几天(6=今天), h 几点, intent, out, via, kb, calls} */
export const real = computed(() => {
  if (!opt.log.length && !S.runs.some((r: any) => r.live)) return []
  if (opt.log.length) return opt.log.filter((r: any) => OI[r.out] !== undefined).map((r: any) => ({ d: dayOf(r.at), h: +r.at.slice(11, 13), intent: INTENT.findIndex((x) => x[0] === r.intent), out: OI[r.out], via: r.via, kb: r.kb, calls: r.calls })).filter((r: any) => r.d >= 0 && r.d <= 6 && r.intent >= 0)
  return liveRuns.value.map((r: any) => ({ ...r, d: 6, h: NOW.getHours(), via: '直接打字', kb: [], calls: {} }))
})
const cell = (d: number, i: number, o: number) => (opt.sample ? BASE[d][i][o] : 0) + real.value.filter((r: any) => r.d === d && r.intent === i && r.out === o).length

export function useStats(range: Ref<string>) {
  const days = computed(() => (range.value === '今天' ? [6] : [0, 1, 2, 3, 4, 5, 6]))
  const sum = (ds: number[], f = (_i: number, _o: number) => true) => ds.reduce((t, d) => t + INTENT.reduce((a, _, i) => a + OUT.reduce((b, __, o) => b + (f(i, o) ? cell(d, i, o) : 0), 0), 0), 0)
  const byDay = (f: (i: number, o: number) => boolean) => DAY.map((_, d) => sum([d], f))
  const total = computed(() => sum(days.value))
  const kpi = computed(() => {
    const mk = (t: string, icon: string, color: string, f: (i: number, o: number) => boolean, good: 1 | -1 | 0) => {
      const line = byDay(f), n = sum(days.value, f), pct = total.value ? Math.round((n / total.value) * 1000) / 10 : 0
      const all = byDay(() => true), p = (d: number) => (all[d] ? line[d] / all[d] : 0)
      return { t, icon, color, n, pct, line, diff: Math.round((p(6) - p(5)) * 1000) / 10, good }
    }
    return [
      { ...mk('顾客来问', 'ri:chat-3-line', '#4F7BF7', () => true, 0), diff: 0 },
      mk('AI 自己解决', 'ri:sparkling-2-line', '#4F7BF7', (_, o) => o < 2, 1),
      mk('转给人工', 'ri:customer-service-2-line', '#EE7B3C', (_, o) => o === 2, -1),
      mk('没答上', 'ri:question-line', '#7C88A6', (_, o) => o === 3, -1)
    ]
  })
  const sankey = computed(() => {
    const links: any[] = []
    INTENT.forEach(([n], i) => {
      const rs = real.value.filter((r: any) => r.intent === i && days.value.includes(r.d))
      const t = sum(days.value, (x) => x === i) - rs.length
      const via: Record<string, number> = {}
      split(Math.max(0, t), ENTRY.map((e) => e[1])).forEach((v, k) => (via[ENTRY[k][0]] = v))
      rs.forEach((r: any) => (via[r.via] = (via[r.via] || 0) + 1))
      Object.entries(via).forEach(([k, v]) => v && links.push({ source: k, target: n, value: v }))
      OUT.forEach((o, k) => { const v = sum(days.value, (x, y) => x === i && y === k); v && links.push({ source: n, target: o, value: v }) })
    })
    const used = new Set(links.flatMap((l) => [l.source, l.target]))
    const names = [...new Set([...ENTRY.map((e) => e[0]), ...real.value.map((r: any) => r.via)])].filter((x) => used.has(x)).concat([...INTENT.map((x) => x[0]), ...OUT].filter((x) => used.has(x)))
    return { names, links }
  })
  const trend = computed(() => { const all = byDay(() => true), pc = (f: (i: number, o: number) => boolean) => byDay(f).map((v, d) => (all[d] ? Math.round((v / all[d]) * 1000) / 10 : 0)); return { 转人工: pc((_, o) => o === 2), 没答上: pc((_, o) => o === 3) } })
  const heat = computed(() => DAY.flatMap((_, d) => {
    const base = opt.sample ? split(INTENT.reduce((a, _x, i) => a + OUT.reduce((b, _y, o) => b + BASE[d][i][o], 0), 0), d === 6 ? TODAY : HOUR) : HOUR.map(() => 0)
    real.value.forEach((r: any) => r.d === d && base[r.h]++)
    return base.map((v, h) => [h, d, v])
  }))
  return { total, kpi, sankey, trend, heat }
}
// 知识被用到的次数（样例 + 真实）：全量和前 6
export const kbMap = computed(() => {
  const base: Record<string, number> = opt.sample ? { '修改 Wi-Fi 密码': 96, 连不上网怎么办: 81, 卧室信号弱怎么调: 64, 退货规则: 47, 全屋套装覆盖范围: 33, 上门安装说明: 28 } : {}
  if (opt.log.length) real.value.forEach((r: any) => r.kb.forEach((t: string) => (base[t] = (base[t] || 0) + 1)))
  else S.runs.filter((r: any) => r.live).forEach((r: any) => r.path.forEach((p: any) => { const m = /找到《(.+?)》/.exec(p.d || ''); if (m) base[m[1]] = (base[m[1]] || 0) + 1 }))
  return base
})
export const kbUse = computed(() => {
  const l = Object.entries(kbMap.value).sort((a, b) => b[1] - a[1]).slice(0, 6)
  return l.length ? l : [['还没有', 0]]
})
const T = (k: string) => (opt.track[k] || 0) + (opt.log.length ? 0 : S.pref[k] || S.track[k] || 0)
const sm = (n: number) => (opt.sample ? n : 0)
// 页面埋点：看图教学漏斗（样例 + 真实）
export const funnel = computed(() => [['看到步骤图', sm(214) + T('看到步骤图')], ['翻到第 2 步', sm(187) + T('翻到第 2 步')], ['翻到最后', sm(158) + T('翻到最后')], ['没点“没解决”', sm(141) + Math.max(0, T('翻到最后') - T('点没解决'))]] as [string, number][])
export const prefs = computed(() => [['点按钮', sm(1840) + T('点选')], ['打字', sm(2105) + T('打字')], ['看图', sm(1312) + T('看图')]] as [string, number][])
// ---- 接口监控：三类调用，每天的次数和出问题的次数 ----
const CALLS: [string, string, number, number, string][] = [['检索', '没找到', 682, 41, '查知识库'], ['订单查询', '越权拦下', 318, 4, '只能查顾客自己的订单'], ['办理接口', '没回音', 167, 5, '退货、约上门的办理']]
const DAYW = DAY.map((_, d) => BASE[d].reduce((a, x) => a + x.reduce((b, y) => b + y, 0), 0))
export const apiLog = computed(() => opt.log.filter((r: any) => r.calls && Object.values(r.calls).some((v: any) => v > 0)))
export function useApi(range: Ref<string>) {
  const days = computed(() => (range.value === '今天' ? [6] : [0, 1, 2, 3, 4, 5, 6]))
  return computed(() => CALLS.map(([k, f, n, m, what]) => {
    const line = opt.sample ? split(n, DAYW) : DAY.map(() => 0), bad = opt.sample ? split(m, DAYW) : DAY.map(() => 0)
    if (opt.log.length) apiLog.value.forEach((r: any) => { const d = dayOf(r.at); if (d >= 0 && d <= 6) { line[d] += r.calls[k] || 0; bad[d] += r.calls[f] || 0 } })
    else { line[6] += S.calls[k] || 0; bad[6] += S.calls[f] || 0 }
    const t = days.value.reduce((a, d) => a + line[d], 0), e = days.value.reduce((a, d) => a + bad[d], 0)
    return { k, f, what, line, bad, n: t, e, ok: t ? Math.round(((t - e) / t) * 1000) / 10 : 0 }
  }))
}

// ---- 每个监控页：有后端时每 5 秒拉一次真实记录（别的窗口里顾客说的话也会进来） ----
export function usePoll(more?: () => Promise<any>) {
  let tm: any = 0
  const go = async () => { try { await loadLive(); if (more) await more() } catch (e) {} }
  onMounted(() => live.ready && live.ready.then((v: boolean) => { if (v) { go(); tm = setInterval(go, 5000) } }))
  onUnmounted(() => clearInterval(tm))
  return go
}
