<!-- 点一个节点：这一步做了什么、写了什么、回到这一步之前改了重跑；以及这个节点能调的配置 -->
<template>
  <div class="ins">
    <div class="hd"><span class="ic" :class="n.kind"><ArtSvgIcon :icon="n.icon" /></span><div><b>{{ n.name }}</b><small>{{ { 模型: '模型判断', 代码: '代码把关', 人: '人来定' }[n.kind as '模型'] }}<code>{{ n.id }}</code></small></div><button class="x" @click="$emit('close')"><ArtSvgIcon icon="ri:close-line" /></button></div>
    <p class="do">{{ n.does }}</p>
    <div v-if="n.lock" class="lk"><ArtSvgIcon icon="ri:lock-2-fill" />底线：{{ n.lock }}。写在代码里，提示词怎么改都绕不过。</div>
    <ElSegmented v-model="tab" :options="['这一步', '配置']" block />
    <div class="bd">
      <template v-if="tab === '这一步'">
        <!-- 跟着双窗 -->
        <template v-if="lr">
          <div v-if="!liveHits.length" class="no">顾客这一轮没走到这里。</div>
          <div v-for="(s, k) in liveHits" :key="k" class="sp"><em :class="s.k">{{ s.k || '代码' }}</em>{{ s.d }}</div>
        </template>
        <template v-else-if="run">
          <div v-if="!hits.length" class="no">{{ run.st === 'pause' && run.next[0] === n.id ? '下一步就到这里。点下面的“走一步”看它做什么。' : '这一次没走到这里。' }}</div>
          <template v-else>
            <div v-if="hits.length > 1" class="ts"><button v-for="(i, k) in hits" :key="i" :class="{ on: i === ci }" @click="L.at = i">第 {{ k + 1 }} 次</button></div>
            <h4>做了什么<small>第 {{ ci + 1 }} 步</small></h4>
            <div v-for="(s, k) in it.steps" :key="k" class="sp"><em :class="s.k">{{ s.k || '代码' }}</em>{{ s.d }}</div>
            <h4>写了什么</h4>
            <div v-for="m in it.wrote" :key="m.id" class="kv"><label>{{ who(m) }}</label><div>{{ txt(m) }}</div></div>
            <div v-for="m in it.gone || []" :key="'g' + m.id" class="kv gone"><label>删掉</label><div>{{ who(m) }}：{{ txt(m) }}</div></div>
            <div v-if="it.pending && diff(it.pending)" class="kv"><label>待办的事</label><div><s v-if="it.pending[0]">{{ pend(it.pending[0]) }}</s><b>{{ pend(it.pending[1]) || '清空' }}</b></div></div>
            <div v-if="it.handoff && diff(it.handoff)" class="kv"><label>转人工</label><div><b>{{ it.handoff[1]?.reason || '已交出' }}</b></div></div>
            <div v-if="!it.wrote.length && !it.gone.length && !diff(it.pending) && !diff(it.handoff)" class="no sm">这一步只做判断，没有写东西。</div>
            <details v-if="it.state"><summary>走到这一步之前，手上有什么（{{ it.state.messages.length }} 条消息）</summary><div v-for="m in it.state.messages" :key="m.id" class="kv sm"><label>{{ who(m) }}</label><div>{{ txt(m) }}</div></div><div v-if="it.state.pending" class="kv sm"><label>待办的事</label><div>{{ pend(it.state.pending) }}</div></div></details>
            <div v-if="it.node !== 'edit' && it.before" class="rf"><h4>回到这一步之前，改了重跑</h4>
              <template v-if="last && last.edit"><label>当时最后一条（{{ who(last) }}）</label><ElInput v-model="ed" type="textarea" :rows="3" resize="none" data-act="edit" /></template>
              <p v-else class="no sm">当时最后一条是“{{ who(last) }}”，不能改，可以原样重跑。</p>
              <div class="bb"><ElButton round size="small" type="primary" :disabled="!last?.edit || ed === last.text || run.st === 'run'" data-act="fork" @click="fork(ed)">改了重跑</ElButton><ElButton round size="small" :disabled="run.st === 'run'" @click="fork(null)">原样重跑</ElButton></div>
              <small class="tip">回放只回退这张图里的状态。已经提交的退货单这类外面的数据不会跟着撤销，所以“办理”每次重交前都先查有没有单子。</small></div>
          </template>
        </template>
        <div v-else class="no">左边试一句，图走一遍后这里能看到每一步。</div>
      </template>
      <template v-else-if="L.draft">
        <template v-if="n.set">
          <div v-for="k in n.set" :key="k" class="fd">
            <label>{{ SETS[k].t }}<b v-if="SETS[k].min !== undefined">{{ L.draft[k] }}{{ SETS[k].unit || '' }}</b><i v-if="String(L.draft[k]) !== String(L.cfg[k])">改过</i></label>
            <ElInput v-if="k === 'prompt'" v-model="L.draft.prompt" type="textarea" :rows="9" data-act="prompt" />
            <ElSelect v-else-if="k === 'model'" v-model="L.draft.model" :disabled="!L.real"><ElOption v-for="m in L.models" :key="m" :value="m" /></ElSelect>
            <ElSlider v-else v-model="L.draft[k]" :min="SETS[k].min" :max="SETS[k].max" :step="SETS[k].step" />
            <small v-if="SETS[k].tip">{{ SETS[k].tip }}</small>
            <small v-if="k === 'model' && !L.real">现在没配模型密钥，用的是规则顶替。</small>
          </div>
          <p class="sv">改动先存成草稿；点上面的“发布”，会先复测再生效。</p>
        </template>
        <div v-else class="no">这一步写在代码里，没有可调的。{{ n.lock ? '它守的是底线，不该让人随手关掉。' : '' }}</div>
      </template>
    </div>
  </div>
