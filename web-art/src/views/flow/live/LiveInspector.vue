<!-- 点一个节点：这一步做了什么、写了什么、回到这一步之前改了重跑；以及这个节点能调的配置 -->
<template>
  <ElCard class="ins" shadow="always">
    <template #header>
      <div class="hd"><ArtSvgIcon :icon="n.icon" class="ic" :style="{ color: kc(n.kind) }" /><b>{{ n.name }}</b><ElTag size="small" effect="dark" :color="kc(n.kind)">{{ { 模型: '模型判断', 代码: '代码把关', 人: '人来定' }[n.kind as '模型'] }}</ElTag><ElTag size="small" type="info">{{ n.id }}</ElTag><ElButton class="x" link @click="$emit('close')"><ArtSvgIcon icon="ri:close-line" /></ElButton></div>
    </template>
    <p class="do">{{ n.does }}</p>
    <ElAlert v-if="n.lock" class="lk" type="warning" :closable="false" show-icon :title="`底线：${n.lock}。写在代码里，提示词怎么改都绕不过。`" />
    <ElSegmented v-model="tab" :options="['这一步', '配置']" block />
    <ElScrollbar class="bd" max-height="52vh">
      <template v-if="tab === '这一步'">
        <!-- 跟着双窗 -->
        <template v-if="lr">
          <ElEmpty v-if="!liveHits.length" :image-size="40" description="顾客这一轮没走到这里。" />
          <ElTimeline v-else class="tl">
            <ElTimelineItem v-for="(s, k) in liveHits" :key="k" :color="kc(s.k)"><ElTag size="small" :color="kc(s.k)" effect="dark">{{ s.k || '代码' }}</ElTag> {{ s.d }}</ElTimelineItem>
          </ElTimeline>
        </template>
        <template v-else-if="run">
          <ElEmpty v-if="!hits.length" :image-size="40" :description="run.st === 'pause' && run.next[0] === n.id ? '下一步就到这里。点下面的“走一步”看它做什么。' : '这一次没走到这里。'" />
          <template v-else>
            <ElButtonGroup v-if="hits.length > 1" class="ts"><ElButton v-for="(i, k) in hits" :key="i" size="small" :type="i === ci ? 'primary' : ''" @click="L.at = i">第 {{ k + 1 }} 次</ElButton></ElButtonGroup>
            <ElDivider content-position="left">做了什么 · 第 {{ ci + 1 }} 步</ElDivider>
            <ElTimeline class="tl">
              <ElTimelineItem v-for="(s, k) in it.steps" :key="k" :color="kc(s.k)"><ElTag size="small" :color="kc(s.k)" effect="dark">{{ s.k || '代码' }}</ElTag> {{ s.d }}</ElTimelineItem>
            </ElTimeline>
            <ElDivider content-position="left">写了什么</ElDivider>
            <ElDescriptions v-if="it.wrote.length || it.gone?.length || diff(it.pending) || diff(it.handoff)" :column="1" size="small" border>
              <ElDescriptionsItem v-for="m in it.wrote" :key="m.id" :label="who(m)" label-class-name="kl">{{ txt(m) }}</ElDescriptionsItem>
              <ElDescriptionsItem v-for="m in it.gone || []" :key="'g' + m.id" label="删掉" label-class-name="kl" class-name="gone">{{ who(m) }}：{{ txt(m) }}</ElDescriptionsItem>
              <ElDescriptionsItem v-if="it.pending && diff(it.pending)" label="待办的事" label-class-name="kl"><s v-if="it.pending[0]">{{ pend(it.pending[0]) }}</s><b>{{ pend(it.pending[1]) || '清空' }}</b></ElDescriptionsItem>
              <ElDescriptionsItem v-if="it.handoff && diff(it.handoff)" label="转人工" label-class-name="kl"><b>{{ it.handoff[1]?.reason || '已交出' }}</b></ElDescriptionsItem>
            </ElDescriptions>
            <ElText v-else type="info" size="small">这一步只做判断，没有写东西。</ElText>
            <ElCollapse v-if="it.state" v-model="ctx" class="cp">
              <ElCollapseItem :title="`走到这一步之前，手上有什么（${it.state.messages.length} 条消息）`" name="state">
                <ElDescriptions :column="1" size="small" border>
                  <ElDescriptionsItem v-for="m in it.state.messages" :key="m.id" :label="who(m)" label-class-name="kl">{{ txt(m) }}</ElDescriptionsItem>
                  <ElDescriptionsItem v-if="it.state.pending" label="待办的事" label-class-name="kl">{{ pend(it.state.pending) }}</ElDescriptionsItem>
                </ElDescriptions>
              </ElCollapseItem>
            </ElCollapse>
            <ElCard v-if="it.node !== 'edit' && it.before" class="rf" shadow="never" header="回到这一步之前，改了重跑">
              <template v-if="last && last.edit"><ElText type="info" size="small">当时最后一条（{{ who(last) }}）</ElText><ElInput v-model="ed" type="textarea" :rows="3" resize="none" data-act="edit" /></template>
              <ElText v-else type="info" size="small">当时最后一条是“{{ who(last) }}”，不能改，可以原样重跑。</ElText>
              <div class="bb"><ElButton round size="small" type="primary" :disabled="!last?.edit || ed === last.text || run.st === 'run'" data-act="fork" @click="fork(ed)">改了重跑</ElButton><ElButton round size="small" :disabled="run.st === 'run'" @click="fork(null)">原样重跑</ElButton></div>
              <ElText type="info" size="small" class="tip">回放只回退这张图里的状态。已经提交的退货单这类外面的数据不会跟着撤销，所以“办理”每次重交前都先查有没有单子。</ElText>
            </ElCard>
          </template>
        </template>
        <ElEmpty v-else :image-size="40" description="左边试一句，图走一遍后这里能看到每一步。" />
      </template>
      <template v-else-if="L.draft">
        <ElForm v-if="n.set" label-position="top" size="small">
          <ElFormItem v-for="k in n.set" :key="k" class="fd">
            <template #label>{{ SETS[k].t }}<b v-if="SETS[k].min !== undefined"> {{ L.draft[k] }}{{ SETS[k].unit || '' }}</b><ElTag v-if="String(L.draft[k]) !== String(L.cfg[k])" size="small" type="warning" class="ml-2">改过</ElTag></template>
            <ElInput v-if="k === 'prompt'" v-model="L.draft.prompt" type="textarea" :rows="9" data-act="prompt" />
            <ElSelect v-else-if="k === 'model'" v-model="L.draft.model" :disabled="!L.real"><ElOption v-for="m in L.models" :key="m" :value="m" /></ElSelect>
            <ElSlider v-else v-model="L.draft[k]" :min="SETS[k].min" :max="SETS[k].max" :step="SETS[k].step" />
            <ElText v-if="SETS[k].tip" type="info" size="small" class="block">{{ SETS[k].tip }}</ElText>
            <ElText v-if="k === 'model' && !L.real" type="info" size="small" class="block">现在没配模型密钥，用的是规则顶替。</ElText>
          </ElFormItem>
          <ElAlert type="info" :closable="false" title="改动先存成草稿；点上面的“发布”，会先复测再生效。" />
        </ElForm>
        <ElEmpty v-else :image-size="40" :description="`这一步写在代码里，没有可调的。${n.lock ? '它守的是底线，不该让人随手关掉。' : ''}`" />
      </template>
    </ElScrollbar>
  </ElCard>
