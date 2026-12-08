/* eslint-disable */
// 画布接真后端：六个节点、试一句、断点、走一步、回到某一步改了重跑、配置草稿与发布前复测
import { reactive } from 'vue'

const API = '/api'

// 节点：位置、谁来做（模型 / 代码 / 人）、能调什么
export const NODES = [
  { id: 'agent', name: '客服', kind: '模型', icon: 'ri:sparkling-2-line', x: 170, y: 140, does: '先由系统记起顾客订单、按原话预查资料，再由模型决定直接回答还是用工具', set: ['prompt', 'model', 'temp', 'min', 'rmin', 'vmin', 'topk'] },
  { id: 'guard', name: '系统把关', kind: '代码', icon: 'ri:shield-keyhole-line', x: 170, y: 400, does: '模型要用的每个工具都先过这里：只碰本人订单、时间只能是顾客说过的、超出规则转人工', lock: '只能动本人订单' },
  { id: 'check', name: '回话核对', kind: '代码', icon: 'ri:checkbox-multiple-line', x: 470, y: 140, does: '回复发出前核对单号、金额、天数，看内容有没有出处；对不上退回重写，编两次转人工', set: ['ground'] },
  { id: 'confirm', name: '顾客确认', kind: '人', icon: 'ri:checkbox-circle-line', x: 770, y: 140, does: '办事前停下，等顾客在确认卡上点头', lock: '办理前必须顾客确认' },
  { id: 'do', name: '办理', kind: '代码', icon: 'ri:send-plane-line', x: 1070, y: 140, does: '调办理接口；没回音先查有没有单子，再决定要不要重交', lock: '不重复建单', set: ['retry'] },
  { id: 'human', name: '人来定', kind: '人', icon: 'ri:user-voice-line', x: 770, y: 400, does: '把事实整理成交接卡给人工；人工的决定再回到流程里办' }
]
export const node = (id) => NODES.find((n) => n.id === id) || { id, name: id === 'edit' ? '你改了' : id, kind: '人', icon: 'ri:edit-line' }
export const BY_NAME = Object.fromEntries(NODES.map((n) => [n.name, n.id]))
export const LANES = [['模型判断', 130, 100, 220, 146], ['系统把关', 130, 360, 220, 146], ['回话核对与办理', 430, 100, 1000 - 430 + 260, 146], ['人来定', 730, 360, 260, 146]]
export const DOTS = [{ id: 'START', t: '开始', x: 30, y: 158 }, { id: 'END', t: '结束', x: 1360, y: 158 }]
// 起点 终点 条件 出口 入口 走法（''＝曲线，over:y＝从上面绕，under:y＝从下面绕）
export const EDGES = [
  ['START', 'agent', '顾客说话', 'r', 'l'], ['START', 'human', '人工给了决定', 'b', 'b', 'under:540'],
  ['agent', 'guard', '要用工具', 'b', 't'], ['guard', 'agent', '工具结果', 'l', 'l', 'left:120'], ['guard', 'human', '转人工 / 超出规则', 'r', 'l'],
  ['agent', 'check', '写好回复', 'r', 'l'],
  ['check', 'agent', '对不上，重写', 't', 't', 'over:84'], ['check', 'confirm', '要办事', 'r', 'l'], ['check', 'human', '编了两次', 'b', 'l'], ['check', 'END', '答完', 't', 't', 'over:40'],
  ['confirm', 'do', '点了确认', 'r', 'l'], ['confirm', 'agent', '改说别的', 'b', 'b', 'under:300'], ['confirm', 'END', '不办了', 't', 't', 'over:62'],
  ['do', 'END', '办好', 'r', 'l'], ['do', 'human', '办不成', 'b', 'r'],
  ['human', 'do', '同意退货', 'r', 'b', 'step'], ['human', 'confirm', '要顾客确认', 't', 'b'], ['human', 'END', '交给人工', 'b', 'b', 'under:510']
].map(([a, b, t, sh, th, style = '']) => ({ id: a + '>' + b, a, b, t, sh, th, style }))

// 能调的配置
export const SETS = {
  prompt: { t: '提示词', tip: '告诉模型该怎么做。底线写在代码里，提示词写坏了也绕不过把关。' },
  model: { t: '模型' },
  temp: { t: '发散程度', min: 0, max: 1, step: 0.1, tip: '越低越稳，客服建议 0.2 以下。' },
  min: { t: '说法重合门槛', min: 0.2, max: 1, step: 0.05, tip: '顾客原话和资料里的问法重合多少才算找到。' },
  rmin: { t: '重排分门槛', min: 0.02, max: 0.9, step: 0.01, tip: '三路召回（说法、向量、BM25 关键词）融合出候选后，重排模型给每条打相关分，过它才算找到。调低容易答偏，调高容易没答上。' },
  vmin: { t: '意思相近门槛', min: 0.3, max: 0.9, step: 0.01, tip: '重排模型没加载好时才用：意思相近到多少才算找到。' },
  topk: { t: '最多取几条资料', min: 1, max: 5, step: 1 },
  ground: { t: '内容出处门槛', min: 0.2, max: 0.9, step: 0.05, tip: '回复里能在资料中找到出处的比例低于它，就当作编的，退回重写。' },
  retry: { t: '没办成最多重试', min: 0, max: 4, step: 1, unit: ' 次', tip: '每次重试前都先查有没有单子。' }
}

