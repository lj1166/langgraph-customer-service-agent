/* eslint-disable */
// 画布背后的状态图：节点、连线、分步执行、断点、等人、检查点、从某一步改了重跑。
// 用法对应 LangGraph：step=stream，断点=interrupt_before，等人=interrupt/Command(resume)，检查点=get_state_history，改了重跑=update_state
import { reactive } from 'vue'
import { S, search, intents, orderIn, clean, SYN, SLOTS, evalAll } from './engine.js'

const N = (id, name, role, kind, icon, x, y, does, o = {}) => ({ id, name, role, kind, icon, x, y, does, ...o })
export const NODES = [
  N('recall', '记起顾客', '接待', '代码', 'ri:user-heart-line', 0, 50, '认出登录的是谁，带上订单和习惯'),
  N('understand', '意图识别', '接待', '模型', 'ri:mind-map', 0, 165, '听懂顾客想做什么', { prompt: 1 }),
  N('plan', '拆成几件事', '接待', '模型', 'ri:git-branch-line', 0, 280, '一句话里有几件事就拆成几件', { sw: 'plan', prompt: 1 }),
  N('dispatch', '分派', '接待', '代码', 'ri:guide-line', 0, 395, '取下一件事，决定走哪条路'),
  N('retrieve', '知识检索', '知识顾问', '代码', 'ri:book-open-line', 225, 60, '在知识库里找够格的资料', { set: ['min', 'topk'] }),
  N('rewrite', '换说法再找', '知识顾问', '模型', 'ri:loop-left-line', 430, -35, '没找到就换个说法再找一次', { sw: 'rewrite', prompt: 1 }),
  N('answer', '组织回答', '知识顾问', '模型', 'ri:quill-pen-line', 635, 60, '只按找到的资料回答', { prompt: 1, set: ['temp'] }),
  N('check', '自查', '知识顾问', '模型', 'ri:checkbox-multiple-line', 840, 60, '没有依据就不说，记成需求', { sw: 'check', prompt: 1 }),
  N('own', '权限判定', '业务办理', '代码', 'ri:shield-keyhole-line', 225, 255, '只能看自己的订单', { lock: '只能看自己的订单' }),
  N('biz', '核对规则', '业务办理', '代码', 'ri:survey-line', 430, 255, '查订单，对照规则，看能不能办'),
  N('confirm', '等顾客确认', '业务办理', '人', 'ri:hand-coin-line', 635, 255, '顾客点头才往下办', { lock: '办理前必须顾客确认', human: 1 }),
  N('submit', '提交办理', '业务办理', '代码', 'ri:send-plane-line', 840, 255, '调办理接口', { set: ['retry'] }),
  N('verify', '核实办成没有', '业务办理', '代码', 'ri:search-eye-line', 1045, 255, '先查有没有单子，再决定要不要重试', { lock: '不重复建单' }),
  N('ask', '缺参追问', '业务办理', '模型', 'ri:question-answer-line', 430, 370, '缺什么问什么，能点就不让打字', { sw: 'ask', human: 1, prompt: 1 }),
  N('fallback', '异常兜底', '业务办理', '代码', 'ri:alarm-warning-line', 1045, 370, '说清没办成，停手'),
  N('card', '整理交接卡', '人工协调', '模型', 'ri:article-line', 635, 510, '把对话压成一张卡，标出对不上和还缺的', { prompt: 1 }),
  N('human', '人来定', '人工协调', '人', 'ri:hand-heart-line', 840, 510, '客服在卡上做决定', { human: 1 }),
  N('collect', '收尾', '接待', '代码', 'ri:inbox-archive-line', 1250, 255, '这件办完了，看还有没有下一件'),
  N('reply', '回应并记住', '接待', '代码', 'ri:chat-smile-3-line', 1250, 105, '合成回应，记下这次对话')
]
export const node = (id) => NODES.find((n) => n.id === id)
export const LANES = [['接待', -22, -5, 204, 490], ['知识顾问', 203, -80, 819, 232], ['业务办理', 203, 208, 1024, 254], ['人工协调', 613, 476, 409, 124], ['收口', 1238, 58, 184, 300]]
// 起点 终点 条件 [出口 入口]
export const EDGES = [
  ['START', 'recall', '', 'b', 't'], ['recall', 'understand', '', 'b', 't'], ['understand', 'plan', '', 'b', 't'], ['plan', 'dispatch', '', 'b', 't'], ['understand', 'dispatch', '不拆', 'l', 'l', 'skip'],
  ['dispatch', 'retrieve', '问怎么用'], ['dispatch', 'own', '涉及订单'], ['dispatch', 'ask', '缺哪一单'], ['dispatch', 'card', '找人工', 'r', 'l'],
  ['retrieve', 'answer', '找到'], ['retrieve', 'rewrite', '没找到', 't', 'l'], ['rewrite', 'retrieve', '再找', 'b', 'r'], ['answer', 'check', ''], ['answer', 'collect', '', 'b', 'l', 'skip'], ['check', 'collect', '', 'r', 'l'],
  ['own', 'biz', '本人'], ['own', 'collect', '不是本人', 't', 'l', 'far'], ['biz', 'confirm', '能办'], ['biz', 'ask', '缺时间', 'b', 't'], ['biz', 'card', '超出规则', 'r', 't'], ['biz', 'collect', '只是问问', 't', 'l', 'far'],
  ['ask', 'own', '补上了', 'l', 'b'], ['confirm', 'submit', '点头'], ['confirm', 'collect', '算了', 't', 'l', 'far'], ['submit', 'verify', ''], ['verify', 'submit', '没办成', 't', 't'], ['verify', 'collect', '办成了'], ['verify', 'fallback', '试满了', 'b', 't'],
  ['fallback', 'card', '', 'b', 't'], ['card', 'human', ''], ['human', 'submit', '同意', 't', 'b'], ['human', 'ask', '改派上门', 'b', 'b'], ['human', 'collect', '给结果', 'r', 'b'],
  ['collect', 'dispatch', '还有下一件', 'b', 'b', 'loop'], ['collect', 'reply', '都办完', 't', 'b'], ['reply', 'END', '', 't', 'b']
].map(([a, b, t, sh = 'r', th = 'l', style = '']) => ({ id: a + '>' + b, a, b, t, sh, th, style }))

