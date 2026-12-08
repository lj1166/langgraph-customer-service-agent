<!-- 左边：像顾客那样说一句，图从头走一遍；停在确认卡时在这里替顾客点 -->
<template>
  <ElCard class="try" shadow="never">
    <template #header>
      <div class="hd"><b>试一句</b>
        <ElPopover trigger="click" width="230" placement="bottom-end"><template #reference><ElLink type="primary" :underline="false">办理接口：{{ ['正常', '没回音一次', '一直失败'][L.fault] }}</ElLink></template><ElRadioGroup v-model="L.fault" size="small"><ElRadioButton :value="0">正常</ElRadioButton><ElRadioButton :value="1">没回音</ElRadioButton><ElRadioButton :value="2">一直失败</ElRadioButton></ElRadioGroup></ElPopover>
      </div>
    </template>
    <ElText type="info" size="small">用一份复制的数据跑，不会改到顾客的订单，也不会进人工台</ElText>
    <ElInput id="tq" v-model="q" class="in" placeholder="像顾客那样说一句" @keyup.enter="send(q)">
      <template #append><ElButton type="primary" data-act="run" :disabled="r && r.st === 'run'" @click="send(q)"><ArtSvgIcon icon="ri:play-fill" /></ElButton></template>
    </ElInput>
    <div class="qs"><ElTag v-for="x in QS" :key="x" effect="plain" class="q" @click="send(x)">{{ x }}</ElTag></div>
    <div ref="box" class="tk">
      <ElEmpty v-if="!r" class="no" :image-size="56"><template #image><ArtSvgIcon icon="ri:bug-line" class="text-4xl" /></template><template #description>点一句，图就从头走一遍。<br />鼠标放到节点左边能打断点。</template></ElEmpty>
      <template v-else>
        <ElAlert v-if="r.from" class="fk" type="info" :closable="false" :title="`回到第 ${r.from.i + 1} 步之前${r.from.text == null ? '，原样重跑' : '，把当时最后一条改成：' + r.from.text}`" />
        <div class="b me">{{ r.q }}</div>
        <template v-for="m in r.messages.slice(1)" :key="m.id">
          <div v-if="m.who === 'me'" class="b me">{{ m.text || '［图片］' }}</div>
          <div v-else-if="m.card?.type === 'relay'" class="b ai"><ArtSvgIcon icon="ri:file-list-3-line" /> {{ m.text }}（整理了交接卡）</div>
          <div v-else-if="m.card?.type === 'result'" class="b ok"><ArtSvgIcon icon="ri:checkbox-circle-fill" /> {{ m.card.title }}，单号 {{ m.card.no }}</div>
          <div v-else class="b ai">{{ m.text }}</div>
        </template>
        <ElAlert v-if="r.waiting" class="wt" type="warning" :closable="false" title="停在这里，等顾客点确认卡">
          <p><b>{{ r.waiting.card.title }}</b><template v-for="x in r.waiting.card.rows" :key="x[0]"><br />{{ x[0] }}：{{ x[1] }}</template></p>
          <ElButton size="small" type="warning" data-act="ok" @click="go(r, { ok: true })">替顾客点“确认办理”</ElButton>
          <ElButton size="small" @click="go(r, { ok: false })">先不办</ElButton>
        </ElAlert>
        <ElAlert v-if="r.st === 'pause'" class="ps" type="error" :closable="false" :title="`停在「${node(r.next[0]).name}」前面，点下面的“继续”或“走一步”`" />
        <div v-if="r.st === 'run'" class="dt"><ArtSvgIcon icon="ri:loader-4-line" class="animate-spin" /></div>
        <ElAlert v-if="r.err" class="er" type="error" :closable="false" :title="`出错：${r.err}`" />
      </template>
    </div>
    <div v-if="L.runs.length" class="hs"><ElText type="info" size="small">跑过的</ElText>
      <ElTable :data="L.runs" size="small" :show-header="false" :row-class-name="({ row }: any) => (row.id === L.cur ? 'cur' : '')" @row-click="(x: any) => ((L.cur = x.id), (L.at = -1))">
        <ElTableColumn prop="no" width="46" />
        <ElTableColumn prop="q" show-overflow-tooltip />
        <ElTableColumn width="108" align="right"><template #default="{ row: x }"><ElTag v-if="x.from" size="small" type="primary" effect="plain">改过</ElTag> <ElTag size="small" :type="({ done: 'success', wait: 'warning', pause: 'danger', run: 'primary' } as any)[x.st]">{{ { done: '走完', wait: '等人', pause: '停住', run: '在走' }[x.st as 'done'] }}</ElTag></template></ElTableColumn>
      </ElTable>
    </div>
  </ElCard>
</template>
<script setup lang="ts">
  import { L, curRun, tryRun, go, node } from '@/demo/livedbg.js'
  const QS = ['密码忘了怎么改', '我要退 AX3000', '全屋套装我要退货', '帮我查订单 R2001', '帮我约周六上午上门安装全屋套装', '朋友来家里不想给密码怎么办']
  const q = ref(''), box = ref<HTMLElement>()
  const r = computed<any>(() => curRun())
  const send = (x: string) => { if (!x.trim() || (r.value && r.value.st === 'run')) return; tryRun(x.trim()); q.value = '' }
  watch(() => [r.value?.items.length, r.value?.st, L.cur], () => nextTick(() => box.value?.scrollTo({ top: 9999, behavior: 'smooth' })))
</script>
<style scoped lang="scss">
  .try { display: flex; flex-direction: column; height: 100%; overflow: hidden; border-radius: 20px; :deep(.el-card__body) { display: flex; flex: 1; flex-direction: column; gap: 10px; min-height: 0; padding: 12px 14px; } }
  .hd { display: flex; align-items: center; justify-content: space-between; }
  .qs { display: flex; flex-wrap: wrap; gap: 6px; .q { cursor: pointer; } }
  .tk { display: flex; flex: 1; flex-direction: column; gap: 8px; min-height: 0; overflow: hidden auto; scrollbar-width: none; }
  /* 对话气泡：颜色取 Element Plus 的变量 */
  .b { width: fit-content; max-width: 90%; padding: 6px 10px; font-size: 13px; line-height: 1.55; white-space: pre-wrap; border-radius: 10px; color: var(--el-text-color-primary); background: var(--el-fill-color-light);
    &.me { align-self: flex-end; color: #fff; background: var(--el-color-primary); }
    &.ok { color: var(--el-color-success); background: var(--el-color-success-light-9); } }
  .dt { padding: 6px; }
  .hs { flex-shrink: 0; max-height: 150px; overflow: hidden auto; :deep(.el-table__row) { cursor: pointer; } :deep(.cur td) { background: var(--el-fill-color) !important; } }
</style>