</template>
<script setup lang="ts">
  import { L, node, SETS, forkAt } from '@/demo/livedbg.js'
  const p = defineProps<{ id: string; run: any; lr: any }>()
  defineEmits(['close'])
  const tab = ref('这一步'), ed = ref('')
  const n = computed<any>(() => node(p.id))
  const hits = computed<number[]>(() => (p.run ? p.run.items.map((x: any, i: number) => (x.node === p.id ? i : -1)).filter((i: number) => i >= 0) : []))
  const ci = computed(() => (hits.value.includes(L.at) ? L.at : hits.value[hits.value.length - 1]))
  const it = computed<any>(() => p.run?.items[ci.value])
  const last = computed<any>(() => it.value?.state?.messages[it.value.state.messages.length - 1])
  watch(last, (m) => (ed.value = m?.text || ''), { immediate: true })
  const liveHits = computed<any[]>(() => (p.lr ? p.lr.path.filter((x: any) => x.n === n.value.name) : []))
  const who = (m: any) => (!m ? '' : m.type === 'human' ? (m.text.startsWith('【系统核对】') ? '系统核对' : '顾客') : m.type === 'tool' ? '工具结果' : m.calls ? '要用工具' : m.from === 'staff' ? '人工客服' : m.card ? '卡片' : '客服回复')
  const txt = (m: any) => (m.calls ? m.calls.join('；') : m.card && !m.text ? JSON.stringify(m.card).slice(0, 120) : (m.text || (m.media ? '［图片/视频］' : '')).slice(0, 220))
  const pend = (x: any) => (x ? `${{ return: '退货', install: '上门安装' }[x.kind as 'return'] || x.kind} ${x.order}${x.slot ? ' ' + x.slot : ''}` : '')
  const diff = (a: any) => a && JSON.stringify(a[0]) !== JSON.stringify(a[1])
  const fork = (text: string | null) => forkAt(p.run, ci.value, text)