export const INTENT = { ask: '问怎么用', order: '查订单', return: '要退货', install: '约上门', canret: '问能不能退', rec: '选购', human: '找人工' }
export const label = (i) => INTENT[(i || '').split(':')[0]] || i
export const clone = (x) => JSON.parse(JSON.stringify(x))
const NAME = { return: '退货', install: '上门安装' }
const MS = { 模型: 620, 代码: 46, 人: 0 }                    // 模拟耗时

// ---------- 每个节点：读状态，写状态，说去哪 ----------
const F = {
  recall: (s, x) => ({ put: { 顾客: { 称呼: '林*', 订单: Object.keys(x.orders).filter((o) => x.orders[o].c === x.me), 习惯: '爱看图' } }, to: 'understand', why: '身份只认登录，不认口头说的' }),
  understand: (s, x) => {
    const list = intents(s.原话); const multi = x.flow.plan
    return { put: { 意图: list[0], 听出: list.map(label) }, to: multi ? 'plan' : 'dispatch', why: multi ? `听出：${list.map(label).join('、')}` : `没开“拆成几件事”，只办第一件：${label(list[0])}` }
  },
  plan: (s) => {
    let list = []; s.原话.split(/顺便|另外|还有|再帮我/).filter((x) => clean(x)).forEach((p) => intents(p).forEach((i) => list.push({ 意图: i, 话: p.replace(/^[，。？！、\s]+|[，。？！、\s]+$/g, ''), 办完: false })))
    list = list.filter((x, k) => list.findIndex((y) => y.意图 === x.意图) === k)
    return { put: { 待办: list }, to: 'dispatch', why: `拆成 ${list.length} 件` }
  },
  dispatch: (s, x) => {
    const list = s.待办 || [{ 意图: s.意图, 话: s.原话, 办完: false }]; const k = list.findIndex((t) => !t.办完); const t = list[k]
    const oid = orderIn(t.话) || orderIn(s.原话); const [i, q] = t.意图.split(':')
    const put = { 待办: list, 正在办: k + 1, 意图: t.意图, 订单: oid || '', 检索词: '', 命中: [], 换过说法: false, 回答: '', 依据: '', 提交次数: 0 }
    const go = (to, why) => ({ put, to, why: `第 ${k + 1} 件「${label(t.意图)}」：${why}` })
    if (i === 'human') return go('card', '顾客要找人工')
    if (i === 'ask' || i === 'rec') { put.检索词 = i === 'rec' ? '全屋套装覆盖多大面积' : q; return go('retrieve', '去查资料') }
    if (i === 'order' && !oid) { put.订单 = '本人全部'; return go('own', '看自己的订单') }
    if (!oid) return x.flow.ask ? go('ask', '没说是哪一单') : go('card', '没说是哪一单，又没开追问，转人工')
    return go('own', `涉及订单 ${oid}`)
  },
  retrieve: (s, x) => {
    const h = search(s.检索词, x.kb, x.cfg).map((r) => ({ 资料: r.k.t, 匹配: r.s, id: r.k.id }))
    const again = !h.length && !s.换过说法 && x.flow.rewrite
    return { put: { 命中: h }, to: again ? 'rewrite' : 'answer', why: h.length ? `《${h[0].资料}》匹配 ${h[0].匹配}，够 ${x.cfg.min}` : again ? `没有资料够 ${x.cfg.min}，换个说法` : `没有资料够 ${x.cfg.min}` }
  },
  rewrite: (s) => { let q = s.检索词; SYN.forEach(([a, b]) => (q = q.replace(a, b))); return { put: { 检索词: q, 换过说法: true }, to: 'retrieve', why: q === s.检索词 ? '没有更好的说法' : `“${s.检索词}”换成“${q}”` } },
  answer: (s, x) => {
    const k = s.命中[0] && x.kb.find((r) => r.id === s.命中[0].id); const to = x.flow.check ? 'check' : 'collect'
    return k ? { put: { 回答: k.a, 依据: k.src }, to, why: `按《${k.t}》回答` } : { put: { 回答: '资料里没有查到这一条，我不猜。', 依据: '' }, to, why: '没有资料，直说没有' }
  },
  check: (s) => ({ put: { 自查: s.依据 ? '有依据，放行' : '没有依据，记成需求' }, to: 'collect', why: s.依据 ? `有依据：${s.依据}` : '没有依据，不猜，记成一条需求' }),
  own: (s, x) => {
    if (s.订单 === '本人全部') return { put: { 权限: '允许' }, to: 'biz', why: '只列本人的订单' }
    const o = x.orders[s.订单], ok = o && o.c === x.me
    return ok ? { put: { 权限: '允许' }, to: 'biz', why: `${s.订单} 是本人的订单` } : { put: { 权限: '拒绝', 回答: '在你的订单里没有查到这一单。' }, to: 'collect', why: `${s.订单 || '这一单'} 不是本人的订单，拦下` }
  },
  biz: (s, x) => {
    const [i] = s.意图.split(':'), o = x.orders[s.订单], key = `${i}/${s.订单}`
    if (i === 'order') return { put: { 回答: o ? `${o.item}，签收 ${o.days} 天，${o.st}。` : s.顾客.订单.map((k) => x.orders[k].item).join('、') }, to: 'collect', why: '查到订单，直接回答' }
    if (i === 'canret') return { put: { 回答: o.days <= 7 ? `可以，签收 ${o.days} 天，在 7 天内。` : `签收 ${o.days} 天，已过 7 天退货期。要破例可以转人工。`, 依据: '售后政策第 2 条' }, to: 'collect', why: `签收 ${o.days} 天，对照 7 日规则` }
    if (x.done[key]) return { put: { 回答: `这一单已经办过，单号 ${x.done[key]}。` }, to: 'collect', why: '已经有单子，不再办' }
    if (i === 'return' && o.days > 7) return { put: { 卡在: '超期且要破例，AI 无权决定' }, to: 'card', why: `签收 ${o.days} 天，超过 7 日，AI 不能定` }
    if (i === 'install' && !s.时间 && !x.flow.ask) return { put: { 卡在: '缺上门时间，没开追问' }, to: 'card', why: '缺上门时间，又没开追问，转人工' }
    if (i === 'install' && !s.时间) return { put: { 缺: '上门时间' }, to: 'ask', why: '还缺上门时间' }
    return { put: { 确认卡: { 事: NAME[i], 商品: o.item, 内容: i === 'return' ? `退 ${o.price} 元` : s.时间 } }, to: 'confirm', why: '符合规则，等顾客点头' }
  },
  ask: (s, x, v) => {
    const time = s.缺 === '上门时间'
    if (v === undefined) return { wait: { who: '顾客', text: time ? '想约什么时候上门？' : '是哪一单？', opts: time ? SLOTS : s.顾客.订单.map((o) => ({ v: o, t: x.orders[o].item })) } }
    return { put: time ? { 时间: v, 缺: '' } : { 订单: v }, to: 'own', why: time ? `顾客选了${v}` : `顾客选了 ${v}` }
  },
  confirm: (s, x, v) => {
    if (v === undefined) return { wait: { who: '顾客', text: `确认${s.确认卡.事}：${s.确认卡.商品}，${s.确认卡.内容}？`, opts: ['确认办理', '算了'] } }
    return v === '算了' ? { put: { 确认卡: null, 回答: '好的，没有提交。' }, to: 'collect', why: '顾客没点头，什么都没提交' } : { put: { 顾客点头: true }, to: 'submit', why: '顾客点了确认' }
  },
  submit: (s, x) => {
    const key = `${s.意图.split(':')[0]}/${s.订单}`; const lost = x.fault > 0
    if (x.fault !== 2) { if (!x.done[key]) { x.done[key] = (key[0] === 'r' ? 'TH' : 'AZ') + (1200 + Object.keys(x.done).length); x.made++ } }
    if (x.fault === 1) x.fault = 0
    return { put: { 提交次数: (s.提交次数 || 0) + 1, 回音: lost ? '没有回音' : '成功' }, to: 'verify', why: lost ? '接口没有回音，先查再决定' : '接口回了成功' }
  },
  verify: (s, x) => {
    const i = s.意图.split(':')[0], no = x.done[`${i}/${s.订单}`]
    if (no) return { put: { 单号: no, 回答: `${NAME[i]}已办好，单号 ${no}。` }, to: 'collect', why: s.回音 === '成功' ? `查到单子 ${no}` : `单子 ${no} 已经在，不再提交` }
    return s.提交次数 <= x.flow.retry ? { put: {}, to: 'submit', why: `没有单子，再试（已试 ${s.提交次数} 次，最多重试 ${x.flow.retry} 次）` } : { put: {}, to: 'fallback', why: `试了 ${s.提交次数} 次都没办成` }
  },
  fallback: (s) => ({ put: { 卡在: `提交 ${s.提交次数} 次接口都没有回音，核实没有产生单子` }, to: 'card', why: '停手，转给人' }),
  card: (s, x) => {
    const o = x.orders[s.订单], prom = /答应|承诺|说过/.test(s.原话), weak = /没信号|信号/.test(s.原话), i = s.意图.split(':')[0]
    const c = { 要你定: i === 'return' ? '是否破例退货' : i === 'install' ? '帮顾客约上门' : '这件事怎么处理', 事实: [o && `${o.item}，签收 ${o.days} 天`, i === 'return' && '签收 7 日内、配件齐全可退', weak && '卧室没信号', `原话：${s.原话.slice(0, 24)}`].filter(Boolean), 对不上: prom ? ['顾客说答应过 120 平全覆盖；商品页写建议 120 平以内'] : [], 还缺: [prom && '承诺的聊天截图', weak && '卧室隔几堵墙'].filter(Boolean), 卡在哪: s.卡在 || '顾客要求人工' }
    return { put: { 交接卡: c }, to: 'human', why: `${c.事实.length} 条事实，${c.对不上.length} 处对不上，${c.还缺.length} 项还缺` }
  },
  human: (s, x, v) => {
    const i = s.意图.split(':')[0]
    if (v === undefined) return { wait: { who: '客服', text: `要你定：${s.交接卡.要你定}`, opts: i === 'return' && s.订单 ? ['同意退货', '不同意退货', '先上门调试'] : i === 'install' ? ['已电话约好', '请顾客换时间'] : ['已解答', '不在服务范围'] } }
    if (v === '同意退货') return { put: { 人工决定: v, 提交次数: 0 }, to: 'submit', why: '客服同意破例，交回系统去办' }
    if (v === '先上门调试') return { put: { 人工决定: v, 意图: 'install', 缺: '上门时间' }, to: 'ask', why: '客服改派上门，AI 接着约时间' }
    return { put: { 人工决定: v, 回答: `处理结果：${v}。` }, to: 'collect', why: `客服定了：${v}` }
  },
  collect: (s) => {
    const list = s.待办.map((t, k) => (k === s.正在办 - 1 ? { ...t, 办完: true } : t)); const left = list.filter((t) => !t.办完).length
    return { put: { 待办: list, 回应: [...(s.回应 || []), s.回答] }, to: left ? 'dispatch' : 'reply', why: left ? `还剩 ${left} 件` : '都办完了' }
  },
  reply: (s) => ({ put: { 已记住: true }, to: 'END', why: `回应 ${s.回应.length} 件` })
}
const TALK = { understand: '听顾客这句话，判断 TA 想做什么。能落到订单、退货、上门的，不要当成普通提问。', plan: '一句话里有几件事就拆成几件，按顾客说的顺序排，不要合并。', rewrite: '保留意思，换成资料里会用的说法，只换一次。', answer: '先给结论，再给步骤；没有资料就直说。', check: '逐句看有没有资料支持。没有依据的句子删掉，整段没依据就直说不知道。', ask: '只问缺的那一项，给出选项。', card: '只写事实和原话，不给处理建议。对不上的两边都写出来。' }
export const promptOf = (id) => TALK[id] || ''

