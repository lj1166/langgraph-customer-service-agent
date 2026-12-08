/* eslint-disable */
// 真后端连接：页面由后端打开（或开发时有后端）就走真 LangGraph 流程；双击离线打开时退回演示引擎。
// 做法：把后端的结果写进页面原本就在用的 S（聊天、交接卡、订单、过程），页面组件基本不用改。
import { watch, reactive } from 'vue'
import { S, uid, now, push, msg } from './engine.js'

export const live = reactive({ on: false, checked: false, model: '', ready: null })
const API = '/api'

// 后端的步骤名 → 过程栏显示的样子
const BUSY = { agent: '客服正在想', guard: '系统在把关', check: '正在核对回复', confirm: '等你确认', do: '正在办理', human: '正在整理交接卡' }

async function j(path, body) {
  const r = await fetch(API + path, body === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })
  if (!r.ok) throw Object.assign(new Error(await r.text()), { status: r.status })
  return r.json()
}

// 读后端一步一步推回来的事件（SSE）
async function stream(path, body, on) {
  const r = await fetch(API + path, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })
  if (!r.ok) throw Object.assign(new Error(await r.text()), { status: r.status })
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

// ---- 后端消息 → 页面消息 ----
// 回复写的“依据：xx”对回知识库；几条同出处时取和回复字面最像的那条
const g2 = (t) => { const r = new Set(); for (let i = 0; i < t.length - 1; i++) r.add(t.slice(i, i + 2)); return r }
const like = (a, b) => { const A = g2(a), B = g2(b); let n = 0; B.forEach((x) => A.has(x) && n++); return B.size ? n / B.size : 0 }
function kbBySrc(src, text = '') {
  const c = S.kb.filter((k) => k.on && src && k.src && (src.includes(k.src) || k.src.includes(src)))
  return c.sort((a, b) => like(text, b.t + b.a) - like(text, a.t + a.a))[0]
}
function convert(m) {
  const base = { id: m.id, who: m.who, at: now(), ts: Date.now(), bid: m.id }
  const c = m.card || {}
  if (m.who === 'me') return { ...base, type: 'text', text: m.text, media: m.media || [], seen: m.seen || [] }
  if (m.who === 'sys') return { ...base, type: 'text', text: m.text }
  if (c.type === 'decision') return { ...base, type: 'decision', text: m.text, dec: c.dec }
  if (m.who === 'staff') return { ...base, type: 'text', text: m.text }
  if (c.type === 'result') return { ...base, type: 'result', title: c.title, no: c.no, next: c.next }
  if (c.type === 'relay') return { ...base, type: 'relay', cid: c.case, text: m.text }
  // 普通回复：把“依据：xx”拆出来放到出处；能对上带图步骤的资料就用一步一图展示
  let text = (m.text || '').trim(), src = ''
  // 出处不一定在最后（比如提示词让结尾再加一句），取最后一处“依据”
  const g = [...text.matchAll(/[（(]?\s*依据[:：]\s*([^）)\n]+)[）)]?\s*[。.]?/g)].pop()
  if (g) { src = g[1].replace(/，?相关度.*$/, '').trim(); text = (text.slice(0, g.index) + '\n' + text.slice(g.index + g[0].length)).trim().replace(/\n{3,}/g, '\n\n') }
  const k = kbBySrc(src, text)
  if (k && k.steps && k.steps.length) return { ...base, type: 'steps', text, kid: k.id, src: k.src, steps: k.steps, at_: 0 }
  const o = { ...base, type: 'text', text, src: src || undefined, kid: k ? k.id : undefined }
  if (/资料里没有|没有查到|转人工/.test(text) && !/已转|转给人工了/.test(text)) o.btn = ['转人工']
  return o
}

