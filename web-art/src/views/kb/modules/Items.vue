<!-- 知识条目：左边分类，中间每条知识（用得怎么样一眼看到），右边“试一下”看顾客一句话能找到哪几条 -->
<template>
  <div class="it3">
    <div class="cd nav">
      <a :class="{ on: cat === '' }" @click="cat = ''"><ArtSvgIcon icon="ri:apps-2-line" /><span>全部</span><b>{{ S.kb.length }}</b></a>
      <div class="sep">分类</div>
      <a v-for="c in cats" :key="c" :class="{ on: cat === c }" :data-cat="c" @click="cat = c"><ArtSvgIcon :icon="CAT_ICON[c]?.[0] || 'ri:folder-line'" :style="{ color: CAT_ICON[c]?.[1] }" /><span>{{ c }}</span><b>{{ S.kb.filter((k: any) => catOf(k) === c).length }}</b></a>
      <div class="sep">看哪些</div>
      <a v-for="v in VIEWS" :key="v[0]" :class="{ on: only === v[0] }" @click="only = only === v[0] ? '' : v[0]"><ArtSvgIcon :icon="v[1]" /><span>{{ v[0] }}</span><b>{{ S.kb.filter(v[2]).length }}</b></a>
    </div>

    <div class="mid">
      <div class="bar">
        <ElInput v-model="kw" placeholder="搜标题、答案、问法" clearable class="kw"><template #prefix><ArtSvgIcon icon="ri:search-line" /></template></ElInput>
        <ElSegmented v-model="sort" :options="['最常用', '最近改', '没解决多']" />
      </div>
      <TransitionGroup name="fd" tag="div" class="ls">
        <div v-for="k in shown" :key="k.id" class="cd ki" :class="{ dis: !k.on, hit: hits.has(k.id), fresh: st.fresh == k.id }" :data-kb="k.id" @click="openEdit(k)">
          <div class="h">
            <span class="cc" :style="{ color: col(k), background: col(k) + '16' }"><ArtSvgIcon :icon="CAT_ICON[catOf(k)]?.[0] || 'ri:folder-line'" />{{ catOf(k) }}</span>
            <b>{{ k.t }}</b><ElTag v-if="!k.on" type="info" size="small">已停用</ElTag><ElTag v-if="hits.has(k.id)" size="small" effect="dark">这句会用上</ElTag>
            <div class="op" @click.stop><ElSwitch :model-value="k.on" size="small" data-act="on" @change="(v: any) => toggle(k, v)" /><ElPopconfirm :title="`删掉《${k.t}》？删了顾客就问不到了`" confirm-button-text="删除" cancel-button-text="不删" width="240" @confirm="remove(k)"><template #reference><button class="del" data-act="del" title="删除"><ArtSvgIcon icon="ri:delete-bin-line" /></button></template></ElPopconfirm></div>
          </div>
          <div class="bd">
            <div class="tx">
              <p class="a">{{ plain(k.a) }}</p>
              <div v-if="k.asks.length" class="as"><span v-for="a in k.asks.slice(0, 6)" :key="a">{{ a }}</span><em v-if="k.asks.length > 6">+{{ k.asks.length - 6 }}</em></div>
            </div>
            <div v-if="k.steps && k.steps.length" class="ps"><div v-for="(s, i) in k.steps.slice(0, 3)" :key="i" class="p" :title="s.t + '（点开看大图）'" data-act="zoom" @click.stop="zoomAt(k.steps, i)"><img v-if="s.img" :src="s.img" /><div v-else-if="s.s" class="mini"><Shot :s="s.s" :b="s.b" /></div><div v-else class="none">没配图</div><i>{{ i + 1 }}</i></div><em v-if="k.steps.length > 3">共 {{ k.steps.length }} 步</em></div>
          </div>
          <div class="ft">
            <span class="sp" :title="'近 7 天每天被用到的次数'"><i v-for="(d, j) in statOf(k.id).days" :key="j" :style="{ height: 3 + (d / dmax) * 15 + 'px' }" :class="{ z: !d }"></i></span>
            <span><b>{{ statOf(k.id).use }}</b> 次用到</span>
            <span v-if="statOf(k.id).use">答好 <b>{{ Math.round((statOf(k.id).good / statOf(k.id).use) * 100) }}%</b></span>
            <span v-if="statOf(k.id).un + statOf(k.id).diff" class="bad"><ArtSvgIcon icon="ri:emotion-unhappy-line" />{{ statOf(k.id).un + statOf(k.id).diff }} 次没解决</span>
            <span class="src"><ArtSvgIcon icon="ri:file-text-line" />{{ k.src }}</span>
            <span v-if="k.hist?.length" class="vs"><ArtSvgIcon icon="ri:history-line" />改过 {{ k.hist.length }} 次</span>
            <span class="up">{{ k.up ? k.up + ' 更新' : '' }}</span>
          </div>
        </div>
      </TransitionGroup>
      <div v-if="!shown.length" class="cd emp">{{ kw ? `没有对得上“${kw}”的知识` : '这里还没有知识' }}</div>
    </div>

    <div class="cd tr">
      <div class="ch"><h4>试一下</h4><span>像顾客那样问一句，看客服能拿到哪几条</span></div>
      <div class="qi"><ElInput v-model="q" placeholder="比如：朋友来家里不想给密码怎么办" data-act="q" @keyup.enter="probe()" /><ElButton type="primary" :loading="busy" data-act="probe" @click="probe()">试</ElButton></div>
      <div class="qk"><a v-for="x in QUICK" :key="x" @click="probe(x)">{{ x }}</a></div>
      <template v-if="res">
        <div class="rh" :class="{ no: !used.length }"><ArtSvgIcon :icon="used.length ? 'ri:checkbox-circle-fill' : 'ri:error-warning-fill'" /><span v-if="used.length">客服会拿到 {{ used.length }} 条：{{ used.map((r: any) => '《' + r.t + '》').join('') }}</span><span v-else>一条都没找到：客服会直说“资料里没有”，不会编</span></div>
        <div v-for="r in res.rows.slice(0, 5)" :key="r.id" class="rw" :data-row="r.id">
          <div class="rt"><b>{{ r.t }}</b><em :class="tag(r)[1]">{{ tag(r)[0] }}</em></div>
          <div class="br"><small>说法重合</small><div><i :style="{ width: r.lex * 100 + '%' }" :class="{ ok: r.lex >= res.min }"></i><s :style="{ left: res.min * 100 + '%' }"></s></div><b>{{ r.lex.toFixed(2) }}</b></div>
          <div v-if="res.vector" class="br"><small>意思相近</small><div><i :style="{ width: r.vec * 100 + '%' }" :class="{ ok: !res.rerank && r.vec >= res.vmin }"></i><s v-if="!res.rerank" :style="{ left: res.vmin * 100 + '%' }"></s></div><b>{{ r.vec.toFixed(2) }}</b></div>
          <div v-if="res.vector" class="br"><small>关键词</small><div><i :style="{ width: ((r.bm25 || 0) / Math.max(1, ...res.rows.map((x: any) => x.bm25 || 0))) * 100 + '%' }"></i></div><b>{{ (r.bm25 || 0).toFixed(1) }}</b></div>
          <div v-if="res.rerank" class="br"><small>重排</small><div v-if="r.rr != null"><i :style="{ width: r.rr * 100 + '%' }" :class="{ ok: r.rr >= res.rmin }"></i><s :style="{ left: res.rmin * 100 + '%' }"></s></div><span v-else class="nc">{{ r.on ? '融合后没排进前 ' + res.cand + '，不重排' : '已停用，过滤掉' }}</span><b>{{ r.rr != null ? r.rr.toFixed(2) : '' }}</b></div>
        </div>
        <p v-if="res.rerank" class="nt">先三路召回：说法重合（和配好的问法比字面）、意思相近（Qdrant 稠密向量）、关键词（jieba 分词后 BM25，Qdrant 稀疏向量）；三路名次用 RRF 融合，取前 {{ res.cand }} 条，停用的过滤掉；再由本机重排模型 {{ res.rmodel }} 逐条和这句话一起看，打相关分。说法重合或重排分过竖线就算找到，最多取前 {{ res.topk }} 条。一批一起试、换门槛对比，去「检索测试」。</p>
        <p v-else class="nt">两种分数有一种过了竖线就算找到，最多取前 {{ res.topk }} 条。{{ res.vector ? '意思相近度是把这句话转成向量，去向量库 Qdrant 里比出来的；重排模型还没加载好，先按它判断。' : '向量库没连上，只算说法重合度。' }}一批一起试、换门槛对比，去「检索测试」。</p>
        <ElButton v-if="!used.length" class="add" data-act="fill" @click="openEdit(null, q0)"><ArtSvgIcon icon="ri:add-line" class="mr-1" />把这句补成一条知识</ElButton>
      </template>
      <div v-else class="tip">保存一条知识后，会自动用它的第一种问法试一下。</div>
    </div>
    <StepViewer v-model:at="view.at" :steps="view.steps" />
  </div>