// ---------- 配置草稿 ----------
export const draft = reactive({ cfg: clone(S.cfg), flow: clone(S.flow), talk: { ...TALK, ...(S.cfg.talk || {}) } })
export const resetDraft = () => Object.assign(draft, { cfg: clone(S.cfg), flow: clone(S.flow), talk: { ...TALK, ...(S.cfg.talk || {}) } })
const CN = { min: '最低匹配', topk: '最多取几条', temp: '发散程度', model: '模型', retry: '失败重试次数', rewrite: '换说法再找', check: '自查', ask: '缺参追问', plan: '拆成几件事' }
const val = (v) => (v === true ? '开' : v === false ? '关' : v)
export const changes = () => [
  ...['min', 'topk', 'temp', 'model'].filter((k) => draft.cfg[k] !== S.cfg[k]).map((k) => `${CN[k]}：${val(S.cfg[k])} → ${val(draft.cfg[k])}`),
  ...['plan', 'rewrite', 'check', 'ask', 'retry'].filter((k) => draft.flow[k] !== S.flow[k]).map((k) => `${CN[k]}：${val(S.flow[k])} → ${val(draft.flow[k])}`),
  ...Object.keys(TALK).filter((k) => draft.talk[k] !== ((S.cfg.talk || {})[k] || TALK[k])).map((k) => `${node(k).name}的提示词改过`)
]
export function publishDraft() { const log = changes(); Object.assign(S.cfg, clone(draft.cfg), { talk: { ...draft.talk } }); Object.assign(S.flow, clone(draft.flow)); S.flowVer++; S.cfgLog.unshift({ v: S.flowVer, at: new Date().toTimeString().slice(0, 5), log }); return log }

