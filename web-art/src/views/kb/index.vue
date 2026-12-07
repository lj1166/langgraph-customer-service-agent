<!-- 知识库：客服答问题只能用这里的资料。能新建、修改、停用、删除，步骤可以配截图；右边“试一下”看顾客一句话会找到哪几条 -->
<template>
  <div v-if="live.checked" class="kb">
    <div class="top">
      <div><h2>知识库</h2><p>客服回答只能用这里的资料；改完马上生效，顾客下一句就按新的答。</p></div>
      <div class="r"><ElInput v-model="kw" placeholder="搜标题、答案、问法" clearable style="width: 220px"><template #prefix><ArtSvgIcon icon="ri:search-line" /></template></ElInput><ElButton type="primary" data-act="new" @click="edit()"><ArtSvgIcon icon="ri:add-line" class="mr-1" />新建一条</ElButton></div>
    </div>
    <div class="sm"><span>共 <b>{{ S.kb.length }}</b> 条</span><span>在用 <b>{{ S.kb.filter((k: any) => k.on).length }}</b></span><span>带图步骤 <b>{{ S.kb.filter((k: any) => k.steps && k.steps.length).length }}</b></span><span v-if="!live.on" class="off">离线演示：改动只留在这个页面里</span></div>
    <div class="grid">
      <div class="ls">
        <TransitionGroup name="fd">
          <div v-for="k in shown" :key="k.id" class="cd it" :class="{ dis: !k.on, hit: hits.has(k.id), fresh: fresh == k.id }" :data-kb="k.id" @click="edit(k)">
            <div class="h"><b>{{ k.t }}</b><ElTag v-if="!k.on" type="info" size="small">已停用</ElTag><ElTag v-if="hits.has(k.id)" size="small" effect="dark">这句会用上</ElTag><span class="m">{{ k.src }}{{ k.up ? ` · ${k.up} 更新` : '' }}</span>
              <div class="op" @click.stop><ElSwitch :model-value="k.on" size="small" data-act="on" @change="(v: any) => toggle(k, v)" /><ElPopconfirm :title="`删掉《${k.t}》？删了顾客就问不到了`" confirm-button-text="删除" cancel-button-text="不删" width="240" @confirm="remove(k)"><template #reference><button class="del" data-act="del" title="删除"><ArtSvgIcon icon="ri:delete-bin-line" /></button></template></ElPopconfirm></div></div>
            <p class="a">{{ k.a }}</p>
            <div v-if="k.asks.length" class="as"><span v-for="a in k.asks.slice(0, 8)" :key="a">{{ a }}</span><em v-if="k.asks.length > 8">等 {{ k.asks.length }} 种问法</em></div>
            <div v-if="k.steps && k.steps.length" class="ps"><div v-for="(s, i) in k.steps" :key="i" class="p" :title="s.t + '（点开看大图）'" data-act="zoom" @click.stop="zoomAt(k.steps, i)"><img v-if="s.img" :src="s.img" /><div v-else-if="s.s" class="mini"><Shot :s="s.s" :b="s.b" /></div><div v-else class="none">没配图</div><i>{{ i + 1 }}</i></div></div>
          </div>
        </TransitionGroup>
        <div v-if="!shown.length" class="cd emp">没有对得上“{{ kw }}”的资料</div>
      </div>

      <div class="cd tr">
        <div class="ch"><h4>试一下</h4><span>像顾客那样问一句，看客服能拿到哪几条资料</span></div>
        <div class="qi"><ElInput v-model="q" placeholder="比如：朋友来家里不想给密码怎么办" data-act="q" @keyup.enter="probe()" /><ElButton type="primary" :loading="busy" data-act="probe" @click="probe()">试</ElButton></div>
        <div class="qk"><a v-for="x in QUICK" :key="x" @click="probe(x)">{{ x }}</a></div>
        <template v-if="res">
          <div class="rh" :class="{ no: !used.length }"><ArtSvgIcon :icon="used.length ? 'ri:checkbox-circle-fill' : 'ri:error-warning-fill'" /><span v-if="used.length">客服会拿到 {{ used.length }} 条：{{ used.map((r: any) => '《' + r.t + '》').join('') }}</span><span v-else>一条都没找到：客服会直说“资料里没有”，不会编</span></div>
          <div v-for="r in res.rows.slice(0, 5)" :key="r.id" class="rw" :data-row="r.id">
            <div class="rt"><b>{{ r.t }}</b><em :class="tag(r)[1]">{{ tag(r)[0] }}</em></div>
            <div class="bar"><small>说法重合</small><div><i :style="{ width: r.lex * 100 + '%' }" :class="{ ok: r.lex >= res.min }"></i><s :style="{ left: res.min * 100 + '%' }"></s></div><b>{{ r.lex.toFixed(2) }}</b></div>
            <div v-if="res.vector" class="bar"><small>意思相近</small><div><i :style="{ width: r.vec * 100 + '%' }" :class="{ ok: r.vec >= res.vmin }"></i><s :style="{ left: res.vmin * 100 + '%' }"></s></div><b>{{ r.vec.toFixed(2) }}</b></div>
          </div>
          <p class="nt">两种分数有一种过了竖线就算找到，最多取前 {{ res.topk }} 条。{{ res.vector ? '' : '离线只算说法重合度。' }}竖线位置在画布「配置」里调。</p>
          <ElButton v-if="!used.length" class="add" data-act="fill" @click="edit(null, q0)"><ArtSvgIcon icon="ri:add-line" class="mr-1" />把这句补成一条资料</ElButton>
        </template>
        <div v-else class="tip">保存一条资料后，会自动用它的第一种问法试一下。</div>
      </div>
    </div>

    <ElDrawer v-model="open" size="580" :title="f.id ? '修改资料' : '新建资料'" append-to-body class="kbd">
      <ElForm label-position="top" class="fm">
        <ElFormItem label="标题" required><ElInput v-model="f.t" placeholder="比如：开启访客网络" data-act="t" /></ElFormItem>
        <ElFormItem label="答案" required><ElInput v-model="f.a" type="textarea" :autosize="{ minRows: 3, maxRows: 7 }" placeholder="客服会照着这段回答，写清楚结论和要点" data-act="a" /></ElFormItem>
        <ElFormItem label="出处"><ElInput v-model="f.src" placeholder="比如：产品手册第 12 页；不填就记“客服运营补充”" data-act="src" /></ElFormItem>
        <ElFormItem label="顾客常这样问（打完按回车）"><ElInputTag v-model="f.asks" placeholder="顾客原话里的说法，越多越容易找到" data-act="asks" /></ElFormItem>
        <ElFormItem label="一步一图（可选）">
          <div class="sts">
            <div v-for="(s, i) in f.steps" :key="i" class="st">
              <i>{{ i + 1 }}</i>
              <ElInput v-model="s.t" type="textarea" :autosize="{ minRows: 2, maxRows: 4 }" placeholder="这一步怎么做" />
              <div class="pw"><label class="pk" :title="s.img || s.s ? '点一下换图' : '配一张截图'"><img v-if="s.img" :src="s.img" /><div v-else-if="s.s" class="mini"><Shot :s="s.s" :b="s.b" /></div><span v-else><ArtSvgIcon icon="ri:image-add-line" />配图</span><input type="file" accept="image/*" hidden @change="(e: any) => setPic(s, e)" /></label><button v-if="s.img || s.s" class="zm" title="看大图" @click="zoomAt(f.steps, i)"><ArtSvgIcon icon="ri:zoom-in-line" /></button></div>
              <div class="sb"><button :disabled="!i" title="上移" @click="move(i)"><ArtSvgIcon icon="ri:arrow-up-line" /></button><button title="删掉这一步" @click="f.steps.splice(i, 1)"><ArtSvgIcon icon="ri:close-line" /></button></div>
            </div>
            <ElButton text type="primary" data-act="step" @click="f.steps.push({ t: '' })"><ArtSvgIcon icon="ri:add-line" class="mr-1" />加一步</ElButton>
            <p>配了图的资料，顾客问到时会一步一图地教，每步可以点“好了，下一步”。</p>
          </div>
        </ElFormItem>
        <ElFormItem label="在用"><ElSwitch v-model="f.on" /><span class="sw">停用后顾客问不到，资料还留着</span></ElFormItem>
      </ElForm>
      <template #footer><ElButton @click="open = false">取消</ElButton><ElButton type="primary" :loading="saving" data-act="save" @click="save()">保存，马上生效</ElButton></template>
    </ElDrawer>
    <StepViewer v-model:at="view.at" :steps="view.steps" />
  </div>
