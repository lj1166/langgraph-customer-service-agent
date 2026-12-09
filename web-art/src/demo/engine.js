/* eslint-disable */
import { reactive, watch } from 'vue';
import { seed, SHOP, PRODUCTS, SLOTS, TESTQ } from './data.js';
export { SHOP, PRODUCTS, SLOTS, TESTQ };
const KEY = 'bishe-art-v1';
const LOCAL = ['view', 'staffTab', 'adminTab'];             // 每个窗口自己看哪一页，不互相带动
let saved = null, mine_ = null; try { saved = JSON.parse(localStorage.getItem(KEY)); mine_ = JSON.parse(sessionStorage.getItem(KEY)); } catch (e) {}
export const S = reactive({ ...seed(), ...(saved || {}), ...(mine_ || {}) });
let lastJson = '';
const shared = () => JSON.stringify(S, (k, v) => LOCAL.includes(k) ? undefined : v);
watch(S, () => { const j = shared(); try { sessionStorage.setItem(KEY, JSON.stringify(Object.fromEntries(LOCAL.map(k => [k, S[k]])))); if (j !== lastJson) localStorage.setItem(KEY, lastJson = j); } catch (e) {} }, { deep: true });
addEventListener('storage', e => { if (e.key === KEY && e.newValue && e.newValue !== lastJson) { lastJson = e.newValue; Object.assign(S, JSON.parse(e.newValue)); } });
export const uid = p => p + (++S.uid);
export const wait = ms => new Promise(r => setTimeout(r, window.__fast ? 5 : ms));
export const now = () => { const d = new Date(); return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); };
export const push = (who, type, o = {}) => { const m = { id: uid('m'), who, type, at: now(), ts: Date.now(), ...o }; S.chat.push(m); return S.chat[S.chat.length - 1]; };
export const msg = id => S.chat.find(m => m.id === id);
export const ai = (text, o = {}) => push('ai', 'text', { text, ...o });

// ---- 记录每次走到哪 ----
let run = null;
export const start = q => { run = { id: uid('r'), q, at: now(), ts: Date.now(), live: 1, path: [], res: '' }; S.runs.unshift(run); run = S.runs[0]; S.runs.length > 60 && S.runs.pop(); };
const node = (n, d = '') => run && run.path.push({ n, d });
let hold = false;                                           // 一句几件事时，全答完才算完
const end = r => { if (run && !hold) run.res = r; };
const think = async (t, ms = 520) => { S.status = t; await wait(ms); S.status = ''; };