// ---- 交接卡：后端字段补齐页面要的样子 ----
function fixCase(c) { return { extra: [], clash: [], lack: [], fresh: [], did: [], ...c } }
async function syncCases() { const cs = await j('/cases'); const keep = Object.fromEntries(S.cases.map((c) => [c.id, c])); S.cases = cs.map((c) => ({ ...fixCase(c), fresh: (keep[c.id] && keep[c.id].fresh && keep[c.id].fresh.length && c.fresh.length === 0) ? [] : c.fresh })); if (!S.cases.find((c) => c.id === S.curCase)) S.curCase = (S.cases.find((c) => c.st !== '待核对') || {}).id || '' }
async function syncInfo() { const i = await j('/info'); live.model = i.model; if (S.fault !== i.fault) { quietFault = true; S.fault = i.fault } }

// ---- 一轮：发出去，一步一步收回来 ----
let run = null, quietFault = false
function startRun(q) { run = { id: uid('r'), q, at: now(), ts: Date.now(), live: 1, path: [], res: '' }; S.runs.unshift(run); run = S.runs[0]; if (S.runs.length > 60) S.runs.pop() }
function seen() { return new Set(S.chat.map((m) => m.bid).filter(Boolean)) }
function addFrom(list, mine) {
  const have = seen()
  list.forEach((m) => {
    if (have.has(m.id)) { const loc = S.chat.find((x) => x.bid === m.id); if (loc && m.seen && m.seen.length && !(loc.seen && loc.seen.length)) loc.seen = m.seen; return }
    if (m.who === 'me' && mine && !mine.bid) { mine.bid = m.id; mine.id = m.id; if (m.seen && m.seen.length) mine.seen = m.seen; return }   // 自己刚发的那句，换上后端的编号
    if (m.who === 'me' && mine) return
    const c = convert(m); S.chat.push(c)
    if (c.type === 'steps') S.track.看到步骤图 = (S.track.看到步骤图 || 0) + 1
  })
}
function result(snap) {
  const last = [...S.chat].reverse().find((m) => m.who !== 'me')
  if (snap.waiting) return '等顾客确认'
  if (run.path.some((p) => p.k === '拦下' && /不是本人/.test(p.d))) return '已拦下'
  if (last && last.type === 'result') return '已办好'
  if (last && last.type === 'relay') return '等顾客核对'
  if (last && last.type === 'decision') return '人工已决定'
  if (last && last.btn) return '没资料'
  return '已回答'
}
async function turn(path, body, q, mine) {
  startRun(q)
  S.status = BUSY.agent
  let snap = null
  try {
    await stream(path, body, (ev, d) => {
      if (ev === 'step') {
        d.steps.forEach((p) => run.path.push({ n: p.n, d: p.d, k: p.k }))
        if (d.messages.length) addFrom(d.messages, mine)
        S.status = BUSY[{ agent: 'guard', guard: 'agent', check: 'confirm', do: 'human' }[d.node]] || BUSY.agent
      } else if (ev === 'wait') {
        const c = d.card
        push('ai', 'confirm', { title: c.title, rows: c.rows, key: S.thread })
      } else if (ev === 'error') {
        push('ai', 'text', { text: '服务出了点问题：' + d.error.slice(0, 80) + '。可以再说一次，或者转人工。', btn: ['转人工'] })
      } else if (ev === 'done') snap = d
    })
  } catch (e) {
    push('ai', 'text', { text: '连不上客服服务，请稍后再试。', small: true })
  } finally { S.status = '' }
  if (snap) { addFrom(snap.messages, mine); run.res = result(snap) } else run.res = '出错'
  await Promise.all([syncCases(), syncInfo()]).catch(() => {})
}

