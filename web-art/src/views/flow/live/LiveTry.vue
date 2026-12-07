<!-- 左边：像顾客那样说一句，图从头走一遍；停在确认卡时在这里替顾客点 -->
<template>
  <div class="try">
    <div class="hd"><b>试一句</b><ElPopover trigger="click" width="230" placement="bottom-end"><template #reference><a>办理接口：{{ ['正常', '没回音一次', '一直失败'][L.fault] }}</a></template><ElRadioGroup v-model="L.fault" size="small"><ElRadioButton :value="0">正常</ElRadioButton><ElRadioButton :value="1">没回音</ElRadioButton><ElRadioButton :value="2">一直失败</ElRadioButton></ElRadioGroup></ElPopover></div>
    <small class="sb">用一份复制的数据跑，不会改到顾客的订单，也不会进人工台</small>
    <div class="in"><input id="tq" v-model="q" placeholder="像顾客那样说一句" @keyup.enter="send(q)" /><button data-act="run" :disabled="r && r.st === 'run'" @click="send(q)"><ArtSvgIcon icon="ri:play-fill" /></button></div>
    <div class="qs"><span v-for="x in QS" :key="x" @click="send(x)">{{ x }}</span></div>
    <div ref="box" class="tk">
      <div v-if="!r" class="no"><ArtSvgIcon icon="ri:bug-line" /><p>点一句，图就从头走一遍。<br />鼠标放到节点左边能打断点。</p></div>
      <template v-else>
        <div v-if="r.from" class="fk">回到第 {{ r.from.i + 1 }} 步之前{{ r.from.text == null ? '，原样重跑' : '，把当时最后一条改成：' + r.from.text }}</div>
        <div class="b me">{{ r.q }}</div>
        <template v-for="m in r.messages.slice(1)" :key="m.id">
          <div v-if="m.who === 'me'" class="b me">{{ m.text || '［图片］' }}</div>
          <div v-else-if="m.card?.type === 'relay'" class="b ai"><ArtSvgIcon icon="ri:file-list-3-line" /> {{ m.text }}（整理了交接卡）</div>
          <div v-else-if="m.card?.type === 'result'" class="b ok"><ArtSvgIcon icon="ri:checkbox-circle-fill" /> {{ m.card.title }}，单号 {{ m.card.no }}</div>
          <div v-else class="b ai">{{ m.text }}</div>
        </template>
        <div v-if="r.waiting" class="wt"><small>停在这里，等顾客点确认卡</small><p><b>{{ r.waiting.card.title }}</b><template v-for="x in r.waiting.card.rows" :key="x[0]"><br />{{ x[0] }}：{{ x[1] }}</template></p><button data-act="ok" @click="go(r, { ok: true })">替顾客点“确认办理”</button><button @click="go(r, { ok: false })">先不办</button></div>
        <div v-if="r.st === 'pause'" class="ps">停在「{{ node(r.next[0]).name }}」前面，点下面的“继续”或“走一步”</div>
        <div v-if="r.st === 'run'" class="dt"><i></i><i></i><i></i></div>
        <div v-if="r.err" class="er">出错：{{ r.err }}</div>
      </template>
    </div>
    <div v-if="L.runs.length" class="hs"><small>跑过的</small><div v-for="x in L.runs" :key="x.no" :class="{ on: x.id === L.cur }" @click="((L.cur = x.id), (L.at = -1))"><em>{{ x.no }}</em><span>{{ x.q }}</span><i v-if="x.from">改过</i><u :class="x.st">{{ { done: '走完', wait: '等人', pause: '停住', run: '在走' }[x.st as 'done'] }}</u></div></div>
  </div>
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
  .try { display: flex; flex-direction: column; height: 100%; padding: 16px 14px 12px; overflow: hidden; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 20px; }
  .hd { display: flex; align-items: center; justify-content: space-between; b { font-size: 15px; color: var(--art-gray-900); } a { font-size: 12px; color: var(--theme-color); cursor: pointer; } }
  .sb { margin-top: 4px; font-size: 11.5px; color: var(--art-gray-500); }
  .in { display: flex; gap: 6px; padding: 4px; margin-top: 10px; background: var(--art-gray-200); border-radius: 14px; input { flex: 1; min-width: 0; padding: 0 10px; font-size: 13px; color: var(--art-gray-900); background: none; border: 0; outline: 0; } button { display: grid; place-items: center; width: 34px; height: 34px; font-size: 17px; color: #fff; cursor: pointer; background: linear-gradient(135deg, #4f7bf7, #7b9bff); border: 0; border-radius: 11px; &:disabled { opacity: 0.5; cursor: default; } } }
  .qs { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; span { max-width: 100%; padding: 4px 10px; overflow: hidden; font-size: 12px; color: var(--art-gray-700); text-overflow: ellipsis; white-space: nowrap; cursor: pointer; border: 1px solid var(--art-card-border); border-radius: 11px; &:hover { color: var(--theme-color); border-color: var(--theme-color); } } }
  .tk { display: flex; flex: 1; flex-direction: column; gap: 8px; min-height: 0; padding: 14px 2px 8px; margin-top: 12px; overflow: hidden auto; scrollbar-width: none; border-top: 1px solid var(--art-card-border); }
  .no { margin: auto; text-align: center; :deep(svg) { font-size: 34px; color: var(--art-gray-400); } p { font-size: 12.5px; line-height: 1.8; color: var(--art-gray-600); } }
  .b { max-width: 90%; padding: 8px 12px; font-size: 13px; line-height: 1.55; white-space: pre-wrap; border-radius: 14px; animation: up 0.3s; &.me { align-self: flex-end; color: #fff; background: #4f7bf7; border-bottom-right-radius: 4px; } &.ai { align-self: flex-start; color: var(--art-gray-900); background: var(--art-gray-200); border-bottom-left-radius: 4px; } &.ok { align-self: flex-start; color: #0b7a6d; background: rgb(18 165 148 / 13%); } }
  .wt { padding: 11px 12px; background: color-mix(in srgb, #e0702f 9%, var(--default-box-color)); border: 1.5px solid color-mix(in srgb, #e0702f 45%, transparent); border-radius: 15px; animation: up 0.3s; small { color: #d9622b; } p { margin: 4px 0 9px; font-size: 13px; line-height: 1.6; color: var(--art-gray-900); } button { padding: 5px 12px; margin: 0 6px 6px 0; font-size: 12.5px; color: var(--art-gray-900); cursor: pointer; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 10px; &:first-of-type { color: #fff; background: #e0702f; border-color: #e0702f; } } }
  .ps { align-self: center; padding: 4px 13px; font-size: 12px; color: #c62a2f; text-align: center; background: rgb(229 72 77 / 12%); border-radius: 11px; } .fk { padding: 7px 11px; font-size: 12px; line-height: 1.55; color: #6a4fd0; background: rgb(124 92 224 / 12%); border-radius: 12px; }
  .er { padding: 7px 11px; font-size: 12px; color: #c62a2f; background: rgb(229 72 77 / 10%); border-radius: 12px; }
  .dt { display: flex; gap: 4px; padding: 6px; i { width: 6px; height: 6px; background: #4f7bf7; border-radius: 50%; animation: bk 1s infinite; &:nth-child(2) { animation-delay: 0.15s; } &:nth-child(3) { animation-delay: 0.3s; } } }
  .hs { flex-shrink: 0; max-height: 128px; padding-top: 9px; overflow: hidden auto; scrollbar-width: none; border-top: 1px solid var(--art-card-border); small { font-size: 11.5px; color: var(--art-gray-600); } > div { display: flex; gap: 7px; align-items: center; padding: 5px 7px; font-size: 12px; color: var(--art-gray-700); cursor: pointer; border-radius: 9px; &.on { background: var(--art-gray-200); } em { font-style: normal; color: var(--art-gray-500); } span { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } i { font-size: 11px; font-style: normal; color: #6a4fd0; } u { font-size: 11px; text-decoration: none; color: var(--art-gray-500); &.wait, &.pause { color: #d9622b; } } } }
  @keyframes up { from { opacity: 0; transform: translateY(8px); } } @keyframes bk { 50% { transform: translateY(-4px); } }
</style>