</template>
<script setup lang="ts">
  import { S } from '@/demo/ui.js'
  import * as K from '@/demo/kb.js'
  import { ElMessage } from 'element-plus'
  import Shot from '@/views/stage/modules/Shot.vue'
  import StepViewer from '@/views/stage/modules/StepViewer.vue'
  import { st, cats, catOf, CAT_ICON, statOf, openEdit, loadStats } from './store'
  const QUICK = ['密码忘了怎么改', '朋友来家里不想给密码怎么办', '红灯一直亮着', '坏了能保修吗']
  const VIEWS: [string, string, (k: any) => boolean][] = [['停用的', 'ri:forbid-line', (k) => !k.on], ['有步骤图', 'ri:image-2-line', (k) => k.steps && k.steps.length], ['没人用到', 'ri:zzz-line', (k) => k.on && !statOf(k.id).use], ['顾客说没解决', 'ri:emotion-unhappy-line', (k) => statOf(k.id).un + statOf(k.id).diff > 0]]
  const kw = ref(''), cat = ref(''), only = ref(''), sort = ref('最常用')
  const q = ref(''), q0 = ref(''), res = ref<any>(null), busy = ref(false)
  const view = reactive<{ steps: any[]; at: number | null }>({ steps: [], at: null })
  const zoomAt = (steps: any[], i: number) => { view.steps = steps; view.at = i }
  const col = (k: any) => CAT_ICON[catOf(k)]?.[1] || '#7c88a6'
  const plain = (a: string) => a.replace(/[*#>`_]/g, '').replace(/\n+/g, ' ')
  const dmax = computed(() => Math.max(1, ...S.kb.flatMap((k: any) => statOf(k.id).days)))

  const shown = computed(() => {
    const w = kw.value.trim(), v = VIEWS.find((x) => x[0] === only.value)
    let l = S.kb.filter((k: any) => (!cat.value || catOf(k) === cat.value) && (!v || v[2](k)) && (!w || (k.t + k.a + k.asks.join(' ')).includes(w)))
    const key = { 最常用: (k: any) => statOf(k.id).use, 最近改: (k: any) => (k.hist?.[0]?.at || '') + (k.up || ''), 没解决多: (k: any) => statOf(k.id).un + statOf(k.id).diff }[sort.value] as (k: any) => any
    return [...l].sort((a: any, b: any) => Number(b.on) - Number(a.on) || (key(b) > key(a) ? 1 : key(b) < key(a) ? -1 : 0))
  })
  const used = computed(() => (res.value ? res.value.rows.filter((r: any) => r.used) : []))
  const hits = computed(() => new Set(used.value.map((r: any) => r.id)))
  const tag = (r: any) => (!r.on ? ['已停用', 'g'] : r.used ? ['会用上', 'y'] : r.hit ? ['够格，排不上', 'w'] : ['没过线', 'g'])

  async function probe(x?: string) {
    if (x) q.value = x
    const t = q.value.trim(); if (!t) return
    busy.value = true
    try { res.value = await K.test(t); q0.value = t } catch (e: any) { ElMessage.error('试不了：' + K.why(e)) } finally { busy.value = false }
  }
  async function toggle(k: any, v: boolean) {
    try { await K.save({ ...k, on: v }); ElMessage.success(v ? `《${k.t}》恢复使用` : `《${k.t}》已停用，顾客问不到了`); if (q0.value) probe(q0.value) } catch (e: any) { ElMessage.error(K.why(e)) }
  }
  async function remove(k: any) {
    try { await K.del(k.id); ElMessage.success(`已删除《${k.t}》`); if (q0.value) probe(q0.value); loadStats() } catch (e: any) { ElMessage.error(K.why(e)) }
  }
  defineExpose({ probe, worst: () => { cat.value = ''; only.value = '顾客说没解决'; sort.value = '没解决多' } })
</script>
<style scoped lang="scss">
  .it3 { display: grid; grid-template-columns: 196px minmax(0, 1fr) 380px; gap: 16px; align-items: start; }
  .cd { min-width: 0; padding: 16px 18px; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 18px; }
  .nav { position: sticky; top: 12px; padding: 10px; a { display: flex; gap: 9px; align-items: center; padding: 8px 10px; font-size: 13.5px; color: var(--art-gray-800); cursor: pointer; border-radius: 11px; transition: 0.15s; > svg { flex-shrink: 0; font-size: 16px; } span { flex: 1; } b { font-size: 12px; font-weight: 500; color: var(--art-gray-500); } &:hover { background: var(--art-gray-100); } &.on { font-weight: 600; color: var(--theme-color); background: color-mix(in srgb, var(--theme-color) 10%, transparent); b { color: var(--theme-color); } } }
    .sep { padding: 12px 10px 4px; font-size: 11.5px; color: var(--art-gray-500); letter-spacing: 1px; } }
  .bar { display: flex; gap: 12px; align-items: center; margin-bottom: 12px; .kw { flex: 1; max-width: 320px; } }
  .ls { display: flex; flex-direction: column; gap: 12px; }
  .ki { cursor: pointer; transition: border-color 0.2s, box-shadow 0.2s, transform 0.2s; &:hover { border-color: var(--el-color-primary-light-5); box-shadow: 0 14px 28px -22px rgb(40 70 160 / 55%); transform: translateY(-1px); } &.dis { opacity: 0.58; } &.hit { border-color: var(--theme-color); box-shadow: 0 0 0 3px var(--el-color-primary-light-8); } &.fresh { animation: fr 2.4s; }
    .h { display: flex; gap: 8px; align-items: center; b { font-size: 15.5px; color: var(--art-gray-900); } .cc { display: inline-flex; gap: 4px; align-items: center; padding: 2px 9px 2px 7px; font-size: 12px; border-radius: 9px; } .op { display: flex; gap: 8px; align-items: center; margin-left: auto; } .del { display: grid; place-items: center; width: 26px; height: 26px; color: var(--art-gray-500); cursor: pointer; background: none; border: 0; border-radius: 8px; &:hover { color: #d03050; background: #fdecee; } } }
    .bd { display: flex; gap: 14px; margin-top: 8px; .tx { flex: 1; min-width: 0; } }
    .a { display: -webkit-box; margin: 0; overflow: hidden; font-size: 13.5px; line-height: 1.6; color: var(--art-gray-700); -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
    .as { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 8px; span { padding: 1px 8px; font-size: 12px; color: var(--art-gray-700); background: var(--art-gray-100); border-radius: 8px; } em { font-size: 12px; font-style: normal; color: var(--art-gray-500); } }
    .ps { display: flex; flex-shrink: 0; gap: 6px; align-items: flex-end; .p { position: relative; width: 74px; height: 52px; overflow: hidden; cursor: zoom-in; background: var(--art-gray-100); border-radius: 8px; img { width: 100%; height: 100%; object-fit: cover; } } .mini { width: 232px; pointer-events: none; transform: scale(0.32); transform-origin: 0 0; } .p { .none { display: grid; place-items: center; height: 100%; font-size: 11px; color: var(--art-gray-500); } i { position: absolute; top: 3px; left: 3px; display: grid; place-items: center; width: 16px; height: 16px; font-size: 10px; font-style: normal; color: #fff; background: rgb(0 0 0 / 50%); border-radius: 50%; } } em { font-size: 11.5px; font-style: normal; color: var(--art-gray-500); } }
    .ft { display: flex; flex-wrap: wrap; gap: 4px 16px; align-items: center; padding-top: 10px; margin-top: 12px; font-size: 12px; color: var(--art-gray-600); border-top: 1px dashed var(--art-card-border); > span { display: inline-flex; gap: 4px; align-items: center; } b { color: var(--art-gray-900); } .bad { color: #d4541c; } .src { max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .up { margin-left: auto; color: var(--art-gray-500); }
      .sp { gap: 2px; align-items: flex-end; height: 18px; i { width: 4px; background: var(--theme-color); border-radius: 2px; opacity: 0.85; &.z { background: var(--art-gray-300); } } } } }
  @keyframes fr { 0%, 60% { box-shadow: 0 0 0 4px #b9f0d8; border-color: #23b47e; } }
  .emp { padding: 40px 0; font-size: 13px; color: var(--art-gray-500); text-align: center; }
  .tr { position: sticky; top: 12px;
    .ch { display: flex; flex-wrap: wrap; gap: 2px 10px; align-items: baseline; margin-bottom: 12px; h4 { margin: 0; font-size: 15.5px; color: var(--art-gray-900); } span { font-size: 12px; color: var(--art-gray-600); } }
    .qi { display: flex; gap: 8px; } .qk { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0 4px; a { padding: 3px 10px; font-size: 12px; color: var(--art-gray-700); cursor: pointer; background: var(--art-gray-100); border-radius: 10px; &:hover { color: var(--theme-color); } } }
    .rh { display: flex; gap: 6px; align-items: flex-start; padding: 10px 12px; margin: 12px 0 8px; font-size: 13px; color: #0f7a50; background: #e6f7ef; border-radius: 12px; svg { flex-shrink: 0; margin-top: 2px; } &.no { color: #9a4b12; background: #fff0e2; } }
    .rw { padding: 9px 2px; border-bottom: 1px solid var(--art-gray-200); .rt { display: flex; gap: 8px; align-items: center; margin-bottom: 5px; b { flex: 1; font-size: 13px; font-weight: 500; color: var(--art-gray-900); } em { padding: 1px 8px; font-size: 11.5px; font-style: normal; border-radius: 8px; &.y { color: #fff; background: var(--theme-color); } &.w { color: #9a4b12; background: #fff0e2; } &.g { color: var(--art-gray-600); background: var(--art-gray-100); } } } }
    .nc { font-size: 11px; color: var(--art-gray-500); }
    .br { display: grid; grid-template-columns: 54px 1fr 34px; gap: 8px; align-items: center; margin: 3px 0; font-size: 11.5px; small { color: var(--art-gray-600); } b { font-weight: 500; color: var(--art-gray-800); text-align: right; } > div { position: relative; height: 7px; background: var(--art-gray-200); border-radius: 4px; i { display: block; height: 100%; background: var(--art-gray-400); border-radius: 4px; transition: width 0.6s; &.ok { background: var(--theme-color); } } s { position: absolute; top: -3px; width: 2px; height: 13px; background: #e8603c; } } }
    .nt { margin: 10px 0 0; font-size: 12px; line-height: 1.6; color: var(--art-gray-600); } .add { width: 100%; margin-top: 10px; } .tip { padding: 26px 0 10px; font-size: 12.5px; color: var(--art-gray-500); text-align: center; } }
  .fd-enter-active { transition: 0.4s; } .fd-enter-from { opacity: 0; transform: translateY(-10px); } .fd-move { transition: 0.35s; }
  @media (width < 1500px) { .it3 { grid-template-columns: 176px minmax(0, 1fr) 330px; } }
</style>
