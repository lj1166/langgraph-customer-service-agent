<!-- 原始资料：上传手册、政策，切成一段一段；每段让 AI 照原文拟成一条知识，看过再收进知识库 -->
<template>
  <div v-if="!live.on" class="cd off"><ArtSvgIcon icon="ri:wifi-off-line" /><b>离线演示看不了资料库</b><span>上传文件、切段、AI 拟稿都要连上后端。双击“启动.bat”打开的页面就能用。</span></div>
  <div v-else class="dc">
    <div class="lf">
      <label class="cd up" :class="{ drag, busy: upping }" data-act="upload" @dragover.prevent="drag = true" @dragleave="drag = false" @drop.prevent="onDrop">
        <input type="file" accept=".pdf,.docx,.md,.txt" hidden multiple @change="onPick" />
        <div class="ic"><ArtSvgIcon :icon="upping ? 'ri:loader-4-line' : 'ri:upload-cloud-2-line'" :class="{ spin: upping }" /></div>
        <b>{{ upping ? '正在读文件、切段……' : '拖文件到这里，或点一下选' }}</b>
        <span>PDF、Word（.docx）、Markdown、TXT，20 MB 以内</span>
      </label>
      <div class="cd dl">
        <div class="dh">已上传 {{ st.docs.length }} 份</div>
        <a v-for="d in st.docs" :key="d.id" class="di" :class="{ on: sel?.id === d.id }" :data-doc="d.id" @click="selId = d.id">
          <span class="fi" :style="{ background: kind(d.name)[1] }">{{ kind(d.name)[0] }}</span>
          <div><b>{{ d.name }}</b><small>{{ d.chunks.length }} 段 · {{ d.at.slice(5) }}</small><div class="pg"><i :style="{ width: (done(d) / Math.max(1, d.chunks.length)) * 100 + '%' }"></i></div></div>
          <em>{{ done(d) }}/{{ d.chunks.length }}</em>
        </a>
        <div v-if="!st.docs.length" class="emp">还没有资料</div>
      </div>
    </div>

    <div v-if="sel" class="rt">
      <div class="cd sr">
        <div class="sb"><ArtSvgIcon icon="ri:search-eye-line" /><b>按意思搜资料</b><span>顾客的话转成向量，去向量数据库里找最贴的段落，不用字面一样</span></div>
        <div class="si"><ElInput v-model="sq" size="large" clearable placeholder="比如：买了半个月坏了还能换吗" data-act="vsearch" @keyup.enter="search" @clear="hits = null" /><ElButton type="primary" size="large" :loading="searching" data-act="vsearch-go" @click="search">搜</ElButton></div>
        <div v-if="hits" class="hs">
          <div v-if="!hits.length" class="emp">没搜到</div>
          <a v-for="h in hits" :key="h.did + h.i" class="hi" :data-hit="h.did + ':' + h.i" @click="jump(h)">
            <div class="sc"><b>{{ (h.score * 100).toFixed(0) }}</b><i><u :style="{ width: Math.max(0, h.score) * 100 + '%' }" /></i></div>
            <div class="hx"><div><b>{{ h.t }}</b><small>{{ h.doc }} · {{ h.cite }}</small><em v-if="h.kid" class="ok">已收录</em><em v-else>待收录</em></div><p>{{ h.text.split('\n').slice(1).join(' ') }}</p></div>
          </a>
        </div>
      </div>
      <div class="cd hd">
        <div class="t"><span class="fi big" :style="{ background: kind(sel.name)[1] }">{{ kind(sel.name)[0] }}</span>
          <div><h3>{{ sel.name }}</h3><p>{{ sel.at }} 上传 · {{ (sel.bytes / 1024).toFixed(1) }} KB · {{ sel.chars }} 字 · 切成 {{ sel.chunks.length }} 段 · <span class="vq"><ArtSvgIcon icon="ri:database-2-line" />{{ inVec(sel) }}/{{ sel.chunks.length }} 段已存进向量库</span></p></div>
          <ElPopconfirm :title="`删掉《${sel.name}》？已经收进知识库的知识不受影响`" confirm-button-text="删除" cancel-button-text="不删" width="260" @confirm="del"><template #reference><ElButton text type="danger"><ArtSvgIcon icon="ri:delete-bin-line" class="mr-1" />删除资料</ElButton></template></ElPopconfirm>
        </div>
        <ElTabs v-model="tab" class="dt"><ElTabPane label="段落" name="ck" /><ElTabPane label="原文预览" name="pv" /><ElTabPane label="监控" name="mo" /></ElTabs>
        <template v-if="tab === 'ck'">
        <div class="ctl">
          <div class="g"><span>切法</span><ElSegmented v-model="by" :options="[{ label: '按标题', value: 'title' }, { label: '按段落', value: 'para' }]" /></div>
          <div class="g sl"><span>每段最多</span><ElSlider v-model="size" :min="100" :max="800" :step="50" :show-tooltip="false" /><b>{{ size }} 字</b></div>
          <ElButton :disabled="by === sel.by && size === sel.size" :loading="splitting" data-act="split" @click="resplit"><ArtSvgIcon icon="ri:scissors-cut-line" class="mr-1" />重新切</ElButton>
        </div>
        <div class="sum">
          <div class="pr"><div><i class="a" :style="{ width: (done(sel) / Math.max(1, sel.chunks.length)) * 100 + '%' }"></i></div><span><b>{{ done(sel) }}</b> 段已收进知识库，<b>{{ sel.chunks.length - done(sel) }}</b> 段待收录</span></div>
          <ElPopconfirm v-if="sel.chunks.length > done(sel)" :title="`AI 会照原文把 ${sel.chunks.length - done(sel)} 段拟成知识，直接收进知识库（收完可以再改）`" confirm-button-text="收录" cancel-button-text="先不" width="300" @confirm="all"><template #reference><ElButton type="primary" :loading="bulk > 0" data-act="all"><ArtSvgIcon icon="ri:sparkling-2-line" class="mr-1" />{{ bulk ? `正在拟第 ${bulk} 段……` : '待收录的全部拟成知识' }}</ElButton></template></ElPopconfirm>
        </div>
        <p class="hn"><ArtSvgIcon icon="ri:information-line" />待收录的段落客服还用不上；顾客问到时会收成需求卡，AI 只从这些段落里找依据拟稿，找不到就不编。</p>
        </template>
      </div>

      <DocPreview v-if="tab === 'pv'" :id="sel.id" />
      <DocMonitor v-else-if="tab === 'mo'" :id="sel.id" />
      <TransitionGroup v-else name="fd" tag="div" class="ck">
        <div v-for="c in sel.chunks" :key="sel.id + c.i + c.t" :id="'ck-' + sel.id + '-' + c.i" class="cd cu" :class="{ ok: c.kid, fl: flash === sel.id + ':' + c.i }" :data-chunk="c.i">
          <div class="ch"><span class="no">{{ c.i + 1 }}</span><div class="nm"><b>{{ c.t }}</b><small>{{ c.cite }} · {{ c.x.length }} 字</small></div>
            </div>
          <p :class="{ open: openI.has(c.i) }" @click="toggle(c.i)">{{ c.x }}</p>
          <div class="cf"><span class="vb" :class="{ no: !c.vec }" :title="c.vec ? '这一段的向量已经存进向量数据库，能按意思搜到' : '向量还没存进去（向量库没连上或没配模型）'"><ArtSvgIcon :icon="c.vec ? 'ri:database-2-line' : 'ri:database-line'" />{{ c.vec ? '已入向量库' : '未入向量库' }}</span><a v-if="c.kid" class="st ok" @click="openKb(c.kid)"><ArtSvgIcon icon="ri:checkbox-circle-fill" />已收录《{{ title(c.kid) }}》</a>
            <ElButton v-else size="small" type="primary" plain :loading="drafting === c.i" data-act="draft" @click="draft(c)"><ArtSvgIcon icon="ri:sparkling-2-line" class="mr-1" />拟成知识</ElButton></div>
        </div>
      </TransitionGroup>
    </div>
    <div v-else class="cd emp big">先在左边上传一份手册</div>
  </div>