</template>
<script setup lang="ts">
  import { S, live } from '@/demo/ui.js'
  import * as K from '@/demo/kb.js'
  import { ElMessage } from 'element-plus'
  import Shot from '@/views/stage/modules/Shot.vue'
  import StepViewer from '@/views/stage/modules/StepViewer.vue'
  const view = reactive<{ steps: any[]; at: number | null }>({ steps: [], at: null })
  const zoomAt = (steps: any[], i: number) => { view.steps = steps; view.at = i }
  defineOptions({ name: 'Kb' })
  const QUICK = ['密码忘了怎么改', '朋友来家里不想给密码怎么办', '红灯一直亮着', '几天之内可以退货']
  const kw = ref(''), q = ref(''), q0 = ref(''), res = ref<any>(null), busy = ref(false)
  const open = ref(false), saving = ref(false), fresh = ref('')
  const blank = () => ({ id: '', t: '', a: '', src: '', asks: [] as string[], steps: [] as any[], on: true })
  const f = ref<any>(blank())

  const route = useRoute()
  live.ready && live.ready.then((v: boolean) => { v && K.list(); if (route.query.ask) { edit(null, String(route.query.ask)); probe(String(route.query.ask)) } else if (route.query.open) { const k = S.kb.find((x: any) => x.id === route.query.open); if (k) edit(k) } })
  const shown = computed(() => {
    const w = kw.value.trim()
    const l = w ? S.kb.filter((k: any) => (k.t + k.a + k.asks.join(' ')).includes(w)) : S.kb
    return [...l].sort((a: any, b: any) => Number(b.on) - Number(a.on))
  })
  const used = computed(() => (res.value ? res.value.rows.filter((r: any) => r.used) : []))
  const hits = computed(() => new Set(used.value.map((r: any) => r.id)))
  const tag = (r: any) => (!r.on ? ['已停用', 'g'] : r.used ? ['会用上', 'y'] : r.hit ? ['够格，排不上', 'w'] : ['没过线', 'g'])

  async function probe(x?: string) {
    if (x) q.value = x
    const t = q.value.trim(); if (!t) return
    busy.value = true
    try { res.value = await K.test(t); q0.value = t } catch (e: any) { ElMessage.error('试不了：' + e.message) } finally { busy.value = false }
  }
  function edit(k?: any, ask?: string) {
    f.value = k ? JSON.parse(JSON.stringify({ ...blank(), ...k })) : { ...blank(), asks: ask ? [ask] : [] }
    open.value = true
  }
  async function setPic(s: any, e: any) {
    const file = e.target.files[0]; e.target.value = ''
    if (!file) return
    try { s.img = await K.pic(file); delete s.s; delete s.b } catch (er: any) { ElMessage.error(er.message) }
  }
  function move(i: number) { const a = f.value.steps; [a[i - 1], a[i]] = [a[i], a[i - 1]] }
  async function save() {
    if (!f.value.t.trim() || !f.value.a.trim()) return ElMessage.warning('标题和答案都要填')
    saving.value = true
    try {
      const r: any = await K.save(f.value)
      open.value = false; fresh.value = r.id; setTimeout(() => (fresh.value = ''), 2400)
      ElMessage.success(f.value.id ? '改好了，顾客下一句就按新的答' : '加好了，顾客现在就能问到')
      const a = (r.asks && r.asks[0]) || r.t; if (a) probe(a)
    } catch (e: any) { ElMessage.error('没存上：' + e.message) } finally { saving.value = false }
  }
  async function toggle(k: any, v: boolean) {
    try { await K.save({ ...k, on: v }); ElMessage.success(v ? `《${k.t}》恢复使用` : `《${k.t}》已停用，顾客问不到了`); if (q0.value) probe(q0.value) } catch (e: any) { ElMessage.error(e.message) }
  }
  async function remove(k: any) {
    try { await K.del(k.id); ElMessage.success(`已删除《${k.t}》`); if (q0.value) probe(q0.value) } catch (e: any) { ElMessage.error(e.message) }
  }