// ---- 顾客 ----
// 上传一个图片或视频，返回 {url, kind}
export async function upload(file) {
  const r = await fetch(API + '/upload?name=' + encodeURIComponent(file.name), { method: 'POST', body: file })
  if (!r.ok) throw new Error(JSON.parse(await r.text()).detail || '上传失败')
  return r.json()
}
export async function say(text, media = [], via = '直接打字') {
  text = (text || '').trim(); if (!text && !media.length) return
  S.started = true; S.pref.打字++
  Object.values(S.chat).forEach((m) => { if (m.type === 'confirm' && !m.off) m.off = '没有提交' })   // 卡没点就打字＝不办这一件
  const mine = push('me', 'text', { text, media })
  if (S.cases.find((c) => c.thread === S.thread && c.st === '处理中')) {   // 人工已接手：话直接给人工，AI 不插话
    await stream('/chat', { thread: S.thread, text, media }, (ev, d) => ev === 'done' && addFrom(d.messages, mine)).catch(() => {})
    return syncCases()
  }
  await turn('/chat', { thread: S.thread, text, media, via }, text || '［发了图片/视频］', mine)
}
export async function go0(b, m) {
  const [k, o] = b.split(':'); if (m) m.used = b; S.pref.点选++
  const item = o && S.orders[o] ? `${S.orders[o].item}（${o}）` : ''
  if (k === '办退货') return say(`我要退 ${item}`, [], '点订单卡片')
  if (k === '约上门') return say(`想约上门安装 ${item}`, [], '点订单卡片')
  if (k === '转人工') return say('转人工', [], '点快捷问题')
}
export async function confirmOp(m, yes) {
  if (m.off) return
  m.off = yes ? '已确认' : '没有提交'
  if (!yes) S.track.停在确认卡没办++
  try { await turn('/confirm', { thread: S.thread, ok: !!yes }, yes ? '确认：' + m.title : '先不办', null) }
  catch (e) { m.off = '已失效' }
}
let relaying = Promise.resolve()
export function relayOk(m) {
  m.off = 1
  push('sys', 'text', { text: '已转给人工客服。等的时候可以问别的。' })
  relaying = j(`/cases/${m.cid}/relay`, {}).then(syncCases)
  return relaying
}
export const caseOf = (id) => (id ? S.cases.find((c) => c.id === id) || { facts: [], clash: [], lack: [], did: [], extra: [], fresh: [] } : undefined)

// ---- 人工客服 ----
export async function openCase(c) {
  S.curCase = c.id
  await relaying
  let r
  try { r = await j(`/cases/${c.id}/open`, {}) } catch (e) {
    if (e.status !== 404) throw e
    S.cases = S.cases.filter((x) => x.id !== c.id); if (S.curCase === c.id) S.curCase = ''   // 从头开始后旧卡已经没了
    return
  }
  const t = await j(`/thread/${c.thread}`)
  if (c.thread === S.thread) addFrom(t.messages)
  Object.assign(caseOf(c.id), fixCase(r), { fresh: [] })
}
export async function staffSay(c, text) {
  const t = await j(`/cases/${c.id}/say`, { text })
  if (c.thread === S.thread) addFrom(t.messages)
}
export async function decide(c, d, w) {
  await turn(`/cases/${c.id}/decide`, { decision: d, why: w }, `人工决定：${d}`, null)
}
export async function closeCase(c, keep) { Object.assign(caseOf(c.id), fixCase(await j(`/cases/${c.id}/close`, { keep }))) }

// ---- 从头开始、同步 ----
export async function reset(keepView) {
  await j('/reset', {})
  S.thread = 't' + Date.now().toString(36)
  S.chat = []; S.cases = []; S.curCase = ''; S.status = ''; S.fault = 0
  S.runs = S.runs.filter((r) => !r.live)
  await pull()
}
async function pull() {
  S.orders = Object.fromEntries(Object.entries(await j('/orders/' + S.me)).map(([k, o]) => [k, o]))
  await Promise.all([syncCases(), syncInfo()])
}