// ---- 检索：按说法重合度打分，阈值、数量、换说法都真的起作用 ----
export const clean = t => t.toLowerCase().replace(/[\s，。？！,.?!、“”"]/g, '');
const grams = t => { const r = new Set(); for (let i = 0; i < t.length - 1; i++) r.add(t.slice(i, i + 2)); return r; };
const score = (q, a) => { q = clean(q); a = clean(a); if (q.includes(a)) return 1; const A = grams(q), B = grams(a); let n = 0; B.forEach(x => A.has(x) && n++); return B.size ? +(n / B.size * 0.9).toFixed(2) : 0; };
export const SYN = [['口令', '密码'], ['换一下', '改密码'], ['网络挂了', '没网'], ['没反应', '连不上']];
export function search(q, kb = S.kb, cfg = S.cfg) {
  return kb.filter(k => k.on).map(k => ({ k, s: Math.max(...k.asks.map(a => score(q, a))) })).filter(x => x.s >= cfg.min).sort((a, b) => b.s - a.s).slice(0, cfg.topk);
}
export function find(q, log = true) {
  let h = search(q); if (log) { S.calls.检索++; node('知识检索', h.length ? `找到《${h[0].k.t}》，匹配 ${h[0].s}` : '没有够格的资料'); }
  if (!h.length && S.flow.rewrite) {
    let q2 = q; SYN.forEach(([a, b]) => q2 = q2.replace(a, b));
    if (q2 !== q) { h = search(q2); if (log) { S.calls.检索++; node('换说法再找', `“${q2}”${h.length ? '，找到了' : '，还是没有'}`); } }
  }
  if (!h.length && log) S.calls.没找到++;
  return h;
}
// ---- 听懂：原型用规则代替模型 ----
export function intents(t) {
  const r = [];
  const explicit = /(我?要|想|申请|办理|帮我).{0,6}退|^退货$|退了吧/.test(t) && !/能不能退|能退吗|可以退|几天能退|多久能退/.test(t);
  if (/人工|真人/.test(t)) return ['human'];
  if (explicit) return ['return'];
  if (/(查|看).{0,4}订单|订单.{0,4}(到哪|状态)|物流|R\d{4}/.test(t) && !/安装|上门|退/.test(t)) r.push('order');
  if (/推荐|买哪|选哪|哪款|帮我选/.test(t)) r.push('rec');
  if (/(预约|约).{0,4}(安装|上门)|上门安装|要安装/.test(t) && !/收费|要钱|安装费/.test(t)) r.push('install');
  if (/没信号|信号/.test(t)) r.push('ask:信号弱');
  if (/能不能退|能退吗|可以退|还能退/.test(t)) r.push('canret');
  if (!r.length) r.push('ask:' + t);
  return r;
}
export const orderIn = t => (t.match(/R\d{4}/) || [])[0] || (/套装|全屋/.test(t) ? 'R1002' : /AX|单台/.test(t) ? 'R1001' : '');
const NAME = { return: '退货', install: '上门安装' };

export async function say(text) {
  text = text.trim(); if (!text) return;
  S.started = true; S.pref.打字++;
  const m = push('me', 'text', { text });
  const held = S.cases.find(c => c.st === '处理中' && !c.conv);
  if (held) { extra(held, text, m.id); return; }              // 人工接手后 AI 不插话
  start(text); node('记起顾客', '本次对话、订单');
  if (/^(算了|不退了|不用了|先不)/.test(text) && Object.keys(S.ops).length) { cancelAll(); node('意图识别', '改口'); ai('好的，没有提交。'); return end('已取消'); }
  if (S.asking) { const a = S.asking; S.asking = null; const oid = orderIn(text) || text.match(/R\d{4}/)?.[0]; if (oid) { node('意图识别', '回答了刚才的追问'); return a.kind === 'install' ? pickSlot(oid) : a.kind === 'canret' ? canRet(oid) : startReturn(oid); } }
  await think('正在理解你的问题');
  const parts = S.flow.plan ? text.split(/顺便|另外|还有|再帮我/).filter(x => clean(x)) : [text];
  let list = []; parts.forEach(p => intents(p).forEach(i => list.push({ i, p })));
  if (!S.flow.plan) list = list.slice(0, 1);
  list = list.filter((x, k) => list.findIndex(y => y.i === x.i) === k);
  node('意图识别', list.map(x => ({ return: '要退货', install: '约上门', order: '查订单', rec: '选购', human: '找人工', canret: '问能不能退' }[x.i.split(':')[0]] || '提问')).join('、'));
  const wc = S.cases.find(c => !c.conv && c.st === '等人工' && list.length === 1 && (list[0].i === 'human' || list[0].i === c.intent && (orderIn(text) || c.order) === c.order));
  if (wc) { extra(wc, text, m.id); ai('已经补充给人工客服，有结果会马上告诉你。'); return end('补充进交接卡'); }
  if (list.length > 1) {
    node('拆成几件事', `${list.length} 件`);
    const pm = push('ai', 'plan', { items: list.map(x => ({ t: { canret: '这套能不能退', return: '办退货', install: '约上门', order: '查订单', rec: '选一款' }[x.i.split(':')[0]] || (x.i.includes('信号') ? '卧室信号弱' : clean(x.p).slice(0, 14)), ok: false })) });
    hold = true; for (let n = 0; n < list.length; n++) { await one(list[n].i, list[n].p, text, m.id); msg(pm.id).items[n].ok = true; } hold = false;
    if (S.flow.check) { node('自查', `${list.length} 件都答到了，依据齐`); ai(`你问的 ${list.length} 件都回答了。`, { small: true }); }
    return end('已回答');
  }
  await one(list[0].i, list[0].p, text, m.id);
}
export async function one(i, part, full, mid) {
  const [k, q] = i.split(':'); const oid = orderIn(full);
  if (k === 'human') return handoff({ intent: 'human', text: full, mid });
  if (k === 'rec') return recommend();
  if (k === 'order') return queryOrder(oid);
  if (k === 'return') return oid ? startReturn(oid, full, mid) : askOrder('return');
  if (k === 'canret') return oid ? canRet(oid) : askOrder('canret');
  if (k === 'install') return oid ? pickSlot(oid) : askOrder('install');
  return answer(q || part, full, mid);
}
export async function answer(q, full, mid) {
  await think('正在查资料');
  const h = find(q);
  if (!h.length) {
    if (S.flow.check) node('自查', '没有依据，不猜');
    ai('资料里没有查到这一条，我不猜。需要的话我帮你转人工。', { gap: 1, btn: ['转人工'] }); end('没资料'); return gap(full || q);
  }
  const k = h[0].k; if (S.flow.check) node('自查', `有依据：${k.src}`);
  push('ai', k.steps && k.steps.length ? 'steps' : 'text', { text: k.a, kid: k.id, src: k.src, steps: k.steps, at_: 0, other: h.slice(1).map(x => x.k.t) });
  node('回应并记住', k.t); end('已回答');
}
export function gap(text) {
  const key = /访客|客人|朋友来|别人来/.test(text) ? 'guest' : /发票/.test(text) ? 'invoice' : 'x:' + clean(text).slice(0, 8);
  let n = S.needs.find(x => x.key === key && x.st === '待看');
  if (!n) { const kind = key === 'invoice' ? '听懂了办不了' : '没资料'; S.needs.unshift({ id: uid('n'), key, t: text.slice(0, 18), kind, who: [], words: [], now: '资料里没有这一条，直说没有', by: '没有可用依据，答案留空', st: '待看', draft: null }); n = S.needs[0]; }
  if (!n.words.includes(text)) n.words.unshift(text); if (!n.who.includes('林*')) n.who.unshift('林*'); n.fresh = true;
}
export async function askOrder(kind) {
  if (!S.flow.ask) return handoff({ intent: 'human', text: '没说清是哪一单' });
  node('缺参追问', '缺：哪一单'); S.asking = { kind };
  push('ai', 'pick', { text: '是哪一单？', opts: mine().map(o => ({ v: o, t: `${S.orders[o].item}（${o}）` })), kind }); end('等顾客补充');
}
export const mine = () => Object.keys(S.orders).filter(o => S.orders[o].c === S.me);
export function own(oid) { const o = S.orders[oid]; S.calls.订单查询++; const ok = o && o.c === S.me; node('权限判定', ok ? '本人订单，允许' : '不是本人的订单，拒绝'); if (!ok) { S.calls.越权拦下++; ai('在你的订单里没有查到这一单。'); end('已拦下'); } return ok; }
export async function queryOrder(oid) {
  if (!oid) { node('业务办理', '列出本人订单'); push('ai', 'orders', { text: '这是你的订单：' }); return end('已回答'); }
  await think('正在查你的订单'); if (!own(oid)) return; const o = S.orders[oid];
  node('业务办理', '查到订单'); push('ai', 'orders', { text: '查到了：', only: oid }); end('已回答');
}
export async function canRet(oid) {
  await think('正在核对退货条件'); if (!own(oid)) return; const o = S.orders[oid]; S.calls.检索++; node('业务办理', `签收 ${o.days} 天，对照 7 日规则`);
  if (o.days <= 7) ai(`可以。${o.item}签收 ${o.days} 天，在 7 天内。`, { src: '售后政策第 2 条', kid: 'k4', btn: ['办退货:' + oid] });
  else ai(`${o.item}签收 ${o.days} 天，已过 7 天退货期，我不能直接办。要破例可以转给人工决定。`, { src: '售后政策第 2 条', kid: 'k4', btn: ['转人工:' + oid] });
  end('已回答');
}
export async function startReturn(oid, full = '', mid = '') {
  if (S.done['return/' + oid]) return ai(`这一单已经办过退货，单号 ${S.done['return/' + oid]}。`);
  await think('正在查你的订单'); if (!own(oid)) return; const o = S.orders[oid];
  if (o.days > 7) { node('业务办理', `签收 ${o.days} 天，超过 7 日，AI 不能定`); return handoff({ intent: 'return', order: oid, text: full || `${o.item}要退货`, mid }); }
  push('ai', 'pick', { text: '退货原因是什么？', kind: 'reason', oid, opts: ['不想要了', '连不上网', '买错型号'].map(v => ({ v, t: v })) }); end('等顾客补充');
}
export function confirmCard(kind, oid, time) {
  const o = S.orders[oid], key = `${kind}/${oid}`; Object.values(S.ops).filter(x => x.oid === oid).forEach(x => { const m = msg(x.mid); m.off = '已换新的一张'; delete S.ops[`${x.kind}/${x.oid}`]; });
  node('业务办理', '出确认卡，等顾客点头');
  const m = push('ai', 'confirm', { title: `确认${NAME[kind]}`, key, rows: kind === 'return' ? [['商品', o.item], ['退款', `${o.price} 元，原路退回`], ['要做的', '等快递上门取件，配件放齐']] : [['商品', o.item], ['时间', time], ['费用', o.kind === '套装' ? '含一次免费上门' : '80 元']] });
  S.ops[key] = { kind, oid, time, mid: m.id }; end('等顾客确认');
}
export async function confirmOp(m, yes) {
  const op = S.ops[m.key]; if (!op || op.mid !== m.id) { m.off = '已失效'; return; }
  if (!yes) { m.off = '没有提交'; delete S.ops[m.key]; S.track.停在确认卡没办++; return ai('好的，没有提交。'); }
  m.off = '已确认'; await submitOp(m.key);
}
export async function submitOp(key, byStaff) {
  const op = S.ops[key]; start(`提交${NAME[op.kind]}`); let tries = 0, ok = false;
  while (!ok && tries <= S.flow.retry) {
    tries++; S.calls.办理接口++; await think(tries > 1 ? '正在再试一次' : '正在提交'); node('提交办理', `第 ${tries} 次`);
    if (S.fault === 2) { S.calls.接口没回音++; await think('没有收到回音，正在查办成没有', 900); node('核实办成没有', '没有单子，没办成'); continue; }
    if (!S.done[key]) S.done[key] = (op.kind === 'return' ? 'TH' : 'AZ') + String(1100 + ++S.uid);
    if (S.fault === 1) { S.fault = 0; S.calls.接口没回音++; node('异常兜底', '接口没有回音，先查再决定'); await think('没有收到回音，正在查办成没有', 1100); node('核实办成没有', '单子已经在，不再提交'); }
    else node('核实办成没有', '已办成');
    ok = true;
  }
  delete S.ops[key];
  if (ok) { const o = S.orders[op.oid]; if (op.kind === 'return') o.st = '退货中'; else o.st = '已约' + op.time; push('ai', 'result', { title: `${NAME[op.kind]}已办好`, no: S.done[key], next: op.kind === 'return' ? '快递会上门取件，收到后退款。' : `师傅${op.time}上门，提前电话联系。`, tries }); end('已办好'); }
  else { node('异常兜底', `试了 ${tries} 次，停手`); ai(`${NAME[op.kind]}没有办成，没有产生单子。我帮你转给人工。`); await handoff({ intent: op.kind, order: op.oid, text: `${NAME[op.kind]}没有办成`, stuck: `提交 ${tries} 次接口都没有回音，核实没有产生单子`, time: op.time }); }
}
export function cancelAll() { Object.values(S.ops).forEach(x => { msg(x.mid).off = '没有提交'; }); S.ops = {}; }
export async function pickSlot(oid) { await think('正在查可约时段'); if (!own(oid)) return; if (S.done['install/' + oid]) return ai(`这一单已经约好，单号 ${S.done['install/' + oid]}，没有重复预约。`); node('缺参追问', '缺：上门时间'); push('ai', 'pick', { text: '想约什么时候上门？', kind: 'slot', oid, opts: SLOTS.map(v => ({ v, t: v })) }); end('等顾客补充'); }
export async function recommend() { node('缺参追问', '缺：面积、房间、宽带'); push('ai', 'rec', { text: '选三项，我帮你挑。', f: { 面积: '', 房间: '', 宽带: '' }, got: null }); end('等顾客补充'); }
export async function doRec(m) {
  start('选购推荐'); await think('正在比对两款产品'); node('知识检索', '查两款产品资料'); const big = m.f.面积 !== '80 平以内' || m.f.房间 !== '1～2 间';
  m.got = big ? 'p2' : 'p1'; m.over = m.f.面积 === '120 平以上'; node('自查', m.over ? '超出资料写的适用面积，必须提醒' : '结论有资料支持'); node('回应并记住', '给出推荐'); end('已回答');
}
export async function pick(m, v) {
  if (m.picked) return; m.picked = v; S.pref.点选++;
  if (m.kind === 'reason') { start('退货原因：' + v); if (v === '连不上网') { push('ai', 'try', { text: '要不要先试两步？很多是网线没插紧。也可以直接退。', oid: m.oid }); return; } return confirmCard('return', m.oid); }
  if (m.kind === 'slot') { start('选时段：' + v); return confirmCard('install', m.oid, v); }
  if (m.kind === 'lack') { const um = push('me', 'text', { text: v }); const c = S.cases.find(x => x.id === m.cid); fillLack(c, m.lack, v, um.id); return; }
  S.asking = null; push('me', 'text', { text: S.orders[v].item }); start(S.orders[v].item);
  return m.kind === 'install' ? pickSlot(v) : m.kind === 'canret' ? canRet(v) : startReturn(v);
}

// ---- 转人工与交接卡 ----
export async function handoff({ intent, order = '', text, mid = '', stuck = '', time = '' }) {
  S.track.找人工++;
  const open = S.cases.find(c => !c.conv && ['等人工', '处理中', '待核对'].includes(c.st) && c.intent === intent && c.order === order);
  if (open) return ai('这件事已经转给人工了，有结果会马上告诉你。');
  await think('正在整理你的情况', 800); const o = S.orders[order]; const over = o && intent === 'return' && o.days > 7;
  const meSaid = S.chat.filter(m => m.who === 'me').map(m => m.text).join(' ');
  if (!mid) mid = (S.chat.filter(m => m.who === 'me').slice(-1)[0] || {}).id;
  const facts = [];
  if (o) facts.push({ k: '订单', v: `${o.item}，签收 ${o.days} 天，${o.price} 元`, src: '系统', ref: 'o:' + order });
  if (intent === 'return') facts.push({ k: '退货规则', v: '签收 7 日内、配件齐全可退', src: '资料', ref: 'k:k4' });
  const weak = /没信号|信号/.test(meSaid), prom = /答应|承诺|说能|说过/.test(meSaid);
  if (weak) { facts.push({ k: '遇到的问题', v: '卧室没信号', src: '顾客', ref: 'm:' + mid, ed: 1 }); }
  const st = S.chat.find(m => m.type === 'steps' && m.kid === 'k3');
  if (st) facts.push({ k: '试过什么', v: st.at_ > 0 || st.fin ? '按步骤调过位置' : '看过调整步骤', src: '系统', ref: 'm:' + st.id });
  if (time) facts.push({ k: '想约时间', v: time, src: '顾客', ref: 'm:' + mid, ed: 1 });
  if (!weak && !time) facts.push({ k: '顾客说的', v: text.slice(0, 40), src: '顾客', ref: 'm:' + mid, ed: 1 });
  const clash = prom ? [{ a: '顾客说：答应过 120 平全覆盖', b: '商品页写：建议 120 平以内，承重墙会减弱信号', c: '系统：没有查到承诺记录', ra: 'm:' + mid, rb: 'k:k5' }] : [];
  const lack = []; if (prom) lack.push({ t: '承诺的聊天截图', q: '方便发一下当时说“全覆盖”的聊天截图吗？', o: ['截图找不到了', '我找一下再发'] }); if (weak) lack.push({ t: '卧室隔几堵墙', q: '主路由到卧室中间隔了几堵墙？', o: ['一堵', '两堵', '三堵以上'] });
  const c = { id: uid('C'), intent, order, st: '待核对', at: now(), title: over ? '是否破例退货' : intent === 'install' ? '帮顾客约上门' : '这件事怎么处理',
    one: over ? `${weak ? '卧室没信号，' : ''}要退${o.item}，已过 7 天退货期。` : stuck ? `${o.item}约上门没有办成。` : text.slice(0, 36), facts, clash, lack,
    did: [o ? '查过订单' : '', intent === 'return' ? '核对过退货规则' : '', st ? '教过调整位置' : ''].filter(Boolean), stuck: stuck || (over ? '超期且要破例，AI 无权决定' : '顾客要求人工'), prom: '只说了转人工核实，没有承诺结果', extra: [], exc: false, dec: '', why: '', keep: '', fresh: ['新'] };
  node('人工交接', `整理出 ${facts.length} 条事实，${clash.length} 处对不上，${lack.length} 项还缺`);
  S.cases.unshift(c); push('ai', 'relay', { cid: c.id, text: '我这样转告，对吗？' }); end('等顾客核对');
}
export const caseOf = id => S.cases.find(c => c.id === id);
export function relayOk(m) { const c = caseOf(m.cid); if (c.st !== '待核对') return; if (c.facts.some(f => /堵墙/.test(f.v))) c.lack = c.lack.filter(l => !/堵墙/.test(l.t)); c.st = '等人工'; m.off = 1; push('sys', 'text', { text: '已转给人工客服。等的时候可以问别的。' }); }
export function extra(c, text, mid) { c.extra.push({ t: text, ref: 'm:' + mid, isNew: 1 }); c.fresh.push('补充'); }
export function fillLack(c, t, v, mid) { const i = c.lack.findIndex(x => x.t === t); if (i >= 0) c.lack.splice(i, 1); c.facts.push({ k: t, v, src: '顾客', ref: 'm:' + mid, isNew: 1 }); c.fresh.push('补充'); }
export function openCase(c) { S.curCase = c.id; c.fresh = []; if (c.st === '等人工') { c.st = '处理中'; cpush(c, 'sys', 'text', { text: '客服正在看你的情况。' }); } }
// 起始样例那位顾客有自己的对话，不混进演示顾客的窗口
const cpush = (c, who, type, o) => { if (!c.conv) return push(who, type, o); c.conv.push({ id: uid('m'), who, type, at: now(), ...o }); };
export function staffSay(c, text, lack) { const l = lack && c.lack.find(x => x.t === lack); if (c.conv) { cpush(c, 'staff', 'text', { text }); if (l) { const v = l.o[0], mid = uid('m'); c.conv.push({ id: mid, who: 'me', type: 'text', text: v }); fillLack(c, l.t, v, mid); c.fresh = []; } return; } if (l) push('staff', 'pick', { text, kind: 'lack', cid: c.id, lack: l.t, opts: l.o.map(v => ({ v, t: v })) }); else push('staff', 'text', { text }); }
export const DECS = { return: ['同意退货', '不同意退货', '先上门调试'], exchange: ['同意换货', '改为保修维修', '按付费维修'], repair: ['同意免费保修', '按付费维修'], install: ['已电话约好', '请顾客换时间'], human: ['已解答', '不在服务范围'] };
export const WHYS = { 同意退货: ['本次情况特殊，破例一次', '页面说明不够清楚'], 不同意退货: ['已过退货期，且没有承诺记录', '商品页已写明适用面积'], 先上门调试: ['先看看是不是摆放问题', '调试后仍不行再谈退货'], 已电话约好: ['已人工登记时间'], 请顾客换时间: ['这个时段已约满'], 已解答: ['已说明办法'], 不在服务范围: ['本店暂不提供'], 同意换货: ['看图确认是质量问题'], 改为保修维修: ['问题能修好，先修'], 同意免费保修: ['看图不是人为损坏'], 按付费维修: ['进水、摔坏不在保修范围'] };
export const decText = (c, d, w) => `处理结果：${d}。${w}${/[。！]$/.test(w) ? '' : '。'}` + ({ 同意退货: '退款会原路退回，快递上门取件。', 先上门调试: '请在下面选一个上门时间，不另收费。', 不同意退货: '如果还有新的情况，可以继续补充。', 同意换货: '快递上门取件，收到后寄新机。', 改为保修维修: '快递上门取件，修好寄回，不收费。', 同意免费保修: '快递上门取件，修好寄回。', 按付费维修: '维修费会先报给你，同意了再修。' }[d] || '');
export async function decide(c, d, w) {
  c.dec = d; c.why = w; c.st = '已决定'; c.exc = d === '同意退货' && c.title === '是否破例退货'; c.facts.forEach(f => f.isNew = 0);
  cpush(c, 'staff', 'decision', { text: decText(c, d, w), dec: d }); if (c.conv) return;
  if (d === '同意退货') { S.ops['return/' + c.order] = { kind: 'return', oid: c.order, mid: S.chat[S.chat.length - 1].id }; await submitOp('return/' + c.order, 1); }
  if (d === '先上门调试') { start('人工改派上门'); await pickSlot(c.order); }
}
export function closeCase(c, keep) { c.keep = c.exc ? '不用' : keep; c.st = '已结案'; }

// ---- 需求卡 ----
export function retest(n) { const kb2 = n.draft ? (n.target ? S.kb.map(k => k.id === n.target ? { ...k, asks: [...k.asks, ...n.draft.asks], a: n.draft.a } : k) : [...S.kb, { ...n.draft, id: 'new', on: true }]) : S.kb;
  const hitNew = (q) => { const h = search(q, kb2)[0]; return h && (h.k.id === 'new' || h.k.id === n.target) ? h.k.a : h ? h.k.a : ''; };
  return n.words.map(q => { const b = search(q)[0]; return { q, b: b ? b.k.a : '没答上', a: hitNew(q) || '没答上' }; }); }
export function publish(n) { if (n.target) { const k = S.kb.find(x => x.id === n.target); k.asks.push(...n.draft.asks.filter(a => !k.asks.includes(a))); k.a = n.draft.a; k.up = '刚刚'; } else S.kb.unshift({ id: uid('k'), t: n.draft.t, asks: [...n.draft.asks], a: n.draft.a, src: n.draft.src || '客服运营填写', steps: n.draft.steps || [], on: true, up: '刚刚' }); n.st = '已发布'; n.fresh = false; }
// ---- 复测 ----
export function evalAll(cfg = S.cfg, flow = S.flow) { return TESTQ.map(([q, want]) => { let h = search(q, S.kb, cfg); if (!h.length && flow.rewrite) { let q2 = q; SYN.forEach(([a, b]) => q2 = q2.replace(a, b)); h = search(q2, S.kb, cfg); } const id = h[0] ? (/访客/.test(h[0].k.t) ? 'guest' : h[0].k.id) : null; return { q, got: h[0] ? h[0].k.t : '没找到', ok: id === want || (want === 'guest' && id === 'guest') }; }); }
export function reset() { const v = S.view; Object.assign(S, seed(), { view: v }); }

S.status = '';
