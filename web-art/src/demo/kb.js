/* eslint-disable */
// 知识库页用的动作：有后端走接口（改了存盘、顾客马上按新的答）；离线打开就在本页内存里改
import { S, clean } from './engine.js'
import * as L from './live.js'

const grams = (t) => { const r = new Set(); for (let i = 0; i < t.length - 1; i++) r.add(t.slice(i, i + 2)); return r }
const score = (q, a) => { q = clean(q); a = clean(a); if (a && q.includes(a)) return 1; const A = grams(q), B = grams(a); let n = 0; B.forEach((x) => A.has(x) && n++); return B.size ? +((n / B.size) * 0.9).toFixed(2) : 0 }
const day = () => { const d = new Date(); return String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0') }

// 后端报错是 {"detail": "..."}，取出那句话给人看
export const why = (e) => { try { return JSON.parse(e.message).detail || e.message } catch { return e.message } }
export const CATS = ['使用设置', '故障排查', '选购咨询', '售后政策', '上门安装']

export const list = () => (L.live.on ? L.kbList() : S.kb)

export async function save(e) {
  if (L.live.on) return L.kbSave(e)
  const x = { ...e, cat: e.cat || '未分类', t: e.t.trim(), a: e.a.trim(), src: (e.src || '').trim() || '客服运营补充', asks: e.asks.filter((a) => a.trim()), steps: e.steps.filter((s) => (s.t || '').trim()), up: day() }
  const old = S.kb.find((k) => k.id === e.id)
  if (old) return Object.assign(old, x)
  const n = Math.max(0, ...S.kb.map((k) => +k.id.slice(1) || 0)) + 1
  S.kb.push({ ...x, id: 'k' + n })
  return S.kb[S.kb.length - 1]
}

export async function del(id) {
  if (L.live.on) return L.kbDel(id)
  const i = S.kb.findIndex((k) => k.id === id); if (i >= 0) S.kb.splice(i, 1)
}

// 试一下：这句话能找到哪几条。离线只有说法重合度，没有语义相似度
export async function test(q) {
  if (L.live.on) return L.kbTest(q)
  const cfg = S.cfg
  const rows = S.kb.map((k) => { const lex = Math.max(...[...k.asks, k.t].map((a) => score(q, a))); return { id: k.id, t: k.t, on: k.on, lex, vec: 0, hit: k.on && lex >= cfg.min } }).sort((a, b) => b.lex - a.lex)
  const used = new Set(rows.filter((r) => r.hit).slice(0, cfg.topk).map((r) => r.id))
  return { min: cfg.min, vmin: null, topk: cfg.topk, vector: false, rows: rows.map((r) => ({ ...r, used: used.has(r.id) })) }
}

// 步骤配图：有后端就传上去拿地址，离线就转成内嵌图
export async function pic(file) {
  if (L.live.on) return (await L.upload(file)).url
  return new Promise((ok) => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(file) })
}
