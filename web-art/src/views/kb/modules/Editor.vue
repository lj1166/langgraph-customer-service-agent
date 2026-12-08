<!-- 编辑一条知识：左边填，右边实时看顾客在手机上看到的样子、顾客真问过的原话、改动记录（可退回） -->
<template>
  <ElDrawer :model-value="!!st.edit" size="min(1040px, 96vw)" append-to-body class="kbe" @update:model-value="(v: boolean) => !v && (st.edit = null)">
    <template #header>
      <div v-if="f" class="flex items-center gap-3">
        <ElAvatar :size="44" shape="square" :style="{ color: CAT_ICON[f.cat]?.[1] || '#7c88a6', background: (CAT_ICON[f.cat]?.[1] || '#7c88a6') + '1a' }"><ArtSvgIcon :icon="CAT_ICON[f.cat]?.[0] || 'ri:question-line'" class="text-[22px]" /></ElAvatar>
        <div><h3 class="m-0 text-lg">{{ f.id ? '修改知识' : '新建知识' }}</h3><p class="m-0 mt-0.5 text-[12.5px] text-g-600">{{ f.id ? `编号 ${f.id}${f.up ? ' · ' + f.up + ' 更新' : ''}` : f.src ? `从《${f.src}》拟的稿，看过再保存` : '保存后顾客马上能问到' }}</p></div>
      </div>
    </template>
    <div v-if="f" class="bd">
      <ElForm label-position="top" class="fm">
        <div class="r2">
          <ElFormItem label="分类"><ElSelect v-model="f.cat" filterable allow-create data-act="cat"><ElOption v-for="c in cats" :key="c" :value="c" :label="c"><ArtSvgIcon :icon="CAT_ICON[c]?.[0] || 'ri:folder-line'" :style="{ color: CAT_ICON[c]?.[1], marginRight: '6px' }" />{{ c }}</ElOption></ElSelect></ElFormItem>
          <ElFormItem label="出处"><ElInput v-model="f.src" placeholder="比如：产品手册第 12 页；不填记“客服运营补充”" data-act="src" /></ElFormItem>
        </div>
        <ElFormItem label="标题" required><ElInput v-model="f.t" placeholder="写顾客关心的事，比如：开访客网络" data-act="t" /></ElFormItem>
        <ElFormItem label="答案" required><ElInput v-model="f.a" type="textarea" :autosize="{ minRows: 4, maxRows: 9 }" placeholder="客服会照着这段回答：先结论，再步骤" data-act="a" /><div class="mt-1 text-xs text-g-500">支持 Markdown：**加粗**、- 列表、1. 分步骤；右边「手机预览」看顾客看到的样子</div></ElFormItem>
        <ElFormItem><template #label><span class="flex flex-1 items-center gap-2">顾客常这样问<em class="text-xs font-normal not-italic text-g-500">{{ f.asks.length }} 种 · 打完按回车</em><ElButton class="ml-auto" size="small" type="primary" plain :loading="asking" :disabled="!live.on || !f.t.trim()" data-act="ai-asks" @click="moreAsks"><ArtSvgIcon icon="ri:sparkling-2-line" class="mr-1" />AI 补问法</ElButton></span></template>
          <ElInputTag v-model="f.asks" placeholder="顾客原话里的说法，越多越容易找到" data-act="asks" />
          <div v-if="sug.length" class="mt-2 flex w-full flex-wrap items-center gap-1.5 text-[12.5px]"><span class="text-g-600">AI 想到的，点一下加进去：</span><ElTag v-for="x in sug" :key="x" type="warning" effect="plain" class="cursor-pointer" @click="addAsk(x)">+ {{ x }}</ElTag><ElTag type="info" class="cursor-pointer" @click="sug.forEach(addAsk)">全加</ElTag></div>
        </ElFormItem>
        <ElFormItem label="一步一图（可选）">
          <div class="w-full">
            <ElCard v-for="(s, i) in f.steps" :key="i" shadow="never" class="mb-2" body-class="!p-2.5">
              <div class="sp">
                <ElTag round>{{ i + 1 }}</ElTag>
                <ElInput v-model="s.t" type="textarea" :autosize="{ minRows: 2, maxRows: 4 }" placeholder="这一步怎么做" />
                <div class="pw"><label class="pk" :title="s.img || s.s ? '点一下换图' : '配一张截图'"><img v-if="s.img" :src="s.img" /><div v-else-if="s.s" class="mini"><Shot :s="s.s" :b="s.b" /></div><span v-else><ArtSvgIcon icon="ri:image-add-line" />配图</span><input type="file" accept="image/*" hidden @change="(e: any) => setPic(s, e)" /></label><ElButton v-if="s.img || s.s" class="zm" circle size="small" title="看大图" @click="zoom(i)"><ArtSvgIcon icon="ri:zoom-in-line" /></ElButton></div>
                <div class="flex flex-col gap-1"><ElButton circle size="small" :disabled="!i" title="上移" @click="move(i)"><ArtSvgIcon icon="ri:arrow-up-line" /></ElButton><ElButton circle size="small" title="删掉这一步" @click="f.steps.splice(i, 1)"><ArtSvgIcon icon="ri:close-line" /></ElButton></div>
              </div>
            </ElCard>
            <ElButton text type="primary" data-act="step" @click="f.steps.push({ t: '' })"><ArtSvgIcon icon="ri:add-line" class="mr-1" />加一步</ElButton>
          </div>
        </ElFormItem>
        <ElFormItem label="在用"><ElSwitch v-model="f.on" /><span class="ml-2.5 text-[12.5px] text-g-600">停用后顾客问不到，知识还留着</span></ElFormItem>
      </ElForm>

      <div class="side">
        <ElSegmented v-model="tab" :options="tabs" block />
        <div v-if="tab === '手机预览'" class="pv">
          <div class="ph">
            <div class="pt"><span>智能客服</span></div>
            <div class="pm">
              <div class="me">{{ f.asks[0] || f.t || '顾客的问题' }}</div>
              <div class="ai"><TypeText v-if="f.a.trim()" :text="f.a" /><span v-else class="ph0">答案写在左边，这里马上显示</span>
                <div v-if="f.steps.length" class="pst"><div class="sh"><b>第 1 步 / 共 {{ f.steps.length }} 步</b></div><div class="si"><img v-if="f.steps[0].img" :src="f.steps[0].img" /><div v-else-if="f.steps[0].s" class="mini"><Shot :s="f.steps[0].s" :b="f.steps[0].b" /></div></div><p>{{ f.steps[0].t || '这一步怎么做' }}</p><div class="sbn"><span>好了，下一步</span><span>没解决</span></div></div>
                <small>依据：{{ f.src || '客服运营补充' }}</small></div>
            </div>
          </div>
          <p class="m-0 mt-2.5 text-center text-xs text-g-600">顾客问到这条时，客服照答案回答；配了图的会一步一图地教。</p>
        </div>
        <div v-else-if="tab === '顾客原话'">
          <ElRow :gutter="8">
            <ElCol :span="8"><ElCard shadow="never" body-class="!p-2.5 text-center"><ElStatistic :value="s.use" title="被客服用到" /></ElCard></ElCol>
            <ElCol :span="8"><ElCard shadow="never" body-class="!p-2.5 text-center"><ElStatistic :value="s.use ? Math.round((s.good / s.use) * 100) : 0" :formatter="(v: any) => (s.use ? v + '%' : '—')" title="用了答好" /></ElCard></ElCol>
            <ElCol :span="8"><ElCard shadow="never" body-class="!p-2.5 text-center"><ElStatistic :value="s.un + s.diff" title="点了没解决" :value-style="s.un + s.diff ? { color: 'var(--el-color-danger)' } : undefined" /></ElCard></ElCol>
          </ElRow>
          <div class="my-3 text-[12.5px] text-g-600">顾客最近这样问到它（没在问法里的可以点加）</div>
          <ElTable v-if="s.qs.length" :data="s.qs.map((q: string) => ({ q }))" :show-header="false" size="small">
            <ElTableColumn><template #default="{ row }"><ArtSvgIcon icon="ri:double-quotes-l" class="mr-1 inline text-g-400" />{{ row.q }}</template></ElTableColumn>
            <ElTableColumn width="88" align="right"><template #default="{ row }"><ElLink v-if="!f.asks.includes(row.q)" type="primary" underline="never" @click="addAsk(row.q)">加进问法</ElLink><span v-else class="text-xs text-g-500">已在问法里</span></template></ElTableColumn>
          </ElTable>
          <ElEmpty v-else :image-size="50" :description="f.id ? '还没有顾客问到这条' : '保存以后，顾客问到它就会记在这里'" />
        </div>
        <div v-else>
          <ElTimeline v-if="f.hist?.length">
            <ElTimelineItem v-for="(h, i) in f.hist" :key="h.at + i" :timestamp="h.at" placement="top">
              <div class="flex flex-wrap items-baseline gap-x-2 text-[12.5px]"><span class="text-g-600">改了 {{ changed(h, i).join('、') || '没改内容' }}</span><ElLink class="ml-auto" type="primary" underline="never" data-act="restore" @click="restore(h)">退回到这一版</ElLink></div>
              <div v-if="changed(h, i).includes('答案')" class="df"><del>{{ h.a }}</del><ins>{{ newer(i).a }}</ins></div>
              <div v-if="changed(h, i).includes('标题')" class="df"><del>{{ h.t }}</del><ins>{{ newer(i).t }}</ins></div>
              <div v-if="changed(h, i).includes('问法')" class="flex flex-wrap gap-1.5 pt-1.5"><ElTag v-for="x in diffAsks(h, i)[0]" :key="'+' + x" type="success" size="small" effect="plain">+ {{ x }}</ElTag><ElTag v-for="x in diffAsks(h, i)[1]" :key="'-' + x" type="danger" size="small" effect="plain">- {{ x }}</ElTag></div>
            </ElTimelineItem>
          </ElTimeline>
          <ElEmpty v-else :image-size="50" :description="f.id ? '还没改过。每次保存都会把改之前的样子记下来，改错了可以退回。' : '新建的知识保存以后才有改动记录'" />
        </div>
      </div>
    </div>
    <template #footer>
      <div class="flex items-center justify-end gap-2.5"><span v-if="f?.id" class="mr-auto text-xs text-g-500">退回某一版只是把内容填回左边，点保存才生效</span><ElButton @click="st.edit = null">取消</ElButton><ElButton type="primary" :loading="saving" data-act="save" @click="save"><ArtSvgIcon icon="ri:check-line" class="mr-1" />保存，马上生效</ElButton></div>
    </template>
    <StepViewer v-model:at="vat" :steps="f ? f.steps : []" />
  </ElDrawer>
