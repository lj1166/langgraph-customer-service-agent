<!-- 左边：发一句试，看回应，等人时在这里替人选 -->
<template>
  <div class="try">
    <div class="hd"><b>试一句</b><ElPopover trigger="click" width="230" placement="bottom-end"><template #reference><a>办理接口：{{ ['正常', '没回音一次', '一直失败'][D.fault] }}</a></template><ElRadioGroup v-model="D.fault" size="small"><ElRadioButton :value="0">正常</ElRadioButton><ElRadioButton :value="1">没回音</ElRadioButton><ElRadioButton :value="2">一直失败</ElRadioButton></ElRadioGroup></ElPopover></div>
    <div class="in"><input id="tq" v-model="q" placeholder="像顾客那样说一句" @keyup.enter="send(q)" /><button data-act="run" @click="send(q)"><ArtSvgIcon icon="ri:play-fill" /></button></div>
    <div class="qs"><span v-for="x in QS" :key="x" @click="send(x)">{{ x }}</span></div>
    <div ref="box" class="tk">
      <div v-if="!r" class="no"><ArtSvgIcon icon="ri:bug-line" /><p>点一句，图就从头走一遍。<br />鼠标放到节点左边能打断点。</p></div>
      <template v-else>
        <div v-if="r.from" class="fk">从第 {{ r.from.no }} 次的第 {{ r.from.i + 1 }} 步改出来：{{ Object.entries(r.from.edit).map(([k, v]) => `${k}＝${v}`).join('，') || '没改值，只换了配置' }}</div>
        <div class="b me">{{ r.q }}</div>
        <template v-for="(s, i) in r.steps" :key="i"><div v-if="s.by !== undefined" class="b" :class="s.node === 'human' ? 'st' : 'me'">{{ s.by }}</div><div v-if="s.node === 'collect'" class="b ai">{{ s.put.回应[s.put.回应.length - 1] }}</div></template>
        <div v-if="r.wait" class="wt"><small>停在这里等{{ r.wait.who }}</small><p>{{ r.wait.text }}</p><button v-for="o in r.wait.opts" :key="o.v || o" @click="choose(r, o.v || o)">{{ o.t || o }}</button></div>
        <div v-if="r.st === 'pause'" class="ps">停在「{{ node(r.next)?.name }}」前面</div>
        <div v-if="r.st === 'run'" class="dt"><i></i><i></i><i></i></div>
      </template>
    </div>
    <div v-if="D.runs.length" class="hs"><small>跑过的</small><div v-for="x in D.runs" :key="x.id" :class="{ on: x.id === D.cur }" @click="((D.cur = x.id), (D.at = -1))"><em>{{ x.no }}</em><span>{{ x.q }}</span><i v-if="x.from">改 {{ x.from.no }}</i><u :class="x.st">{{ { done: '走完', wait: '等人', pause: '停住', run: '在走' }[x.st as 'done'] }}</u></div></div>
  </div>
</template>
<script setup lang="ts">
  import { D, curRun, tryRun, choose, node, stop } from '@/demo/graph.js'
  const QS = ['当时答应 120 平全覆盖，卧室没信号，我要退套装', '套装卧室没信号，能不能退？顺便改下密码', '无线口令换一下', '套装约上门安装', '帮我查订单 R2001', '朋友来了不想给密码']
  const q = ref(''), box = ref<HTMLElement>()
  const r = computed<any>(() => curRun())
  const send = (x: string) => { if (!x.trim()) return; if (r.value && r.value.st === 'run') stop(r.value); tryRun(x.trim()); q.value = '' }
  watch(() => [r.value?.steps.length, r.value?.st, D.cur], () => nextTick(() => box.value?.scrollTo({ top: 9999, behavior: 'smooth' })))