// 页面打开时探一下后端在不在；在就切到真流程
live.ready = (async () => {
  if (!/^https?:/.test(location.protocol) || window.__demo) return false
  try {
    const ctl = new AbortController(); setTimeout(() => ctl.abort(), 8000)   // 网页是后端发的，后端一定在；等久一点，免得慢的时候误退回演示版
    const r = await fetch(API + '/info', { signal: ctl.signal })
    if (!r.ok) return false
    live.on = true
    if (!S.thread) S.thread = 't' + Date.now().toString(36)
    // 以后端为准重建对话（后端重启过就从空白开始）
    const t = await j('/thread/' + S.thread)
    S.chat = []
    t.messages.forEach((m) => S.chat.push(convert(m)))
    if (t.waiting) push('ai', 'confirm', { title: t.waiting.card.title, rows: t.waiting.card.rows, key: S.thread })
    S.cases = []; S.curCase = ''
    S.kb = await j('/kb')
    await pull()
    startTrack()
    watch(() => S.fault, (v) => { if (quietFault) { quietFault = false; return } j('/fault', { mode: v }).catch(() => {}) })
    return true
  } catch (e) { return false }
})().then((v) => { live.checked = true; return v })

// ---- 知识库 ----
export const kbList = async () => (S.kb = await j('/kb'))
export const kbSave = async (e) => { const r = await j('/kb', e); await kbList(); return r }
export const kbDel = async (id) => { const r = await fetch(API + '/kb/' + id, { method: 'DELETE' }); if (!r.ok) throw new Error(await r.text()); await kbList() }
export const kbTest = (q, t) => j('/kb/test', { q, ...(t || {}) })
export const kbStats = () => j('/kb/stats')
export const kbAsks = (e) => j('/kb/asks', { t: e.t, a: e.a, asks: e.asks })
export const kbBatch = (qs, t) => j('/kb/batch', { qs, ...(t || {}) })
export const kbAsked = () => j('/kb/asked')
export const cfgNow = async () => (await j('/cfg')).cfg
// 资料库：上传的手册切成段，一段一段收成知识
export const docList = () => j('/docs')
export async function docAdd(file) {
  const r = await fetch(API + '/docs?name=' + encodeURIComponent(file.name), { method: 'POST', body: file })
  if (!r.ok) throw Object.assign(new Error(await r.text()), { status: r.status })
  return r.json()
}
export const docSplit = (id, by, size) => j(`/docs/${id}/split`, { by, size })
export const docDraft = (id, i) => j(`/docs/${id}/draft`, { i })
// 向量数据库（Qdrant）：状态、手动同步、在资料里按意思搜
export const vecInfo = () => j('/vec')
export const vecSync = () => j('/vec/sync', {})
export const docPreview = (id) => j(`/docs/${id}/preview`)
export const docMonitor = (id) => j(`/docs/${id}/monitor`)
export const docSearch = (q, n = 8) => j('/docs/search?q=' + encodeURIComponent(q) + '&n=' + n)
export async function docDel(id) { const r = await fetch(API + '/docs/' + id, { method: 'DELETE' }); if (!r.ok) throw new Error(await r.text()) }

// ---- 页面埋点：每几秒把新增的次数报给后端（所有窗口合起来算，看板用） ----
let sent = null
function startTrack() {
  const flat = () => ({ ...S.pref, ...S.track })
  sent = flat()
  setInterval(() => {
    const cur = flat(), d = {}
    Object.keys(cur).forEach((k) => { const v = (cur[k] || 0) - (sent[k] || 0); if (v > 0) d[k] = v })
    sent = cur   // 从头开始后数字变小，也以现在为准
    if (Object.keys(d).length) j('/track', { delta: d }).catch(() => {})
  }, 4000)
}

// ---- 顾客点“没解决”、看图点“我这里不一样”：告诉后端，收成需求卡 ----
export function note(m, what) {
  const i = S.chat.indexOf(m), q = [...S.chat.slice(0, i)].reverse().find((x) => x.who === 'me')
  if (m.kid) j('/needs/note', { kid: m.kid, q: q ? q.text : '', what }).catch(() => {})
}

// ---- 看板：需求卡 ----
export const needsList = () => j('/needs')
export const needRetest = (id) => j(`/needs/${id}/retest`, {})
export const needPublish = async (id) => { const r = await j(`/needs/${id}/publish`, {}); S.kb = await j('/kb'); return r }
export const needSkip = (id) => j(`/needs/${id}/skip`, {})