</template>
<script setup lang="ts">
  import { S, live } from '@/demo/ui.js'
  import * as K from '@/demo/kb.js'
  import * as L from '@/demo/live.js'
  import { ElMessage } from 'element-plus'
  import Shot from '@/views/stage/modules/Shot.vue'
  import StepViewer from '@/views/stage/modules/StepViewer.vue'
  import TypeText from '@/views/stage/modules/TypeText.vue'
  import { st, cats, CAT_ICON, statOf, saveEdit } from './store'
  const emit = defineEmits(['saved'])
  const f = computed(() => st.edit)
  const s = computed(() => statOf(f.value?.id))
  const tab = ref('手机预览'), saving = ref(false), asking = ref(false), sug = ref<string[]>([]), vat = ref<number | null>(null)
  const tabs = computed(() => ['手机预览', `顾客原话 ${s.value.qs.length || ''}`.trim(), `改动记录 ${f.value?.hist?.length || ''}`.trim()].map((x) => ({ label: x, value: x.split(' ')[0] })))
  watch(() => st.edit?.id ?? st.edit, () => { tab.value = '手机预览'; sug.value = [] })

  const addAsk = (x: string) => { if (!f.value.asks.includes(x)) f.value.asks.push(x); sug.value = sug.value.filter((y) => y !== x) }
  async function moreAsks() {
    asking.value = true
    try { sug.value = await L.kbAsks(f.value); if (!sug.value.length) ElMessage.info('没想到新的说法') } catch (e: any) { ElMessage.error(K.why(e)) } finally { asking.value = false }
  }
  async function setPic(s: any, e: any) {
    const file = e.target.files[0]; e.target.value = ''
    if (!file) return
    try { s.img = await K.pic(file); delete s.s; delete s.b } catch (er: any) { ElMessage.error(K.why(er)) }
  }
  const move = (i: number) => { const a = f.value.steps; [a[i - 1], a[i]] = [a[i], a[i - 1]] }
  const zoom = (i: number) => (vat.value = i)

  // 改动记录：hist[i] 是第 i 次改之前的样子，改之后是 hist[i-1]（第 0 次改之后就是现在存着的）
  const NAMES: Record<string, string> = { t: '标题', a: '答案', src: '出处', cat: '分类', asks: '问法', steps: '步骤图', on: '在用' }
  const saved = computed(() => (f.value?.id ? S.kb.find((k: any) => k.id === f.value.id) : null) || f.value)
  const newer = (i: number) => (i ? f.value.hist[i - 1] : saved.value)
  const changed = (h: any, i: number) => Object.keys(NAMES).filter((x) => h[x] !== undefined && JSON.stringify(h[x]) !== JSON.stringify(newer(i)[x])).map((x) => NAMES[x])
  const diffAsks = (h: any, i: number) => { const a = h.asks || [], b = newer(i).asks || []; return [b.filter((x: string) => !a.includes(x)), a.filter((x: string) => !b.includes(x))] }
  function restore(h: any) {
    Object.assign(f.value, JSON.parse(JSON.stringify({ t: h.t, a: h.a, src: h.src, cat: h.cat || f.value.cat, asks: h.asks || [], steps: h.steps || [], on: h.on ?? true })))
    tab.value = '手机预览'; ElMessage.success(`已把 ${h.at} 之前的内容填回左边，看过点保存`)
  }
  async function save() {
    if (!f.value.t.trim() || !f.value.a.trim()) return ElMessage.warning('标题和答案都要填')
    saving.value = true
    try { emit('saved', await saveEdit(f.value)) } catch (e: any) { ElMessage.error('没存上：' + K.why(e)) } finally { saving.value = false }
  }