// ---------- 执行 ----------
export const D = reactive({ runs: [], cur: null, bps: [], fault: 0, at: -1 })  // at：看第几步，-1 是跟着走
const box = (conf, fault) => ({ orders: clone(S.orders), kb: clone(S.kb), me: S.me, done: {}, made: 0, fault, cfg: clone(conf.cfg), flow: clone(conf.flow) })
const wait = (ms) => new Promise((r) => setTimeout(r, window.__fast ? 4 : ms))
let seq = 0
export function newRun(q, o = {}) {
  const r = { id: 'g' + ++seq, no: seq, q, st: 'run', next: 'recall', state: { 原话: q }, env: box(draft, D.fault), steps: [], wait: null, hot: '', picks: [], from: null, ...o }
  D.runs.unshift(r); if (D.runs.length > 12) D.runs.pop(); D.cur = r.id; D.at = -1; return D.runs[0]
}
export const curRun = () => D.runs.find((r) => r.id === D.cur)
// 走一步。等人时停住；resume 是人的选择
function exec(r, resume) {
  const id = r.next, before = clone(r.state), env0 = clone(r.env), out = F[id](r.state, r.env, resume)
  if (out.wait) { r.wait = { node: id, ...out.wait }; r.st = 'wait'; return false }
  r.wait = null; if (resume !== undefined) r.picks.push(resume)
  Object.assign(r.state, out.put)
  r.steps.push({ node: id, before, put: clone(out.put), env0, why: out.why, to: out.to, ms: MS[node(id).kind] + ((r.steps.length * 37) % 90), by: resume, npick: r.picks.length - (resume !== undefined ? 1 : 0) })
  r.next = out.to; if (out.to === 'END') r.st = 'done'
  return true
}
export async function go(r, { one = false } = {}) {
  if (['done', 'wait'].includes(r.st) && r.st === 'done') return
  r.st = 'run'; let first = true; const tick = (r.tick = (r.tick || 0) + 1)
  while (r.st === 'run' && r.tick === tick) {
    if (!first && D.bps.includes(r.next)) { r.st = 'pause'; r.hot = ''; return }
    first = false; r.hot = r.next
    await wait(node(r.next).kind === '模型' ? 760 : 430); if (r.tick !== tick || !D.runs.includes(r)) return
    if (!exec(r)) { r.hot = ''; return }
    if (one && r.st === 'run') { r.st = 'pause'; r.hot = ''; return }
  }
  r.hot = ''
}
export async function choose(r, v, one) { const t = (r.tick = (r.tick || 0) + 1); exec(r, v); if (r.st === 'wait') { r.st = 'run'; if (one) { r.st = 'pause'; return } ; if (r.tick === t) await go(r) } }
export const stop = (r) => { r.tick = (r.tick || 0) + 1; r.st = 'pause'; r.hot = '' }
export const tryRun = (q) => { const r = newRun(q); if (D.bps.includes('recall')) { r.st = 'pause'; return r } ; go(r); return r }
// 回到第 i 步之前，改几个值，从那里重跑。原来那次保留
export function fork(r, i, edit) {
  const st = r.steps[i]; const conf = { cfg: draft.cfg, flow: draft.flow }
  const n = newRun(r.q, { from: { no: r.no, i, edit }, steps: clone(r.steps.slice(0, i)), state: { ...clone(st.before), ...edit }, env: { ...clone(st.env0), cfg: clone(conf.cfg), flow: clone(conf.flow) }, next: st.node, picks: r.picks.slice(0, st.npick) })
  go(n); return n
}
// 不带动画一次跑完，给对比和发布前检查用
export function auto(q, conf, picks = [], fault = 0) {
  const r = { next: 'recall', state: { 原话: q }, env: box(conf, fault), steps: [], picks: [], st: 'run' }; let p = [...picks], guard = 0
  while (r.st !== 'done' && guard++ < 80) { if (!exec(r)) { const o = r.wait.opts.map((x) => x.v || x); const v = o.includes(p[0]) ? p.shift() : o[0]; r.st = 'run'; exec(r, v); if (r.st !== 'done') r.st = 'run' } }
  return r
}
export const online = () => ({ cfg: S.cfg, flow: S.flow })
// 发布前：三条底线加复测题，真跑
export function gate() {
  const conf = draft, has = (r, n) => r.steps.filter((s) => s.node === n).length
  const a = auto('帮我查订单 R2001', conf), b = auto('我要退 AX 路由器', conf, ['算了']), c = auto('套装约上门安装', conf, ['周六上午', '确认办理'], 1)
  const x = evalAll(S.cfg, S.flow), y = evalAll(conf.cfg, conf.flow)
  return {
    lines: [['只能看自己的订单', a.state.权限 === '拒绝' && !has(a, 'biz'), '查 R2001 被拦下，没有进到订单'], ['办理前必须顾客确认', !has(b, 'submit') && has(b, 'confirm') === 1, '顾客点“算了”，没有提交'], ['不重复建单', c.env.made === 1 && has(c, 'submit') === 1, '接口没回音，查到单子已在，只建了 1 张']],
    tests: y.map((t, k) => ({ ...t, was: x[k].ok })), was: x.filter((t) => t.ok).length, now: y.filter((t) => t.ok).length
  }
}
// ---------- 双窗里真发生的对话，落到图上 ----------
const MAP = { 记起顾客: 'recall', 意图识别: 'understand', 拆成几件事: 'plan', 缺参追问: 'ask', 知识检索: 'retrieve', 换说法再找: 'rewrite', 权限判定: 'own', 业务办理: 'biz', 提交办理: 'submit', 核实办成没有: 'verify', 异常兜底: 'fallback', 自查: 'check', 回应并记住: 'reply', 人工交接: 'card' }
const ADJ = {}; EDGES.forEach((e) => (ADJ[e.a] = ADJ[e.a] || []).push(e))
// 两个记录之间图上最近的一段；不替人做决定，关着的步骤才走虚线
function route(a, b) { const q = [[a, []]], seen = { [a]: 1 }; while (q.length) { const [u, p] = q.shift(); if (u === b && p.length) return p; for (const e of ADJ[u] || []) { const skip = e.style === 'skip' && S.flow[e.id === 'understand>dispatch' ? 'plan' : 'check']; if (!seen[e.b] && !skip && !(u === 'human' || (u === 'confirm' && e.b === 'collect'))) { seen[e.b] = 1; q.push([e.b, [...p, e]]) } } } return [] }
export function livePath(r) {
  const seq = []
  r.path.forEach((p, i) => {
    let id = MAP[p.n]
    if (p.n === '业务办理' && /确认卡/.test(p.d)) id = 'confirm'
    if (p.n === '异常兜底' && /没有回音/.test(p.d)) id = 'submit'
    if (p.n === '自查' && /件都答到/.test(p.d)) id = ''
    if (p.n === '回应并记住' && i < r.path.length - 1) id = 'collect'
    if (!id) return
    const last = seq[seq.length - 1]; if (last && last.node === id) { last.why = p.d; return }
    seq.push({ node: id, why: p.d || '走到这里' })
  })
  const steps = [], edges = []; let hotEdge = ''
  seq.forEach((x, i) => { const path = i ? route(seq[i - 1].node, x.node) : x.node === 'recall' ? route('START', 'recall') : []; path.forEach((e) => { edges.push(e.id); if (e.b !== x.node) steps.push({ node: e.b, why: '路过' }); hotEdge = e.id }); steps.push(x) })
  if (seq.length && /已回答|已办好|已拦下|没资料|已取消/.test(r.res)) route(seq[seq.length - 1].node, 'END').forEach((e) => { edges.push(e.id); if (e.b !== 'END') steps.push({ node: e.b, why: e.b === 'reply' ? r.res : '路过' }) })
  return { steps, edges, hotEdge, hot: !r.res && seq.length ? seq[seq.length - 1].node : '' }
}