</script>
<style scoped lang="scss">
  .ins { display: flex; flex-direction: column; padding: 16px; overflow: hidden; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 18px; box-shadow: 0 20px 50px -24px rgb(20 40 100 / 45%); }
  .hd { display: flex; gap: 10px; align-items: center; b { font-size: 16px; color: var(--art-gray-900); } small { display: flex; gap: 6px; align-items: center; font-size: 12px; color: var(--art-gray-600); } code { padding: 0 5px; font-size: 11px; background: var(--art-gray-200); border-radius: 5px; } .x { margin-left: auto; font-size: 18px; color: var(--art-gray-600); cursor: pointer; background: none; border: 0; } }
  .ic { --k: #12a594; display: grid; place-items: center; width: 38px; height: 38px; font-size: 19px; color: var(--k); background: color-mix(in srgb, var(--k) 14%, var(--default-box-color)); border-radius: 12px; &.模型 { --k: #4f7bf7; } &.人 { --k: #e0702f; } }
  .do { margin: 10px 0 8px; font-size: 13px; line-height: 1.65; color: var(--art-gray-700); }
  .lk { display: flex; gap: 6px; align-items: flex-start; padding: 7px 10px; margin-bottom: 10px; font-size: 12px; line-height: 1.55; color: #8a5a00; background: rgb(255 181 71 / 16%); border-radius: 10px; :deep(svg) { flex-shrink: 0; margin-top: 2px; } }
  .bd { flex: 1; min-height: 0; max-height: 52vh; padding: 4px 2px 2px; margin-top: 10px; overflow: hidden auto; scrollbar-width: thin; }
  h4 { display: flex; gap: 6px; align-items: baseline; margin: 14px 0 7px; font-size: 13px; color: var(--art-gray-900); small { font-weight: 400; color: var(--art-gray-500); } }
  .no { padding: 14px 4px; font-size: 13px; line-height: 1.6; color: var(--art-gray-600); &.sm { padding: 4px 0; font-size: 12px; } }
  .ts { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 6px; button { padding: 3px 10px; font-size: 12px; color: var(--art-gray-700); cursor: pointer; background: var(--art-gray-100); border: 1px solid var(--art-card-border); border-radius: 9px; &.on { color: #fff; background: var(--theme-color); border-color: var(--theme-color); } } }
  .sp { display: flex; gap: 7px; align-items: flex-start; padding: 6px 0; font-size: 12.5px; line-height: 1.55; color: var(--art-gray-800); border-bottom: 1px dashed var(--art-card-border); em { flex-shrink: 0; padding: 0 6px; font-size: 11px; font-style: normal; line-height: 18px; color: #0e9283; background: rgb(18 165 148 / 13%); border-radius: 6px; &.模型 { color: #3d68e8; background: rgb(79 123 247 / 13%); } &.人 { color: #c95f22; background: rgb(224 112 47 / 13%); } &.拦下 { color: #fff; background: #d9622b; } } }
  .kv { display: flex; gap: 8px; padding: 6px 0; font-size: 12.5px; line-height: 1.55; border-bottom: 1px dashed var(--art-card-border); label { flex-shrink: 0; width: 62px; color: var(--art-gray-600); } div { min-width: 0; color: var(--art-gray-900); word-break: break-all; white-space: pre-wrap; } s { display: block; color: var(--art-gray-500); } &.gone div { color: var(--art-gray-500); text-decoration: line-through; } &.sm { font-size: 12px; } }
  details { margin-top: 10px; summary { font-size: 12.5px; color: var(--theme-color); cursor: pointer; } }
  .rf { padding: 2px 12px 12px; margin-top: 14px; background: rgb(124 92 224 / 7%); border: 1px solid rgb(124 92 224 / 22%); border-radius: 14px; h4 { color: #6a4fd0; } label { display: block; margin-bottom: 5px; font-size: 12px; color: var(--art-gray-600); } .bb { display: flex; gap: 6px; margin-top: 9px; } .tip { display: block; margin-top: 9px; font-size: 11.5px; line-height: 1.6; color: var(--art-gray-600); } }
  .fd { margin-bottom: 16px; label { display: flex; gap: 8px; align-items: center; margin-bottom: 6px; font-size: 13px; color: var(--art-gray-900); b { color: var(--theme-color); } i { padding: 0 6px; font-size: 11px; font-style: normal; color: #b4441a; background: rgb(217 98 43 / 13%); border-radius: 6px; } } small { display: block; margin-top: 4px; font-size: 11.5px; line-height: 1.55; color: var(--art-gray-600); } :deep(textarea) { font-size: 12px; line-height: 1.6; } }
  .sv { padding: 8px 10px; font-size: 12px; color: var(--art-gray-700); background: var(--art-gray-100); border-radius: 10px; }
</style>
