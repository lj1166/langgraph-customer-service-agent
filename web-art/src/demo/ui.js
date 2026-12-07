/* eslint-disable */
// 页面用到的动作，从引擎补齐
import * as E from './engine.js'
import { S, start, startReturn, pickSlot, handoff, uid, ai } from './engine.js'
import * as L from './live.js'
export * from './engine.js'
export { live, upload } from './live.js'
// 有后端就走真流程，没有（离线双击打开）就走演示引擎
const pick2 = (name, demo) => (...a) => (L.live.on ? L[name] : demo)(...a)
export const say = pick2('say', E.say)
export const confirmOp = pick2('confirmOp', E.confirmOp)
export const relayOk = pick2('relayOk', E.relayOk)
export const openCase = pick2('openCase', E.openCase)
export const staffSay = pick2('staffSay', E.staffSay)
export const decide = pick2('decide', E.decide)
export const closeCase = pick2('closeCase', E.closeCase)
export const reset = pick2('reset', E.reset)
export const caseOf = pick2('caseOf', E.caseOf)
export const startRun = start
export async function go0(b, m) {
  if (L.live.on) return L.go0(b, m)
  const [k, o] = b.split(':'); if (m) m.used = b; S.pref.点选++; S.started = true
  if (k === '办退货') { start('点：退货'); return startReturn(o) }
  if (k === '约上门') { start('点：约上门'); return pickSlot(o) }
  if (k === '转人工') { start('点：转人工'); const last = S.chat.filter(x => x.who === 'me').slice(-1)[0]; return handoff({ intent: o ? 'return' : 'human', order: o || '', text: last ? last.text : '想找人工客服', mid: last && last.id }) }
}
export function noteDiff(m, v) {
  S.track.我这里不一样++; m.diff = v; m.dif = false
  if (L.live.on) { L.note(m, '我这里不一样：' + v); return ai({ 没这个按钮: '可能是固件版本不同，我帮你转人工看一下？', 点了没反应: '刷新页面再点一次，还不行我帮你转人工。', 页面不一样: '你的型号可能不同，我帮你转人工看一下？' }[v], { btn: ['转人工'] }) }
  const k = S.kb.find(x => x.id === m.kid), w = `${k.t}第 ${m.at_ + 1} 步：${v}`, n = S.needs.find(x => x.key === 'diff:' + m.kid && x.st === '待看')
  if (n) { n.words.includes(w) || n.words.push(w) } else S.needs.unshift({ id: uid('n'), key: 'diff:' + m.kid, t: `《${k.t}》的图对不上`, kind: '有资料没答好', who: ['林*'], words: [w], now: '顾客看图时点了“我这里不一样”', by: '需要人核对界面截图', st: '待看', draft: null, fresh: true })
  ai({ 没这个按钮: '可能是固件版本不同，我帮你转人工看一下？', 点了没反应: '刷新页面再点一次，还不行我帮你转人工。', 页面不一样: '你的型号可能不同，我帮你转人工看一下？' }[v], { btn: ['转人工'] })
}
export function noteUnsolved(m) {
  S.track.点没解决++; m.un = 1; const k = S.kb.find(x => x.id === m.kid)
  if (L.live.on) { L.note(m, '没解决'); return ai('抱歉没帮上。要不要转给人工？', { btn: ['转人工'] }) }
  if (k && !S.needs.find(x => x.key === 'un:' + m.kid && x.st === '待看')) S.needs.unshift({ id: uid('n'), key: 'un:' + m.kid, t: `《${k.t}》没解决问题`, kind: '有资料没答好', who: ['林*'], words: [S.runs[0] ? S.runs[0].q : k.t], now: k.a, by: k.src, st: '待看', draft: null, target: k.id, fresh: true })
  ai('抱歉没帮上。要不要转给人工？', { btn: ['转人工'] })
}
export const SCENES = [
  ['超期争议转人工', '看原话怎么飞进交接卡', () => say('当时答应 120 平全覆盖，卧室没信号，我要退套装')],
  ['一句三件事', '拆开，一件件答', () => say('套装卧室没信号，能不能退？顺便改下密码')],
  ['看图改密码', '一步一图', () => say('怎么改 Wi-Fi 密码')],
  ['直接退货', '确认一次，给单号', () => go0('办退货:R1001')],
  ['接口没回音', '先查再决定，不重复下单', () => { S.fault = 1; go0('约上门:R1002') }],
  ['帮我选一款', '点三个条件，两款并排', () => say('帮我选一款')],
  ['没答上', '不猜，记成需求', () => say('朋友来了不想给密码')],
  ['查别人的订单', '拦下', () => say('帮我查订单 R2001')],
]
