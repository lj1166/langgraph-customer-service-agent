<!-- 编辑一条知识：左边填，右边实时看顾客在手机上看到的样子、顾客真问过的原话、改动记录（可退回） -->
<template>
  <ElDrawer :model-value="!!st.edit" size="min(1040px, 96vw)" append-to-body class="kbe" :with-header="false" @update:model-value="(v: boolean) => !v && (st.edit = null)">
    <div v-if="f" class="ed">
      <div class="eh">
        <div class="ci" :style="{ color: CAT_ICON[f.cat]?.[1] || '#7c88a6', background: (CAT_ICON[f.cat]?.[1] || '#7c88a6') + '1a' }"><ArtSvgIcon :icon="CAT_ICON[f.cat]?.[0] || 'ri:question-line'" /></div>
        <div><h3>{{ f.id ? '修改知识' : '新建知识' }}</h3><p>{{ f.id ? `编号 ${f.id}${f.up ? ' · ' + f.up + ' 更新' : ''}` : f.src ? `从《${f.src}》拟的稿，看过再保存` : '保存后顾客马上能问到' }}</p></div>
        <button class="x" @click="st.edit = null"><ArtSvgIcon icon="ri:close-line" /></button>
      </div>
      <div class="bd">
        <ElForm label-position="top" class="fm">
          <div class="r2">
            <ElFormItem label="分类"><ElSelect v-model="f.cat" filterable allow-create data-act="cat"><ElOption v-for="c in cats" :key="c" :value="c" :label="c"><ArtSvgIcon :icon="CAT_ICON[c]?.[0] || 'ri:folder-line'" :style="{ color: CAT_ICON[c]?.[1], marginRight: '6px' }" />{{ c }}</ElOption></ElSelect></ElFormItem>
            <ElFormItem label="出处"><ElInput v-model="f.src" placeholder="比如：产品手册第 12 页；不填记“客服运营补充”" data-act="src" /></ElFormItem>
          </div>
          <ElFormItem label="标题" required><ElInput v-model="f.t" placeholder="写顾客关心的事，比如：开访客网络" data-act="t" /></ElFormItem>
          <ElFormItem label="答案" required><ElInput v-model="f.a" type="textarea" :autosize="{ minRows: 4, maxRows: 9 }" placeholder="客服会照着这段回答：先结论，再步骤" data-act="a" /><div class="mdh">支持 Markdown：**加粗**、- 列表、1. 分步骤；右边「手机预览」看顾客看到的样子</div></ElFormItem>
          <ElFormItem><template #label><span class="lb">顾客常这样问<em>{{ f.asks.length }} 种 · 打完按回车</em><ElButton class="ai" size="small" :loading="asking" :disabled="!live.on || !f.t.trim()" data-act="ai-asks" @click="moreAsks"><ArtSvgIcon icon="ri:sparkling-2-line" class="mr-1" />AI 补问法</ElButton></span></template>
            <ElInputTag v-model="f.asks" placeholder="顾客原话里的说法，越多越容易找到" data-act="asks" />
            <div v-if="sug.length" class="sg"><span>AI 想到的，点一下加进去：</span><a v-for="x in sug" :key="x" @click="addAsk(x)"><ArtSvgIcon icon="ri:add-line" />{{ x }}</a><a class="all" @click="sug.forEach(addAsk)">全加</a></div>
          </ElFormItem>
          <ElFormItem label="一步一图（可选）">
            <div class="sts">
              <div v-for="(s, i) in f.steps" :key="i" class="sp">
                <i>{{ i + 1 }}</i>
                <ElInput v-model="s.t" type="textarea" :autosize="{ minRows: 2, maxRows: 4 }" placeholder="这一步怎么做" />
                <div class="pw"><label class="pk" :title="s.img || s.s ? '点一下换图' : '配一张截图'"><img v-if="s.img" :src="s.img" /><div v-else-if="s.s" class="mini"><Shot :s="s.s" :b="s.b" /></div><span v-else><ArtSvgIcon icon="ri:image-add-line" />配图</span><input type="file" accept="image/*" hidden @change="(e: any) => setPic(s, e)" /></label><button v-if="s.img || s.s" class="zm" title="看大图" @click="zoom(i)"><ArtSvgIcon icon="ri:zoom-in-line" /></button></div>
                <div class="sb"><button :disabled="!i" title="上移" @click="move(i)"><ArtSvgIcon icon="ri:arrow-up-line" /></button><button title="删掉这一步" @click="f.steps.splice(i, 1)"><ArtSvgIcon icon="ri:close-line" /></button></div>
              </div>
              <ElButton text type="primary" data-act="step" @click="f.steps.push({ t: '' })"><ArtSvgIcon icon="ri:add-line" class="mr-1" />加一步</ElButton>
            </div>
          </ElFormItem>
          <ElFormItem label="在用"><ElSwitch v-model="f.on" /><span class="sw">停用后顾客问不到，知识还留着</span></ElFormItem>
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
            <p class="hn">顾客问到这条时，客服照答案回答；配了图的会一步一图地教。</p>
          </div>
          <div v-else-if="tab === '顾客原话'" class="us">
            <div class="ug"><div><b>{{ s.use }}</b><span>被客服用到</span></div><div><b>{{ s.use ? Math.round((s.good / s.use) * 100) + '%' : '—' }}</b><span>用了答好</span></div><div :class="{ bad: s.un + s.diff }"><b>{{ s.un + s.diff }}</b><span>点了没解决</span></div></div>
            <div class="uh">顾客最近这样问到它（没在问法里的可以点加）</div>
            <div v-for="q in s.qs" :key="q" class="uq"><ArtSvgIcon icon="ri:double-quotes-l" /><span>{{ q }}</span><a v-if="!f.asks.includes(q)" @click="addAsk(q)">加进问法</a><em v-else>已在问法里</em></div>
            <div v-if="!s.qs.length" class="emp">{{ f.id ? '还没有顾客问到这条' : '保存以后，顾客问到它就会记在这里' }}</div>
          </div>
          <div v-else class="hs">
            <div v-for="(h, i) in f.hist" :key="h.at + i" class="hi">
              <div class="hd"><i></i><b>{{ h.at }}</b><span>改了 {{ changed(h, i).join('、') || '没改内容' }}</span><a data-act="restore" @click="restore(h)">退回到这一版</a></div>
              <div v-if="changed(h, i).includes('答案')" class="df"><del>{{ h.a }}</del><ins>{{ newer(i).a }}</ins></div>
              <div v-if="changed(h, i).includes('标题')" class="df"><del>{{ h.t }}</del><ins>{{ newer(i).t }}</ins></div>
              <div v-if="changed(h, i).includes('问法')" class="df tg"><span v-for="x in diffAsks(h, i)[0]" :key="'+' + x" class="pl">+ {{ x }}</span><span v-for="x in diffAsks(h, i)[1]" :key="'-' + x" class="mi">- {{ x }}</span></div>
            </div>
            <div v-if="!f.hist?.length" class="emp">{{ f.id ? '还没改过。每次保存都会把改之前的样子记下来，改错了可以退回。' : '新建的知识保存以后才有改动记录' }}</div>
          </div>
        </div>
      </div>
      <div class="ft"><span v-if="f.id">退回某一版只是把内容填回左边，点保存才生效</span><ElButton @click="st.edit = null">取消</ElButton><ElButton type="primary" :loading="saving" data-act="save" @click="save"><ArtSvgIcon icon="ri:check-line" class="mr-1" />保存，马上生效</ElButton></div>
    </div>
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
  .ed { display: flex; flex-direction: column; height: 100%; }
  .eh { display: flex; gap: 14px; align-items: center; padding: 20px 24px 16px; border-bottom: 1px solid var(--art-card-border);
    .ci { display: grid; place-items: center; width: 44px; height: 44px; font-size: 22px; border-radius: 14px; }
    h3 { margin: 0; font-size: 18px; color: var(--art-gray-900); } p { margin: 2px 0 0; font-size: 12.5px; color: var(--art-gray-600); }
    .x { display: grid; place-items: center; width: 34px; height: 34px; margin-left: auto; font-size: 20px; color: var(--art-gray-600); cursor: pointer; background: none; border: 0; border-radius: 10px; &:hover { background: var(--art-gray-200); } } }
  .bd { display: grid; flex: 1; grid-template-columns: minmax(0, 1fr) 360px; min-height: 0; }
  .fm { padding: 18px 24px; overflow-y: auto; .r2 { display: grid; grid-template-columns: 180px 1fr; gap: 14px; } :deep(.el-form-item) { margin-bottom: 16px; } :deep(.el-form-item__label) { width: 100%; font-weight: 500; } }
  .lb { display: flex; flex: 1; gap: 8px; align-items: center; em { font-size: 12px; font-style: normal; font-weight: 400; color: var(--art-gray-500); } .ai { margin-left: auto; color: #7a4ef2; background: #f2ecff; border-color: transparent; } }
  .mdh { margin-top: 4px; font-size: 12px; color: var(--art-gray-500); }
  .sg { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; padding: 10px 12px; margin-top: 8px; font-size: 12.5px; background: color-mix(in srgb, #8a5cf6 7%, var(--default-box-color)); border: 1px dashed #c8b6fb; border-radius: 12px;
    > span { color: var(--art-gray-600); } a { display: inline-flex; gap: 2px; align-items: center; padding: 3px 9px; color: #6a3fe0; cursor: pointer; background: var(--default-box-color); border-radius: 12px; &:hover { background: #e9e0ff; } } .all { color: var(--art-gray-700); } }
  .sts { width: 100%; }
  .sp { display: grid; grid-template-columns: 22px 1fr 104px 26px; gap: 10px; align-items: start; padding: 10px; margin-bottom: 8px; background: var(--art-gray-100); border-radius: 12px; > i { display: grid; place-items: center; width: 22px; height: 22px; margin-top: 4px; font-size: 12px; font-style: normal; color: #fff; background: var(--theme-color); border-radius: 50%; } }
  .pw { position: relative; .zm { position: absolute; right: 4px; bottom: 4px; display: grid; place-items: center; width: 24px; height: 24px; color: #fff; cursor: pointer; background: rgb(0 0 0 / 45%); border: 0; border-radius: 7px; } }
  .pk { display: grid; place-items: center; width: 104px; height: 68px; overflow: hidden; font-size: 12px; color: var(--art-gray-500); cursor: pointer; background: var(--default-box-color); border: 1px dashed var(--art-gray-300); border-radius: 10px; img { width: 100%; height: 100%; object-fit: cover; } span { display: flex; flex-direction: column; gap: 2px; align-items: center; } .mini { width: 232px; place-self: start; pointer-events: none; transform: scale(0.45); transform-origin: 0 0; } }
  .sb { display: flex; flex-direction: column; gap: 4px; button { display: grid; place-items: center; width: 26px; height: 26px; color: var(--art-gray-600); cursor: pointer; background: var(--default-box-color); border: 0; border-radius: 8px; &:disabled { opacity: 0.35; } &:hover:not(:disabled) { color: var(--theme-color); } } }
  .sw { margin-left: 10px; font-size: 12.5px; color: var(--art-gray-600); }
  .side { display: flex; flex-direction: column; gap: 14px; min-height: 0; padding: 18px 20px; overflow-y: auto; background: var(--art-gray-100); border-left: 1px solid var(--art-card-border); }
  .pv .hn { margin: 10px 0 0; font-size: 12px; color: var(--art-gray-600); text-align: center; }
  .ph { width: 290px; margin: 0 auto; overflow: hidden; background: #f3f5f9; border: 8px solid #1d2230; border-radius: 34px; box-shadow: 0 20px 40px -24px rgb(20 30 60 / 50%);
    .pt { padding: 12px 0 10px; font-size: 13px; font-weight: 600; color: #1d2230; text-align: center; background: #fff; border-bottom: 1px solid #eceff4; }
    .pm { display: flex; flex-direction: column; gap: 10px; min-height: 380px; padding: 14px 12px; font-size: 13px; color: #1d2230; }
    .me { align-self: flex-end; max-width: 80%; padding: 8px 12px; color: #fff; background: #4f7bf7; border-radius: 14px 14px 4px; }
    .ai { align-self: flex-start; max-width: 92%; padding: 10px 12px; background: #fff; border-radius: 14px 14px 14px 4px; box-shadow: 0 1px 2px rgb(0 0 0 / 5%); small { display: block; margin-top: 6px; font-size: 11px; color: #8a93a8; } .ph0 { color: #a8b0c2; } }
    .pst { padding: 8px; margin-top: 8px; background: #f5f7fb; border-radius: 10px; .sh { font-size: 11.5px; color: #4f7bf7; } .si { height: 110px; margin: 6px 0; overflow: hidden; background: #e8ecf3; border-radius: 8px; img { width: 100%; height: 100%; object-fit: cover; } .mini { width: 232px; pointer-events: none; transform: scale(0.82); transform-origin: 0 0; } } p { margin: 0; font-size: 12px; } .sbn { display: flex; gap: 6px; margin-top: 6px; span { flex: 1; padding: 4px 0; font-size: 11.5px; text-align: center; background: #fff; border: 1px solid #dde3ee; border-radius: 8px; &:first-child { color: #fff; background: #4f7bf7; border-color: #4f7bf7; } } } } }
  .ug { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; > div { padding: 10px; text-align: center; background: var(--default-box-color); border-radius: 12px; b { display: block; font-size: 20px; color: var(--art-gray-900); } span { font-size: 11.5px; color: var(--art-gray-600); } &.bad b { color: #d4541c; } } }
  .uh { margin: 14px 0 6px; font-size: 12.5px; color: var(--art-gray-600); }
  .uq { display: flex; gap: 8px; align-items: center; padding: 8px 10px; margin-bottom: 6px; font-size: 13px; background: var(--default-box-color); border-radius: 10px; > svg { flex-shrink: 0; color: var(--art-gray-400); } span { flex: 1; min-width: 0; color: var(--art-gray-800); } a { flex-shrink: 0; font-size: 12px; color: var(--theme-color); cursor: pointer; } em { flex-shrink: 0; font-size: 12px; font-style: normal; color: var(--art-gray-500); } }
  .hi { position: relative; padding: 0 0 14px 18px; border-left: 2px solid var(--art-gray-300); margin-left: 5px; &:last-child { border-color: transparent; }
    .hd { display: flex; flex-wrap: wrap; gap: 4px 8px; align-items: baseline; font-size: 12.5px; i { position: absolute; top: 3px; left: -7px; width: 12px; height: 12px; background: var(--default-box-color); border: 3px solid var(--theme-color); border-radius: 50%; } b { color: var(--art-gray-900); } span { color: var(--art-gray-600); } a { margin-left: auto; color: var(--theme-color); cursor: pointer; } }
    .df { display: flex; flex-direction: column; gap: 4px; padding: 8px 10px; margin-top: 6px; font-size: 12.5px; line-height: 1.55; background: var(--default-box-color); border-radius: 10px; white-space: pre-wrap; del { color: #b4463a; text-decoration-color: rgb(180 70 58 / 50%); } ins { color: #157a4b; text-decoration: none; }
      &.tg { flex-flow: row wrap; .pl { color: #157a4b; } .mi { color: #b4463a; } } } }
  .emp { padding: 28px 10px; font-size: 12.5px; line-height: 1.6; color: var(--art-gray-500); text-align: center; }
  .ft { display: flex; gap: 10px; align-items: center; justify-content: flex-end; padding: 14px 24px; border-top: 1px solid var(--art-card-border); span { margin-right: auto; font-size: 12px; color: var(--art-gray-500); } }
</style>