</script>
<style scoped lang="scss">
  .kb { padding-bottom: 24px; }
  .top { display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; justify-content: space-between; margin: 4px 0 12px; h2 { margin: 0; font-size: 22px; color: var(--art-gray-900); } p { margin: 3px 0 0; font-size: 12.5px; color: var(--art-gray-600); } .r { display: flex; gap: 10px; } }
  .sm { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; span { padding: 4px 12px; font-size: 12.5px; color: var(--art-gray-700); background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 14px; b { color: var(--art-gray-900); } } .off { color: #9a4b12; background: #fff0e2; border-color: transparent; } }
  .grid { display: grid; grid-template-columns: minmax(0, 1fr) 400px; gap: 16px; align-items: start; }
  .cd { min-width: 0; padding: 16px 18px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 18px; }
  .ls { display: flex; flex-direction: column; gap: 12px; }
  .it { cursor: pointer; transition: 0.25s; &:hover { border-color: color-mix(in srgb, var(--theme-color) 45%, transparent); box-shadow: 0 14px 28px -22px rgb(40 70 160 / 60%); }
    &.dis { opacity: 0.6; } &.hit { border-color: var(--theme-color); box-shadow: 0 0 0 3px color-mix(in srgb, var(--theme-color) 16%, transparent); } &.fresh { animation: gl 2.4s; }
    .h { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; b { font-size: 15px; color: var(--art-gray-900); } .m { font-size: 12px; color: var(--art-gray-500); } .op { display: flex; gap: 8px; align-items: center; margin-left: auto; } }
    .del { display: grid; place-items: center; width: 28px; height: 28px; font-size: 15px; color: var(--art-gray-500); cursor: pointer; background: none; border: 0; border-radius: 8px; &:hover { color: #d9363e; background: rgb(229 72 77 / 10%); } }
    .a { display: -webkit-box; margin: 8px 0 0; overflow: hidden; -webkit-line-clamp: 2; font-size: 13px; line-height: 1.65; color: var(--art-gray-700); -webkit-box-orient: vertical; }
    .as { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; span { padding: 2px 9px; font-size: 12px; color: var(--art-gray-700); background: var(--art-gray-100); border-radius: 9px; } em { font-size: 12px; font-style: normal; color: var(--art-gray-500); } }
    .ps { display: flex; gap: 8px; margin-top: 12px; overflow-x: auto; .p { position: relative; flex-shrink: 0; width: 116px; height: 74px; overflow: hidden; background: #f3f6fc; border: 1px solid var(--art-card-border); border-radius: 10px; img { width: 100%; height: 100%; object-fit: cover; } i { position: absolute; top: 4px; left: 4px; display: grid; place-items: center; width: 18px; height: 18px; font-size: 11px; font-style: normal; color: #fff; background: #4f7bf7; border-radius: 50%; } .none { display: grid; place-items: center; height: 100%; font-size: 11.5px; color: var(--art-gray-500); } } }
  }
  .mini { width: 232px; pointer-events: none; transform: scale(0.5); transform-origin: 0 0; }
  .emp { font-size: 13px; color: var(--art-gray-600); text-align: center; }
  .tr { position: sticky; top: 12px; .ch { display: flex; flex-direction: column; gap: 2px; margin-bottom: 12px; h4 { margin: 0; font-size: 15.5px; color: var(--art-gray-900); } span { font-size: 12px; color: var(--art-gray-600); } }
    .qi { display: flex; gap: 8px; } .qk { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0 4px; a { padding: 3px 10px; font-size: 12px; color: var(--art-gray-700); cursor: pointer; background: var(--art-gray-100); border-radius: 10px; &:hover { color: var(--theme-color); } } }
    .rh { display: flex; gap: 7px; align-items: flex-start; padding: 10px 12px; margin: 12px 0 8px; font-size: 13px; line-height: 1.5; color: #0b6f63; background: #dcf5f0; border-radius: 12px; .art-svg-icon { flex-shrink: 0; margin-top: 2px; } &.no { color: #9a4b12; background: #fff0e2; } }
    .rw { padding: 9px 2px; border-bottom: 1px dashed var(--art-card-border); .rt { display: flex; gap: 8px; align-items: center; justify-content: space-between; margin-bottom: 5px; b { overflow: hidden; font-size: 13px; font-weight: 500; color: var(--art-gray-900); text-overflow: ellipsis; white-space: nowrap; } em { flex-shrink: 0; padding: 1px 8px; font-size: 11.5px; font-style: normal; border-radius: 9px; &.y { color: #fff; background: #4f7bf7; } &.w { color: #9a4b12; background: #fff0e2; } &.g { color: #4d5875; background: #e9edf5; } } } }
    .bar { display: grid; grid-template-columns: 56px 1fr 34px; gap: 8px; align-items: center; padding: 2px 0; font-size: 12px; small { color: var(--art-gray-600); } b { font-weight: 500; color: var(--art-gray-800); text-align: right; } > div { position: relative; height: 8px; background: var(--art-gray-200); border-radius: 4px; i { display: block; height: 100%; background: #a9b6d3; border-radius: 4px; transition: width 0.6s; &.ok { background: #4f7bf7; } } s { position: absolute; top: -3px; width: 2px; height: 14px; background: #e0451f; border-radius: 1px; } } }
    .nt { margin: 10px 0 0; font-size: 12px; line-height: 1.6; color: var(--art-gray-600); } .add { width: 100%; margin-top: 10px; } .tip { padding: 14px 0 4px; font-size: 12.5px; color: var(--art-gray-500); }
  }
  .fm { .sts { display: flex; flex-direction: column; gap: 10px; width: 100%; p { margin: 0; font-size: 12px; color: var(--art-gray-500); } } .sw { margin-left: 10px; font-size: 12px; color: var(--art-gray-500); } }
  .st { display: grid; grid-template-columns: 22px minmax(0, 1fr) 120px 28px; gap: 8px; align-items: center; > i { display: grid; place-items: center; width: 22px; height: 22px; font-size: 12px; font-style: normal; color: #fff; background: #4f7bf7; border-radius: 50%; }
    .pk { position: relative; display: grid; place-items: center; width: 120px; height: 76px; overflow: hidden; cursor: pointer; background: #f3f6fc; border: 1.5px dashed #c3cfe8; border-radius: 10px; img { width: 100%; height: 100%; object-fit: cover; } .mini { position: absolute; top: 0; left: 0; width: 240px; } span { display: flex; gap: 4px; align-items: center; font-size: 12.5px; color: #4f7bf7; } &:hover { border-color: #4f7bf7; } }
    .sb { display: flex; flex-direction: column; gap: 4px; button { display: grid; place-items: center; width: 26px; height: 26px; color: var(--art-gray-600); cursor: pointer; background: var(--art-gray-100); border: 0; border-radius: 7px; &:hover:not(:disabled) { color: var(--theme-color); } &:disabled { opacity: 0.4; } } }
  }
  .fd-enter-active, .fd-leave-active { transition: 0.35s; } .fd-enter-from, .fd-leave-to { opacity: 0; transform: translateY(-10px); } .fd-move { transition: 0.35s; }
  @keyframes gl { 0%, 60% { border-color: #12a594; box-shadow: 0 0 0 4px rgb(18 165 148 / 18%); } }
  @media (width < 1200px) { .grid { grid-template-columns: 1fr; } .tr { position: static; } }
  .ps .p { cursor: zoom-in; }
  .pw { position: relative; .zm { position: absolute; right: 4px; bottom: 4px; display: grid; place-items: center; width: 24px; height: 24px; font-size: 14px; color: #fff; cursor: zoom-in; background: rgb(20 30 60 / 55%); border: 0; border-radius: 7px; } }
</style>
