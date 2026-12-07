// 知识库三个分页共用的东西：使用数据、资料库、编辑抽屉开着哪条
import { S, live } from '@/demo/ui.js'
import * as L from '@/demo/live.js'
import * as K from '@/demo/kb.js'
import { ElMessage } from 'element-plus'

// 早先离线数据没有分类，按初始分好的补
const CAT0: Record<string, string> = { k1: '使用设置', k2: '故障排查', k9: '故障排查', k3: '故障排查', k4: '售后政策', k5: '选购咨询', k6: '上门安装', k8: '选购咨询', k7: '使用设置' }
export const catOf = (k: any) => k.cat || CAT0[k.id] || '未分类'
export const CAT_ICON: Record<string, [string, string]> = {
  使用设置: ['ri:settings-3-line', '#4f7bf7'], 故障排查: ['ri:tools-line', '#e8603c'], 选购咨询: ['ri:shopping-bag-3-line', '#0c9f8a'],
  售后政策: ['ri:shield-check-line', '#8a5cf6'], 上门安装: ['ri:home-gear-line', '#d48a06'], 未分类: ['ri:question-line', '#7c88a6']
}
export const cats = computed(() => [...K.CATS, ...new Set(S.kb.map(catOf).filter((c: string) => !K.CATS.includes(c)))])

export const st = reactive<{ stats: Record<string, any>; docs: any[]; edit: any; fresh: string; vec: any }>({ stats: {}, docs: [], edit: null, fresh: '', vec: null })

export async function loadStats() { if (live.on) try { st.stats = await L.kbStats() } catch {} }
export async function loadDocs() { if (live.on) try { st.docs = await L.docList() } catch {} ; loadVec() }
export async function loadVec() { if (live.on) try { st.vec = await L.vecInfo() } catch {} }
export const statOf = (id: string) => st.stats[id] || { use: 0, good: 0, un: 0, diff: 0, last: '', qs: [], days: [0, 0, 0, 0, 0, 0, 0] }

const blank = () => ({ id: '', t: '', a: '', src: '', cat: '使用设置', asks: [] as string[], steps: [] as any[], on: true, hist: [] })
// 打开编辑抽屉：k 是已有的一条；没有就新建（可带一句顾客原话当第一种问法，或带 AI 从资料拟好的稿）
export function openEdit(k?: any, ask?: string, draft?: any) {
  st.edit = k ? JSON.parse(JSON.stringify({ ...blank(), ...k, cat: catOf(k) })) : { ...blank(), ...(draft || {}), asks: draft ? draft.asks : ask ? [ask] : [] }
}
export async function saveEdit(f: any) {
  const r: any = await K.save(f)
  st.edit = null; st.fresh = r.id; setTimeout(() => (st.fresh = ''), 2400)
  ElMessage.success(f.id ? '改好了，顾客下一句就按新的答' : '加好了，顾客现在就能问到')
  loadDocs(); setTimeout(loadVec, 2500)   // 向量库在后台重算这一条，稍后再取一次状态
  return r
}
export const pendingChunks = computed(() => st.docs.reduce((n, d) => n + d.chunks.filter((c: any) => !c.kid).length, 0))
export const allChunks = computed(() => st.docs.reduce((n, d) => n + d.chunks.length, 0))