</template>
<script setup lang="ts">
  import { S, live } from '@/demo/ui.js'
  import * as L from '@/demo/live.js'
  import * as K from '@/demo/kb.js'
  import { ElMessage } from 'element-plus'
  import { st, loadDocs, loadVec, openEdit } from './store'
  import DocPreview from './DocPreview.vue'
  import DocMonitor from './DocMonitor.vue'
  const selId = ref(''), drag = ref(false), upping = ref(false), splitting = ref(false), drafting = ref(-1), bulk = ref(0)
  const by = ref('title'), size = ref(300), openI = reactive(new Set<number>())
  const tab = ref('ck')
  const sq = ref(''), hits = ref<any[] | null>(null), searching = ref(false), flash = ref('')
  const inVec = (d: any) => d.chunks.filter((c: any) => c.vec).length
  async function search() {
    if (!sq.value.trim()) return
    searching.value = true
    try { hits.value = await L.docSearch(sq.value.trim(), 6) } catch (e: any) { ElMessage.error(K.why(e)) } finally { searching.value = false }
  }
  function jump(h: any) {
    tab.value = 'ck'; selId.value = h.did; flash.value = h.did + ':' + h.i
    nextTick(() => { openI.add(h.i); document.getElementById(`ck-${h.did}-${h.i}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }) })
    setTimeout(() => (flash.value = ''), 2600)
  }
  const sel = computed(() => st.docs.find((d) => d.id === selId.value) || st.docs[0])
  watch(sel, (d) => { if (d) { by.value = d.by; size.value = d.size } openI.clear() }, { immediate: true })
  const done = (d: any) => d.chunks.filter((c: any) => c.kid).length
  const title = (id: string) => S.kb.find((k: any) => k.id === id)?.t || id
  const kind = (n: string) => { const e = n.split('.').pop()!.toLowerCase(); return e === 'pdf' ? ['PDF', '#e5483b'] : e === 'docx' ? ['DOC', '#2f6fe4'] : e === 'md' ? ['MD', '#2b2f3a'] : ['TXT', '#7c88a6'] }
  const toggle = (i: number) => (openI.has(i) ? openI.delete(i) : openI.add(i))
  const openKb = (id: string) => { const k = S.kb.find((x: any) => x.id === id); if (k) openEdit(k) }

  async function up(files: File[]) {
    if (!files.length) return
    upping.value = true
    for (const f of files) {
      try { const d = await L.docAdd(f); st.docs.unshift(d); selId.value = d.id; ElMessage.success(`《${f.name}》切成了 ${d.chunks.length} 段，${inVec(d)} 段已存进向量库`) } catch (e: any) { ElMessage.error(`《${f.name}》没传上：${K.why(e)}`) }
    }
    upping.value = false
    loadVec()
  }
  const onPick = (e: any) => { const fs = [...e.target.files] as File[]; e.target.value = ''; up(fs) }
  const onDrop = (e: DragEvent) => { drag.value = false; up([...(e.dataTransfer?.files || [])]) }
  async function resplit() {
    splitting.value = true
    try { const d = await L.docSplit(sel.value.id, by.value, size.value); Object.assign(sel.value, d); ElMessage.success(`重新切好了，${d.chunks.length} 段，向量库已同步`); loadVec() } catch (e: any) { ElMessage.error(K.why(e)) } finally { splitting.value = false }
  }
  async function del() {
    try { await L.docDel(sel.value.id); st.docs = st.docs.filter((d) => d.id !== sel.value.id); selId.value = ''; loadVec() } catch (e: any) { ElMessage.error(K.why(e)) }
  }
  async function draft(c: any) {
    drafting.value = c.i
    try { const d = await L.docDraft(sel.value.id, c.i); openEdit(null, '', d); if (!d.ai) ElMessage.info('没配模型，先把原文填进去了，改一改再保存') } catch (e: any) { ElMessage.error(K.why(e)) } finally { drafting.value = -1 }
  }
  async function all() {
    const d = sel.value, todo = d.chunks.filter((c: any) => !c.kid)
    let n = 0
    for (const c of todo) {
      bulk.value = c.i + 1
      try { const x = await L.docDraft(d.id, c.i); await K.save(x); n++ } catch (e: any) { ElMessage.error(`第 ${c.i + 1} 段没收上：${K.why(e)}`) }
    }
    bulk.value = 0
    await loadDocs()
    ElMessage.success(`收好了 ${n} 段，顾客现在就能问到`)
  }
</script>
<style scoped lang="scss">
  .cd { min-width: 0; padding: 16px 18px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 18px; }
  .off { display: flex; flex-direction: column; gap: 6px; align-items: center; padding: 60px 0; color: var(--art-gray-600); svg { font-size: 34px; color: var(--art-gray-400); } b { font-size: 15px; color: var(--art-gray-800); } span { font-size: 13px; } }
  .dc { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 16px; align-items: start; }
  .lf { position: sticky; top: 12px; display: flex; flex-direction: column; gap: 12px; }
  .up { display: flex; flex-direction: column; gap: 4px; align-items: center; padding: 22px 12px; text-align: center; cursor: pointer; border: 2px dashed var(--art-gray-300); transition: 0.2s;
    .ic { display: grid; place-items: center; width: 48px; height: 48px; margin-bottom: 6px; font-size: 24px; color: var(--theme-color); background: color-mix(in srgb, var(--theme-color) 10%, transparent); border-radius: 50%; }
    b { font-size: 14px; color: var(--art-gray-900); } span { font-size: 12px; color: var(--art-gray-500); }
    &:hover, &.drag { background: color-mix(in srgb, var(--theme-color) 5%, var(--default-box-color)); border-color: var(--theme-color); } &.busy { pointer-events: none; } }
  .spin { animation: sp 1s linear infinite; } @keyframes sp { to { transform: rotate(360deg); } }
  .dl { padding: 10px; .dh { padding: 4px 8px 8px; font-size: 12px; color: var(--art-gray-500); } }
  .di { display: flex; gap: 10px; align-items: center; padding: 9px 8px; cursor: pointer; border-radius: 12px; &:hover { background: var(--art-gray-100); } &.on { background: color-mix(in srgb, var(--theme-color) 9%, transparent); }
    > div { flex: 1; min-width: 0; b { display: block; overflow: hidden; font-size: 13px; font-weight: 500; color: var(--art-gray-900); text-overflow: ellipsis; white-space: nowrap; } small { font-size: 11.5px; color: var(--art-gray-500); } }
    em { font-size: 12px; font-style: normal; color: var(--art-gray-600); } }
  .pg { height: 4px; margin-top: 4px; background: var(--art-gray-200); border-radius: 2px; i { display: block; height: 100%; background: #23b47e; border-radius: 2px; } }
  .fi { display: grid; flex-shrink: 0; place-items: center; width: 34px; height: 40px; font-size: 10px; font-weight: 700; color: #fff; letter-spacing: 0.5px; border-radius: 6px 12px 6px 6px; &.big { width: 46px; height: 54px; font-size: 12px; } }
  .rt { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
  .hd { .t { display: flex; gap: 14px; align-items: center; > div { flex: 1; min-width: 0; } h3 { margin: 0; font-size: 18px; color: var(--art-gray-900); } p { margin: 3px 0 0; font-size: 12.5px; color: var(--art-gray-600); } }
    .ctl { display: flex; flex-wrap: wrap; gap: 12px 24px; align-items: center; padding: 12px 14px; margin-top: 14px; background: var(--art-gray-100); border-radius: 14px; .g { display: flex; gap: 10px; align-items: center; font-size: 13px; color: var(--art-gray-700); } .sl { flex: 1; min-width: 260px; .el-slider { flex: 1; } b { width: 52px; font-weight: 500; color: var(--art-gray-900); } } }
    .sum { display: flex; gap: 16px; align-items: center; margin-top: 14px; .pr { flex: 1; > div { height: 10px; overflow: hidden; background: #fff0e2; border-radius: 5px; i { display: block; height: 100%; background: linear-gradient(90deg, #36c98f, #23b47e); border-radius: 5px; transition: width 0.6s; } } span { display: block; margin-top: 6px; font-size: 12.5px; color: var(--art-gray-700); b { color: var(--art-gray-900); } } } }
    .hn { display: flex; gap: 6px; align-items: flex-start; margin: 12px 0 0; font-size: 12px; line-height: 1.6; color: var(--art-gray-600); svg { flex-shrink: 0; margin-top: 3px; } } }
  .ck { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 12px; }
  .cu { padding: 14px 16px; border-left: 4px solid #f0a23c; &.ok { border-left-color: #23b47e; }
    .ch { display: flex; gap: 10px; align-items: center; .no { display: grid; place-items: center; min-width: 22px; height: 22px; font-size: 11.5px; color: var(--art-gray-700); background: var(--art-gray-100); border-radius: 7px; } .nm { flex: 1; min-width: 0; b { display: block; font-size: 14px; color: var(--art-gray-900); } small { font-size: 11.5px; color: var(--art-gray-500); } }
      .st { display: inline-flex; gap: 4px; align-items: center; font-size: 12px; cursor: pointer; &.ok { color: #128a5a; } &:hover { text-decoration: underline; } } }
    .cf { display: flex; justify-content: flex-end; margin-top: 10px; .st { display: inline-flex; gap: 4px; align-items: center; font-size: 12.5px; color: #128a5a; cursor: pointer; &:hover { text-decoration: underline; } } }
    p { display: -webkit-box; margin: 10px 0 0; overflow: hidden; font-size: 13px; line-height: 1.65; color: var(--art-gray-700); white-space: pre-wrap; cursor: pointer; -webkit-line-clamp: 4; -webkit-box-orient: vertical; &.open { display: block; } } }
  .sr { .sb { display: flex; gap: 8px; align-items: baseline; svg { align-self: center; font-size: 18px; color: var(--theme-color); } b { font-size: 15px; color: var(--art-gray-900); } span { font-size: 12px; color: var(--art-gray-500); } }
    .si { display: flex; gap: 10px; margin-top: 10px; }
    .hs { display: flex; flex-direction: column; gap: 6px; margin-top: 12px; }
    .hi { display: flex; gap: 14px; align-items: flex-start; padding: 10px 12px; cursor: pointer; background: var(--art-gray-100); border-radius: 12px; transition: 0.15s; &:hover { background: color-mix(in srgb, var(--theme-color) 8%, var(--art-gray-100)); }
      .sc { flex-shrink: 0; width: 64px; b { font-size: 18px; color: var(--art-gray-900); } i { display: block; height: 5px; margin-top: 4px; background: var(--art-gray-200); border-radius: 3px; u { display: block; height: 100%; background: var(--theme-color); border-radius: 3px; } } }
      .hx { flex: 1; min-width: 0; > div { display: flex; gap: 8px; align-items: baseline; b { font-size: 13.5px; color: var(--art-gray-900); } small { font-size: 11.5px; color: var(--art-gray-500); } em { padding: 0 7px; margin-left: auto; font-size: 11px; font-style: normal; color: #9a4b12; background: #fff0e2; border-radius: 8px; &.ok { color: #128a5a; background: #e3f6ee; } } }
        p { margin: 3px 0 0; overflow: hidden; font-size: 12.5px; color: var(--art-gray-600); text-overflow: ellipsis; white-space: nowrap; } } } }
  .vq { display: inline-flex; gap: 3px; align-items: center; color: #3c62d8; }
  .cu.fl { box-shadow: 0 0 0 3px color-mix(in srgb, var(--theme-color) 45%, transparent); transition: box-shadow 0.3s; }
  .cu .cf { align-items: center; .vb { display: inline-flex; gap: 4px; align-items: center; margin-right: auto; font-size: 11.5px; color: #3c62d8; &.no { color: var(--art-gray-500); } } }
  .emp { padding: 30px 0; font-size: 13px; color: var(--art-gray-500); text-align: center; &.big { padding: 80px 0; } }
  .fd-enter-active { transition: 0.4s; } .fd-enter-from { opacity: 0; transform: translateY(-8px); }
</style>