export const L = reactive({ runs: [], cur: '', bps: [], fault: 0, at: -1, cfg: null, draft: null, ver: 1, log: [], models: [], real: false, gate: null, checking: false })
export const curRun = () => L.runs.find((r) => r.id === L.cur)

async function j(path, body) {
  const r = await fetch(API + path, body === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}
async function stream(path, body, on) {
  const r = await fetch(API + path, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })
  if (!r.ok) throw new Error(await r.text())
  const rd = r.body.getReader(), dec = new TextDecoder()
  let buf = ''
  for (;;) {
    const { value, done } = await rd.read()
    if (done) break
    buf += dec.decode(value, { stream: true })
    const parts = buf.split(/\r?\n\r?\n/)
    buf = parts.pop()
    for (const p of parts) {
      let ev = 'message', data = ''
      p.split(/\r?\n/).forEach((l) => { if (l.startsWith('event:')) ev = l.slice(6).trim(); else if (l.startsWith('data:')) data += l.slice(5).trim() })
      if (data) on(ev, JSON.parse(data))
    }
  }
}

// 跑一段：边走边把节点亮起来，走完拿完整时间线（带检查点，回放和改了重跑要用）
async function drive(r, path, body) {
  r.st = 'run'; r.err = ''; r.hot = ''
  try {
    await stream(path, body, (ev, d) => {
      if (ev === 'step') { r.items.push({ node: d.node, steps: d.steps, wrote: [], live: 1 }); r.hot = d.node }
      else if (ev === 'error') r.err = d.error
      else if (ev === 'done') { r.id = d.thread; L.cur = d.thread }
    })
  } catch (e) { r.err = String(e.message || e).slice(0, 200) }
  r.hot = ''
  const t = await j(`/debug/${r.id}/timeline`)
  Object.assign(r, { items: t.items, next: t.next, waiting: t.waiting, messages: t.messages })
  r.st = t.waiting ? 'wait' : t.next.length ? 'pause' : 'done'
}

let no = 0
export async function tryRun(q) {
  const r = reactive({ id: 'new' + ++no, no, q, st: 'run', items: [], next: [], waiting: null, messages: [], from: null, hot: '', err: '' })
  L.runs.unshift(r); L.cur = r.id; L.at = -1
  await drive(r, '/debug/start', { text: q, bps: [...L.bps], fault: L.fault })
  return r
}
export const go = (r, { one = false, ok = null } = {}) => { L.at = -1; return drive(r, '/debug/go', { thread: r.id, bps: [...L.bps], one, ok }) }
// 回到第 i 步之前；text 不为空就把当时最后一条消息改成它，否则原样重跑
export async function forkAt(r, i, text) {
  const before = r.items[i].before
  L.at = -1
  r.from = { i, text }
  r.items = r.items.slice(0, i)
  return drive(r, '/debug/fork', { thread: r.id, checkpoint: before, text, bps: [...L.bps] })
}

// 一次走过的节点序列 → 亮哪些点、哪些线
export function pathOf(ids, finished) {
  const seq = ids.filter((x, i) => x !== 'edit' && x !== ids[i - 1])
  const edges = seq.map((x, i) => (i ? seq[i - 1] : 'START') + '>' + x)
  if (finished && seq.length) edges.push(seq[seq.length - 1] + '>END')
  return { seq, edges }
}
// 双窗里的一轮（过程栏的步骤名）→ 节点序列
export const liveIds = (run) => (run?.path || []).map((p) => BY_NAME[p.n]).filter(Boolean)

// ---- 配置 ----
const PICK = ['prompt', 'model', 'temp', 'min', 'rmin', 'vmin', 'topk', 'ground', 'retry']
export async function loadCfg() {
  const c = await j('/cfg')
  Object.assign(L, { cfg: c.cfg, ver: c.ver, log: c.log, models: c.models, real: c.real })
  L.draft = Object.fromEntries(PICK.map((k) => [k, c.cfg[k]]))
}
export const resetDraft = () => (L.draft = Object.fromEntries(PICK.map((k) => [k, L.cfg[k]])))
export function changes() {
  if (!L.cfg || !L.draft) return []
  return PICK.filter((k) => String(L.draft[k]) !== String(L.cfg[k])).map((k) => (k === 'prompt' ? '改了提示词' : `${SETS[k].t}：${L.cfg[k]}${SETS[k].unit || ''} → ${L.draft[k]}${SETS[k].unit || ''}`))
}
const diff = () => Object.fromEntries(PICK.filter((k) => String(L.draft[k]) !== String(L.cfg[k])).map((k) => [k, L.draft[k]]))
export async function gate() {
  L.checking = true; L.gate = null
  try { L.gate = await j('/cfg/check', { cfg: diff() }) } finally { L.checking = false }
}
export async function publish() {
  const c = await j('/cfg/publish', { cfg: diff(), note: changes() })
  Object.assign(L, { cfg: c.cfg, ver: c.ver, log: c.log, gate: null })
  resetDraft()
}