</script>
<style lang="scss">
  .kbe .el-drawer__body { padding: 0; }
</style>
<style scoped lang="scss">
  .bd { display: grid; grid-template-columns: minmax(0, 1fr) 360px; height: 100%; min-height: 0; }
  .fm { padding: 18px 24px; overflow-y: auto; .r2 { display: grid; grid-template-columns: 180px 1fr; gap: 14px; } :deep(.el-form-item) { margin-bottom: 16px; } :deep(.el-form-item__label) { width: 100%; font-weight: 500; } }
  .sp { display: grid; grid-template-columns: 30px 1fr 104px 26px; gap: 10px; align-items: start; }
  .pw { position: relative; .zm { position: absolute; right: 4px; bottom: 4px; } }
  .pk { display: grid; place-items: center; width: 104px; height: 68px; overflow: hidden; font-size: 12px; color: var(--art-gray-500); cursor: pointer; border: 1px dashed var(--el-border-color); border-radius: 10px; img { width: 100%; height: 100%; object-fit: cover; } span { display: flex; flex-direction: column; gap: 2px; align-items: center; } .mini { width: 232px; place-self: start; pointer-events: none; transform: scale(0.45); transform-origin: 0 0; } }
  .side { display: flex; flex-direction: column; gap: 14px; min-height: 0; padding: 18px 20px; overflow-y: auto; background: var(--el-fill-color-light); border-left: 1px solid var(--el-border-color-lighter); }
  .df { display: flex; flex-direction: column; gap: 4px; padding-top: 6px; font-size: 12.5px; line-height: 1.55; white-space: pre-wrap; del { color: var(--el-color-danger); } ins { color: var(--el-color-success); text-decoration: none; } }
  /* 手机预览：模拟顾客手机，固定浅色 */
  .ph { width: 290px; margin: 0 auto; overflow: hidden; background: #f3f5f9; border: 8px solid #1d2230; border-radius: 34px; box-shadow: 0 20px 40px -24px rgb(20 30 60 / 50%);
    .pt { padding: 12px 0 10px; font-size: 13px; font-weight: 600; color: #1d2230; text-align: center; background: #fff; border-bottom: 1px solid #eceff4; }
    .pm { display: flex; flex-direction: column; gap: 10px; min-height: 380px; padding: 14px 12px; font-size: 13px; color: #1d2230; }
    .me { align-self: flex-end; max-width: 80%; padding: 8px 12px; color: #fff; background: #4f7bf7; border-radius: 14px 14px 4px; }
    .ai { align-self: flex-start; max-width: 92%; padding: 10px 12px; background: #fff; border-radius: 14px 14px 14px 4px; box-shadow: 0 1px 2px rgb(0 0 0 / 5%); small { display: block; margin-top: 6px; font-size: 11px; color: #8a93a8; } .ph0 { color: #a8b0c2; } }
    .pst { padding: 8px; margin-top: 8px; background: #f5f7fb; border-radius: 10px; .sh { font-size: 11.5px; color: #4f7bf7; } .si { height: 110px; margin: 6px 0; overflow: hidden; background: #e8ecf3; border-radius: 8px; img { width: 100%; height: 100%; object-fit: cover; } .mini { width: 232px; pointer-events: none; transform: scale(0.82); transform-origin: 0 0; } } p { margin: 0; font-size: 12px; } .sbn { display: flex; gap: 6px; margin-top: 6px; span { flex: 1; padding: 4px 0; font-size: 11.5px; text-align: center; background: #fff; border: 1px solid #dde3ee; border-radius: 8px; &:first-child { color: #fff; background: #4f7bf7; border-color: #4f7bf7; } } } } }
</style>
