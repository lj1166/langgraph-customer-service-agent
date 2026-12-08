<!-- 知识条目：左边分类，中间每条知识（用得怎么样一眼看到），右边“试一下”看顾客一句话能找到哪几条 -->
<template>
  <div class="it3">
    <ElCard shadow="never" class="nav" body-class="!p-2">
      <ElMenu :default-active="cat || '__all'" @select="(i: string) => (cat = i === '__all' ? '' : i)">
        <ElMenuItem index="__all"><ArtSvgIcon icon="ri:apps-2-line" /><template #title><span class="flex-1">全部</span><b class="n">{{ S.kb.length }}</b></template></ElMenuItem>
        <ElMenuItemGroup title="分类">
          <ElMenuItem v-for="c in cats" :key="c" :index="c" :data-cat="c"><ArtSvgIcon :icon="CAT_ICON[c]?.[0] || 'ri:folder-line'" :style="{ color: CAT_ICON[c]?.[1] }" /><template #title><span class="flex-1">{{ c }}</span><b class="n">{{ S.kb.filter((k: any) => catOf(k) === c).length }}</b></template></ElMenuItem>
        </ElMenuItemGroup>
      </ElMenu>
      <div class="px-3 pb-2 pt-3 text-xs text-g-500">看哪些</div>
      <div class="flex flex-col gap-2 px-2 pb-2">
        <ElCheckTag v-for="v in VIEWS" :key="v[0]" :checked="only === v[0]" @change="only = only === v[0] ? '' : v[0]"><ArtSvgIcon :icon="v[1]" class="mr-1" />{{ v[0] }} {{ S.kb.filter(v[2]).length }}</ElCheckTag>
      </div>
    </ElCard>

    <div class="mid">
      <div class="mb-3 flex items-center gap-3">
        <ElInput v-model="kw" placeholder="搜标题、答案、问法" clearable class="kw"><template #prefix><ArtSvgIcon icon="ri:search-line" /></template></ElInput>
        <ElSegmented v-model="sort" :options="['最常用', '最近改', '没解决多']" />
      </div>
      <TransitionGroup name="fd" tag="div" class="ls">
        <ElCard v-for="k in shown" :key="k.id" shadow="hover" class="ki" :class="{ dis: !k.on, hit: hits.has(k.id), fresh: st.fresh == k.id }" :data-kb="k.id" @click="openEdit(k)">
          <div class="flex items-center gap-2">
            <ElTag size="small" effect="plain"><ArtSvgIcon :icon="CAT_ICON[catOf(k)]?.[0] || 'ri:folder-line'" class="mr-1 inline" :style="{ color: col(k) }" />{{ catOf(k) }}</ElTag>
            <b class="text-base">{{ k.t }}</b><ElTag v-if="!k.on" type="info" size="small">已停用</ElTag><ElTag v-if="hits.has(k.id)" type="success" size="small" effect="dark">这句会用上</ElTag>
            <div class="ml-auto flex items-center gap-2" @click.stop><ElSwitch :model-value="k.on" size="small" data-act="on" @change="(v: any) => toggle(k, v)" /><ElPopconfirm :title="`删掉《${k.t}》？删了顾客就问不到了`" confirm-button-text="删除" cancel-button-text="不删" width="240" @confirm="remove(k)"><template #reference><ElButton text circle type="danger" size="small" data-act="del" title="删除"><ArtSvgIcon icon="ri:delete-bin-line" /></ElButton></template></ElPopconfirm></div>
          </div>
          <div class="mt-2 flex gap-4">
            <div class="min-w-0 flex-1">
              <p class="a">{{ plain(k.a) }}</p>
              <div v-if="k.asks.length" class="mt-2 flex flex-wrap items-center gap-1.5"><ElTag v-for="a in k.asks.slice(0, 6)" :key="a" type="info" size="small">{{ a }}</ElTag><span v-if="k.asks.length > 6" class="text-xs text-g-500">+{{ k.asks.length - 6 }}</span></div>
            </div>
            <div v-if="k.steps && k.steps.length" class="ps"><div v-for="(s, i) in k.steps.slice(0, 3)" :key="i" class="p" :title="s.t + '（点开看大图）'" data-act="zoom" @click.stop="zoomAt(k.steps, i)"><img v-if="s.img" :src="s.img" /><div v-else-if="s.s" class="mini"><Shot :s="s.s" :b="s.b" /></div><div v-else class="none">没配图</div><ElTag size="small" round class="no">{{ i + 1 }}</ElTag></div><span v-if="k.steps.length > 3" class="text-xs text-g-500">共 {{ k.steps.length }} 步</span></div>
          </div>
          <ElDivider class="!my-3" border-style="dashed" />
          <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-g-600">
            <span class="sp" :title="'近 7 天每天被用到的次数'"><i v-for="(d, j) in statOf(k.id).days" :key="j" :style="{ height: 3 + (d / dmax) * 15 + 'px' }" :class="{ z: !d }"></i></span>
            <span><b>{{ statOf(k.id).use }}</b> 次用到</span>
            <span v-if="statOf(k.id).use">答好 <b>{{ Math.round((statOf(k.id).good / statOf(k.id).use) * 100) }}%</b></span>
            <ElTag v-if="statOf(k.id).un + statOf(k.id).diff" type="danger" size="small" effect="plain">{{ statOf(k.id).un + statOf(k.id).diff }} 次没解决</ElTag>
            <span class="src"><ArtSvgIcon icon="ri:file-text-line" class="mr-1 inline" />{{ k.src }}</span>
            <span v-if="k.hist?.length"><ArtSvgIcon icon="ri:history-line" class="mr-1 inline" />改过 {{ k.hist.length }} 次</span>
            <span class="ml-auto text-g-500">{{ k.up ? k.up + ' 更新' : '' }}</span>
          </div>
        </ElCard>
      </TransitionGroup>
      <ElEmpty v-if="!shown.length" :description="kw ? `没有对得上“${kw}”的知识` : '这里还没有知识'" />
    </div>

    <ElCard shadow="never" class="tr">
      <template #header><div class="flex flex-wrap items-baseline gap-x-2"><b class="text-base">试一下</b><span class="text-xs text-g-600">像顾客那样问一句，看客服能拿到哪几条</span></div></template>
      <div class="flex gap-2"><ElInput v-model="q" placeholder="比如：朋友来家里不想给密码怎么办" data-act="q" @keyup.enter="probe()" /><ElButton type="primary" :loading="busy" data-act="probe" @click="probe()">试</ElButton></div>
      <div class="my-3 flex flex-wrap gap-1.5"><ElTag v-for="x in QUICK" :key="x" type="info" effect="plain" class="cursor-pointer" @click="probe(x)">{{ x }}</ElTag></div>
      <template v-if="res">
        <ElAlert :type="used.length ? 'success' : 'warning'" :closable="false" show-icon class="mb-2" :title="used.length ? `客服会拿到 ${used.length} 条：${used.map((r: any) => '《' + r.t + '》').join('')}` : '一条都没找到：客服会直说“资料里没有”，不会编'" />
        <div v-for="r in res.rows.slice(0, 5)" :key="r.id" class="rw" :data-row="r.id">
          <div class="mb-1 flex items-center gap-2"><b class="flex-1 text-[13px] font-medium">{{ r.t }}</b><ElTag :type="(tag(r)[1] as any)" size="small" :effect="r.used && r.on ? 'dark' : 'light'">{{ tag(r)[0] }}</ElTag></div>
          <div class="br"><small>说法重合<br />门槛 {{ res.min }}</small><ElProgress :percentage="Math.min(100, r.lex * 100)" :stroke-width="6" :status="r.lex >= res.min ? 'success' : undefined" :format="() => r.lex.toFixed(2)" /></div>
          <div v-if="res.vector" class="br"><small>意思相近<template v-if="!res.rerank"><br />门槛 {{ res.vmin }}</template></small><ElProgress :percentage="Math.min(100, r.vec * 100)" :stroke-width="6" :status="!res.rerank && r.vec >= res.vmin ? 'success' : undefined" :format="() => r.vec.toFixed(2)" /></div>
          <div v-if="res.vector" class="br"><small>关键词</small><ElProgress :percentage="Math.min(100, ((r.bm25 || 0) / Math.max(1, ...res.rows.map((x: any) => x.bm25 || 0))) * 100)" :stroke-width="6" :format="() => (r.bm25 || 0).toFixed(1)" /></div>
          <div v-if="res.rerank" class="br"><small>重排<template v-if="r.rr != null"><br />门槛 {{ res.rmin }}</template></small><ElProgress v-if="r.rr != null" :percentage="Math.min(100, r.rr * 100)" :stroke-width="6" :status="r.rr >= res.rmin ? 'success' : undefined" :format="() => r.rr.toFixed(2)" /><span v-else class="text-[11px] text-g-500">{{ r.on ? '融合后没排进前 ' + res.cand + '，不重排' : '已停用，过滤掉' }}</span></div>
        </div>
        <p v-if="res.rerank" class="nt">先三路召回：说法重合（和配好的问法比字面）、意思相近（Qdrant 稠密向量）、关键词（jieba 分词后 BM25，Qdrant 稀疏向量）；三路名次用 RRF 融合，取前 {{ res.cand }} 条，停用的过滤掉；再由本机重排模型 {{ res.rmodel }} 逐条和这句话一起看，打相关分。说法重合或重排分过门槛就算找到，最多取前 {{ res.topk }} 条。一批一起试、换门槛对比，去「检索测试」。</p>
        <p v-else class="nt">两种分数有一种过了门槛就算找到，最多取前 {{ res.topk }} 条。{{ res.vector ? '意思相近度是把这句话转成向量，去向量库 Qdrant 里比出来的；重排模型还没加载好，先按它判断。' : '向量库没连上，只算说法重合度。' }}一批一起试、换门槛对比，去「检索测试」。</p>
        <ElButton v-if="!used.length" class="mt-2 w-full" data-act="fill" @click="openEdit(null, q0)"><ArtSvgIcon icon="ri:add-line" class="mr-1" />把这句补成一条知识</ElButton>
      </template>
      <ElEmpty v-else :image-size="60" description="保存一条知识后，会自动用它的第一种问法试一下。" />
    </ElCard>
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
  const tag = (r: any) => (!r.on ? ['已停用', 'info'] : r.used ? ['会用上', 'success'] : r.hit ? ['够格，排不上', 'warning'] : ['没过线', 'info'])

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
  .nav { position: sticky; top: 12px; :deep(.el-menu) { border: 0; } :deep(.el-menu-item) { height: 40px; } .n { font-size: 12px; font-weight: 500; color: var(--art-gray-500); } }
  .kw { flex: 1; max-width: 320px; }
  .ls { display: flex; flex-direction: column; gap: 12px; }
  .ki { cursor: pointer; &.dis { opacity: 0.58; } &.hit { border-color: var(--theme-color); } &.fresh { animation: fr 2.4s; }
    .a { display: -webkit-box; margin: 0; overflow: hidden; font-size: 13.5px; line-height: 1.6; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
    .ps { display: flex; flex-shrink: 0; gap: 6px; align-items: flex-end; .p { position: relative; width: 74px; height: 52px; overflow: hidden; cursor: zoom-in; background: var(--el-fill-color-light); border-radius: 8px; img { width: 100%; height: 100%; object-fit: cover; } .none { display: grid; place-items: center; height: 100%; font-size: 11px; color: var(--art-gray-500); } .no { position: absolute; top: 2px; left: 2px; } } .mini { width: 232px; pointer-events: none; transform: scale(0.32); transform-origin: 0 0; } }
    .src { max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .sp { display: inline-flex; gap: 2px; align-items: flex-end; height: 18px; i { width: 4px; background: var(--theme-color); border-radius: 2px; opacity: 0.85; &.z { background: var(--el-fill-color-darker); } } } }
  @keyframes fr { 0%, 60% { border-color: var(--el-color-success); box-shadow: 0 0 0 4px var(--el-color-success-light-7); } }
  .tr { position: sticky; top: 12px; }
  .rw { padding: 8px 0; border-bottom: 1px solid var(--el-border-color-lighter); }
  .br { display: grid; grid-template-columns: 62px 1fr; gap: 8px; align-items: center; margin: 3px 0; small { font-size: 11px; line-height: 1.3; color: var(--art-gray-600); } }
  .nt { margin: 10px 0 0; font-size: 12px; line-height: 1.6; color: var(--art-gray-600); }
  .fd-enter-active { transition: 0.4s; } .fd-enter-from { opacity: 0; transform: translateY(-10px); } .fd-move { transition: 0.35s; }
  @media (width < 1500px) { .it3 { grid-template-columns: 176px minmax(0, 1fr) 330px; } }
</style>