</template>
<script setup lang="ts">
  import { L, node, SETS, forkAt } from '@/demo/livedbg.js'
  const p = defineProps<{ id: string; run: any; lr: any }>()
  defineEmits(['close'])
  const KC: Record<string, string> = { 模型: '#4f7bf7', 人: '#e0702f', 拦下: '#d9622b', 代码: '#12a594' }
  const kc = (k: string) => KC[k] || KC.代码
  const tab = ref('这一步'), ed = ref(''), ctx = ref<string[]>([])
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
  .ins { display: flex; flex-direction: column; overflow: hidden; border-radius: 18px; :deep(.el-card__body) { display: flex; flex: 1; flex-direction: column; gap: 8px; min-height: 0; } }
  .hd { display: flex; gap: 8px; align-items: center; b { font-size: 16px; } .ic { font-size: 22px; } .x { margin-left: auto; font-size: 18px; } }
  .do { margin: 0; font-size: 13px; line-height: 1.65; }
  .ts { margin-top: 6px; }
  .tl { padding-left: 2px; margin-top: 6px; }
  .block { display: block; }
  :deep(.kl) { width: 62px; }
  :deep(.gone) { text-decoration: line-through; }
  :deep(.el-descriptions__cell s) { display: block; opacity: 0.6; }
  .cp { margin-top: 10px; }
  .rf { margin-top: 14px; .bb { display: flex; gap: 6px; margin: 9px 0; } .tip { display: block; } }
  .fd :deep(textarea) { font-size: 12px; line-height: 1.6; }
</style>
