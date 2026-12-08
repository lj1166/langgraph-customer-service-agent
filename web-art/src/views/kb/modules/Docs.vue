<!-- 原始资料：上传手册、政策，切成一段一段；每段让 AI 照原文拟成一条知识，看过再收进知识库 -->
<template>
  <ElCard v-if="!live.on" shadow="never" class="off"><ElEmpty description="离线演示看不了资料库：上传文件、切段、AI 拟稿都要连上后端。双击“启动.bat”打开的页面就能用。"><template #image><ArtSvgIcon icon="ri:wifi-off-line" class="text-5xl text-g-400" /></template></ElEmpty></ElCard>
  <div v-else class="dc">
    <div class="lf">
      <ElUpload ref="upRef" drag multiple :auto-upload="false" :show-file-list="false" accept=".pdf,.docx,.md,.txt" :disabled="upping" data-act="upload" :on-change="onChange">
        <ArtSvgIcon :icon="upping ? 'ri:loader-4-line' : 'ri:upload-cloud-2-line'" class="text-4xl text-[var(--theme-color)]" :class="{ spin: upping }" />
        <div class="el-upload__text">{{ upping ? '正在读文件、切段……' : '拖文件到这里，或点一下选' }}</div>
        <template #tip><div class="el-upload__tip">PDF、Word（.docx）、Markdown、TXT，20 MB 以内</div></template>
      </ElUpload>
      <ElCard shadow="never" header-class="!py-2" body-class="!p-0">
        <template #header><span class="text-xs text-g-500">已上传 {{ st.docs.length }} 份</span></template>
        <ElTable :data="st.docs" :show-header="false" row-key="id" highlight-current-row :current-row-key="sel?.id" @row-click="(r: any) => (selId = r.id)">
          <template #empty><ElEmpty :image-size="40" description="还没有资料" /></template>
          <ElTableColumn>
            <template #default="{ row: d }">
              <div class="flex items-center gap-2" :data-doc="d.id">
                <ElTag size="small" effect="dark" :color="kind(d.name)[1]" class="shrink-0 !border-0">{{ kind(d.name)[0] }}</ElTag>
                <div class="min-w-0 flex-1"><b class="block truncate text-[13px] font-medium">{{ d.name }}</b><small class="text-[11.5px] text-g-500">{{ d.chunks.length }} 段 · {{ d.at.slice(5) }}</small>
                  <ElProgress :percentage="Math.round((done(d) / Math.max(1, d.chunks.length)) * 100)" :stroke-width="4" status="success" :show-text="false" /></div>
                <em class="text-xs not-italic text-g-600">{{ done(d) }}/{{ d.chunks.length }}</em>
              </div>
            </template>
          </ElTableColumn>
        </ElTable>
      </ElCard>
    </div>

    <div v-if="sel" class="rt">
      <ElCard shadow="never">
        <template #header><div class="flex items-center gap-2"><ArtSvgIcon icon="ri:search-eye-line" class="text-lg text-[var(--theme-color)]" /><b>按意思搜资料</b><span class="text-xs text-g-500">顾客的话转成向量，去向量数据库里找最贴的段落，不用字面一样</span></div></template>
        <div class="flex gap-2"><ElInput v-model="sq" size="large" clearable placeholder="比如：买了半个月坏了还能换吗" data-act="vsearch" @keyup.enter="search" @clear="hits = null" /><ElButton type="primary" size="large" :loading="searching" data-act="vsearch-go" @click="search">搜</ElButton></div>
        <template v-if="hits">
          <ElEmpty v-if="!hits.length" :image-size="40" description="没搜到" />
          <ElTable v-else :data="hits" :show-header="false" class="mt-3" @row-click="jump">
            <ElTableColumn width="130"><template #default="{ row: h }"><div :data-hit="h.did + ':' + h.i"><b class="text-lg">{{ (h.score * 100).toFixed(0) }}</b><ElProgress :percentage="Math.min(100, Math.max(0, h.score) * 100)" :stroke-width="5" :show-text="false" /></div></template></ElTableColumn>
            <ElTableColumn min-width="240"><template #default="{ row: h }"><div class="flex items-baseline gap-2"><b class="text-[13.5px]">{{ h.t }}</b><small class="text-[11.5px] text-g-500">{{ h.doc }} · {{ h.cite }}</small></div><div class="truncate text-xs text-g-600">{{ h.text.split('\n').slice(1).join(' ') }}</div></template></ElTableColumn>
            <ElTableColumn width="80"><template #default="{ row: h }"><ElTag size="small" :type="h.kid ? 'success' : 'warning'">{{ h.kid ? '已收录' : '待收录' }}</ElTag></template></ElTableColumn>
          </ElTable>
        </template>
      </ElCard>
      <ElCard shadow="never">
        <ElDescriptions :column="3" size="small" border>
          <template #title><ElTag effect="dark" :color="kind(sel.name)[1]" class="mr-2 !border-0">{{ kind(sel.name)[0] }}</ElTag>{{ sel.name }}</template>
          <template #extra><ElPopconfirm :title="`删掉《${sel.name}》？已经收进知识库的知识不受影响`" confirm-button-text="删除" cancel-button-text="不删" width="260" @confirm="del"><template #reference><ElButton text type="danger"><ArtSvgIcon icon="ri:delete-bin-line" class="mr-1" />删除资料</ElButton></template></ElPopconfirm></template>
          <ElDescriptionsItem label="上传时间">{{ sel.at }}</ElDescriptionsItem>
          <ElDescriptionsItem label="大小">{{ (sel.bytes / 1024).toFixed(1) }} KB · {{ sel.chars }} 字</ElDescriptionsItem>
          <ElDescriptionsItem label="切成">{{ sel.chunks.length }} 段</ElDescriptionsItem>
          <ElDescriptionsItem label="向量库"><ElTag size="small" :type="inVec(sel) === sel.chunks.length ? 'success' : 'warning'"><ArtSvgIcon icon="ri:database-2-line" class="mr-1 inline" />{{ inVec(sel) }}/{{ sel.chunks.length }} 段已存进向量库</ElTag></ElDescriptionsItem>
        </ElDescriptions>
        <ElTabs v-model="tab" class="mt-2"><ElTabPane label="段落" name="ck" /><ElTabPane label="原文预览" name="pv" /><ElTabPane label="监控" name="mo" /></ElTabs>
        <template v-if="tab === 'ck'">
          <div class="flex flex-wrap items-center gap-x-6 gap-y-3">
            <div class="flex items-center gap-2 text-[13px]"><span>切法</span><ElSegmented v-model="by" :options="[{ label: '按标题', value: 'title' }, { label: '按段落', value: 'para' }]" /></div>
            <div class="flex min-w-[260px] flex-1 items-center gap-2 text-[13px]"><span class="shrink-0">每段最多</span><ElSlider v-model="size" :min="100" :max="800" :step="50" :show-tooltip="false" /><b class="w-14 shrink-0 font-medium">{{ size }} 字</b></div>
            <ElButton :disabled="by === sel.by && size === sel.size" :loading="splitting" data-act="split" @click="resplit"><ArtSvgIcon icon="ri:scissors-cut-line" class="mr-1" />重新切</ElButton>
          </div>
          <div class="mt-4 flex items-center gap-4">
            <div class="flex-1"><ElProgress :percentage="Math.round((done(sel) / Math.max(1, sel.chunks.length)) * 100)" :stroke-width="10" status="success" :format="() => `${done(sel)}/${sel.chunks.length}`" /><span class="text-[12.5px] text-g-700"><b>{{ done(sel) }}</b> 段已收进知识库，<b>{{ sel.chunks.length - done(sel) }}</b> 段待收录</span></div>
            <ElPopconfirm v-if="sel.chunks.length > done(sel)" :title="`AI 会照原文把 ${sel.chunks.length - done(sel)} 段拟成知识，直接收进知识库（收完可以再改）`" confirm-button-text="收录" cancel-button-text="先不" width="300" @confirm="all"><template #reference><ElButton type="primary" :loading="bulk > 0" data-act="all"><ArtSvgIcon icon="ri:sparkling-2-line" class="mr-1" />{{ bulk ? `正在拟第 ${bulk} 段……` : '待收录的全部拟成知识' }}</ElButton></template></ElPopconfirm>
          </div>
          <ElAlert type="info" :closable="false" show-icon class="mt-3" title="待收录的段落客服还用不上；顾客问到时会收成需求卡，AI 只从这些段落里找依据拟稿，找不到就不编。" />
        </template>
      </ElCard>

      <DocPreview v-if="tab === 'pv'" :id="sel.id" />
      <DocMonitor v-else-if="tab === 'mo'" :id="sel.id" />
      <TransitionGroup v-else name="fd" tag="div" class="ck">
        <ElCard v-for="c in sel.chunks" :key="sel.id + c.i + c.t" :id="'ck-' + sel.id + '-' + c.i" shadow="never" class="cu" :class="{ fl: flash === sel.id + ':' + c.i }" :data-chunk="c.i">
          <div class="flex items-center gap-2"><ElTag size="small" type="info" round>{{ c.i + 1 }}</ElTag><div class="min-w-0 flex-1"><b class="block text-sm">{{ c.t }}</b><small class="text-[11.5px] text-g-500">{{ c.cite }} · {{ c.x.length }} 字</small></div></div>
          <p :class="{ open: openI.has(c.i) }" @click="toggle(c.i)">{{ c.x }}</p>
          <div class="mt-2.5 flex items-center gap-2"><ElTag size="small" :type="c.vec ? 'primary' : 'info'" effect="plain" class="mr-auto" :title="c.vec ? '这一段的向量已经存进向量数据库，能按意思搜到' : '向量还没存进去（向量库没连上或没配模型）'"><ArtSvgIcon :icon="c.vec ? 'ri:database-2-line' : 'ri:database-line'" class="mr-1 inline" />{{ c.vec ? '已入向量库' : '未入向量库' }}</ElTag><ElLink v-if="c.kid" type="success" underline="never" @click="openKb(c.kid)"><ArtSvgIcon icon="ri:checkbox-circle-fill" class="mr-1" />已收录《{{ title(c.kid) }}》</ElLink>
            <ElButton v-else size="small" type="primary" plain :loading="drafting === c.i" data-act="draft" @click="draft(c)"><ArtSvgIcon icon="ri:sparkling-2-line" class="mr-1" />拟成知识</ElButton></div>
        </ElCard>
      </TransitionGroup>
    </div>
    <ElCard v-else shadow="never"><ElEmpty description="先在左边上传一份手册" /></ElCard>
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
  const selId = ref(''), upping = ref(false), splitting = ref(false), drafting = ref(-1), bulk = ref(0)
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
  const upRef = ref<any>(null), buf: File[] = []
  const onChange = (f: any) => { buf.push(f.raw); if (buf.length === 1) nextTick(() => { upRef.value?.clearFiles(); up(buf.splice(0)) }) }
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
  .dc { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 16px; align-items: start; }
  .lf { position: sticky; top: 12px; display: flex; flex-direction: column; gap: 12px; }
  .spin { animation: sp 1s linear infinite; } @keyframes sp { to { transform: rotate(360deg); } }
  .rt { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
  .ck { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 12px; }
  .cu { &.fl { border-color: var(--theme-color); box-shadow: 0 0 0 3px color-mix(in srgb, var(--theme-color) 45%, transparent); }
    p { display: -webkit-box; margin: 10px 0 0; overflow: hidden; font-size: 13px; line-height: 1.65; white-space: pre-wrap; cursor: pointer; -webkit-line-clamp: 4; -webkit-box-orient: vertical; &.open { display: block; } } }
  .fd-enter-active { transition: 0.4s; } .fd-enter-from { opacity: 0; transform: translateY(-8px); }
</style>