</script>
<style scoped lang="scss">
  .try { display: flex; flex-direction: column; height: 100%; padding: 16px 14px 12px; overflow: hidden; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 20px; }
  .hd { display: flex; align-items: center; justify-content: space-between; b { font-size: 15px; color: var(--art-gray-900); } a { font-size: 12px; color: var(--theme-color); cursor: pointer; } }
  .in { display: flex; gap: 6px; padding: 4px; margin-top: 11px; background: var(--art-gray-200); border-radius: 14px; input { flex: 1; min-width: 0; padding: 0 10px; font-size: 13px; color: var(--art-gray-900); background: none; border: 0; outline: 0; } button { display: grid; place-items: center; width: 34px; height: 34px; font-size: 17px; color: #fff; cursor: pointer; background: linear-gradient(135deg, #3f6df3, #7f9dff); border: 0; border-radius: 11px; } }
  .qs { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; span { max-width: 100%; padding: 4px 10px; overflow: hidden; font-size: 12px; color: var(--art-gray-700); text-overflow: ellipsis; white-space: nowrap; cursor: pointer; border: 1px solid var(--art-card-border); border-radius: 11px; &:hover { color: var(--theme-color); border-color: var(--theme-color); } } }
  .tk { display: flex; flex: 1; flex-direction: column; gap: 8px; min-height: 0; padding: 14px 2px 8px; margin-top: 12px; overflow: hidden auto; scrollbar-width: none; border-top: 1px solid var(--art-card-border); }
  .no { margin: auto; text-align: center; svg, :deep(svg) { font-size: 34px; color: var(--art-gray-400); } p { font-size: 12.5px; line-height: 1.8; color: var(--art-gray-600); } }
  .b { max-width: 88%; padding: 8px 12px; font-size: 13px; line-height: 1.55; border-radius: 14px; animation: up 0.3s; &.me { align-self: flex-end; color: #fff; background: #4f7bf7; border-bottom-right-radius: 4px; } &.ai { color: var(--art-gray-900); background: var(--art-gray-200); border-bottom-left-radius: 4px; } &.st { align-self: flex-end; color: #fff; background: #d9622b; } }
  .wt { padding: 11px 12px; background: color-mix(in srgb, #e0702f 9%, var(--default-box-color)); border: 1.5px solid color-mix(in srgb, #e0702f 45%, transparent); border-radius: 15px; animation: up 0.3s; small { color: #d9622b; } p { margin: 4px 0 9px; font-size: 13px; color: var(--art-gray-900); } button { padding: 5px 12px; margin: 0 6px 6px 0; font-size: 12.5px; color: var(--art-gray-900); cursor: pointer; background: var(--default-box-color); border: 1px solid color-mix(in srgb, #e0702f 45%, transparent); border-radius: 10px; &:hover { color: #fff; background: #d9622b; } } }
  .ps { align-self: center; padding: 4px 13px; font-size: 12px; color: #c62a2f; background: rgb(229 72 77 / 12%); border-radius: 11px; } .fk { padding: 7px 11px; font-size: 12px; line-height: 1.55; color: #6a4fd0; background: rgb(124 92 224 / 12%); border-radius: 12px; }
  .dt { display: flex; gap: 4px; padding: 6px; i { width: 6px; height: 6px; background: #4f7bf7; border-radius: 50%; animation: bk 1s infinite; &:nth-child(2) { animation-delay: 0.15s; } &:nth-child(3) { animation-delay: 0.3s; } } }
  .hs { flex-shrink: 0; max-height: 128px; padding-top: 9px; overflow: hidden auto; scrollbar-width: none; border-top: 1px solid var(--art-card-border); small { font-size: 11.5px; color: var(--art-gray-600); } > div { display: flex; gap: 7px; align-items: center; padding: 5px 7px; font-size: 12px; color: var(--art-gray-700); cursor: pointer; border-radius: 9px; &.on { background: var(--art-gray-200); } em { display: grid; flex-shrink: 0; place-items: center; width: 18px; height: 18px; font-size: 11px; font-style: normal; background: var(--art-gray-300); border-radius: 6px; } span { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } i { font-size: 11px; font-style: normal; color: #6a4fd0; white-space: nowrap; } u { font-size: 11px; color: #0e9283; text-decoration: none; white-space: nowrap; &.wait, &.pause { color: #d9622b; } } } }
  @keyframes up { from { opacity: 0; transform: translateY(8px); } } @keyframes bk { 50% { transform: translateY(-4px); } }
</style>
