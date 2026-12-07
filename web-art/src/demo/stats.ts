// 看板的样例数据（虚构）：所有图都由同一份数据算出来，数字对得上；演示里新发生的对话实时叠加
import { S } from './ui.js'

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

const IMAP: Record<string, string> = { 提问: '怎么用', 要退货: '退货', 约上门: '约上门', 查订单: '查订单', 选购: '选购', 找人工: '其他', 问能不能退: '退货' }
const OMAP: Record<string, number> = { 已回答: 0, 已办好: 1, 等顾客核对: 2, 没资料: 3 }
/** 演示中新发生的、已经有结果的对话 */
export const liveRuns = computed(() => S.runs.filter((r: any) => r.live && OMAP[r.res] !== undefined).map((r: any) => {
  const it = (r.path.find((p: any) => p.n === '意图识别') || {}).d || ''
  const nm = r.path.some((p: any) => p.n === '提交办理') ? (/退货/.test(r.q) ? '退货' : '约上门') : IMAP[it.split('、')[0]] || (/退货/.test(r.q) ? '退货' : /上门|选时段/.test(r.q) ? '约上门' : '其他')
  return { intent: INTENT.findIndex((x) => x[0] === nm), out: OMAP[r.res] }
}))
const cell = (d: number, i: number, o: number) => BASE[d][i][o] + (d === 6 ? liveRuns.value.filter((r: any) => r.intent === i && r.out === o).length : 0)

export function useStats(range: Ref<string>) {
  const days = computed(() => (range.value === '今天' ? [6] : [0, 1, 2, 3, 4, 5, 6]))
  const sum = (ds: number[], f = (_i: number, _o: number) => true) => ds.reduce((t, d) => t + INTENT.reduce((a, _, i) => a + OUT.reduce((b, __, o) => b + (f(i, o) ? cell(d, i, o) : 0), 0), 0), 0)
  const byDay = (f: (i: number, o: number) => boolean) => DAY.map((_, d) => sum([d], f))
  const total = computed(() => sum(days.value))
  const kpi = computed(() => {
    const mk = (t: string, icon: string, color: string, f: (i: number, o: number) => boolean, good: 1 | -1 | 0) => {
      const line = byDay(f), n = sum(days.value, f), pct = Math.round((n / total.value) * 1000) / 10
      const all = byDay(() => true), p = (d: number) => line[d] / all[d]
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
      const t = sum(days.value, (x) => x === i)
      split(t, ENTRY.map((e) => e[1])).forEach((v, k) => v && links.push({ source: ENTRY[k][0], target: n, value: v }))
      OUT.forEach((o, k) => { const v = sum(days.value, (x, y) => x === i && y === k); v && links.push({ source: n, target: o, value: v }) })
    })
    const names = [...ENTRY.map((e) => e[0]), ...INTENT.map((x) => x[0]), ...OUT]
    return { names, links }
  })
  const trend = computed(() => { const all = byDay(() => true), pc = (f: (i: number, o: number) => boolean) => byDay(f).map((v, d) => Math.round((v / all[d]) * 1000) / 10); return { 转人工: pc((_, o) => o === 2), 没答上: pc((_, o) => o === 3) } })
  const heat = computed(() => DAY.flatMap((_, d) => split(sum([d]), d === 6 ? TODAY : HOUR).map((v, h) => [h, d, v])))
  return { total, kpi, sankey, trend, heat }
}
// 知识被用到的次数（样例 + 演示）
export const kbUse = computed(() => {
  const base: Record<string, number> = { '修改 Wi-Fi 密码': 96, 连不上网怎么办: 81, 卧室信号弱怎么调: 64, 退货规则: 47, 全屋套装覆盖范围: 33, 上门安装说明: 28 }
  S.runs.filter((r: any) => r.live).forEach((r: any) => r.path.forEach((p: any) => { const m = /找到《(.+?)》/.exec(p.d || ''); if (m) base[m[1]] = (base[m[1]] || 0) + 1 }))
  return Object.entries(base).sort((a, b) => b[1] - a[1]).slice(0, 6)
})
// 页面埋点：看图教学漏斗（样例 + 演示）
export const funnel = computed(() => [['看到步骤图', 214], ['翻到第 2 步', 187], ['翻到最后', 158 + Math.max(0, S.pref.看图 - 7)], ['没再追问', 141]] as [string, number][])
export const prefs = computed(() => { const p = S.pref; return [['点按钮', 1840 + p.点选], ['打字', 2105 + p.打字], ['看图', 1312 + p.看图]] as [string, number][] })
export const calls = computed(() => [['检索', 682 + S.calls.检索, 41 + S.calls.没找到, '没找到'], ['订单查询', 318 + S.calls.订单查询, 4 + S.calls.越权拦下, '越权拦下'], ['办理接口', 167 + S.calls.办理接口, 5 + S.calls.接口没回音, '没回音']] as [string, number, number, string][])
