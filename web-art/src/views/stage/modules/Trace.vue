<!-- 智能体实时过程 -->
<template>
  <div class="trace">
    <button class="dv" title="切到详细链路：每次调模型、查资料、调工具的原样输入输出和耗时（给开发者调试）" data-act="dev" @click="$emit('dev')"><ArtSvgIcon icon="ri:bug-line" />详细</button>
    <div class="orb" :class="{ busy: !!S.status }" data-orb><span></span><span></span><ArtSvgIcon icon="ri:sparkling-2-fill" /></div>
    <div class="tt">{{ S.status || (run ? (run.res ? '这一轮走完了' : '正在处理') : '等顾客开口') }}</div>
    <div v-if="run" class="q">{{ run.q }}</div>
    <div ref="box" class="ls">
      <TransitionGroup name="nd">
        <div v-for="(p, i) in run ? run.path : []" :key="run.id + i" class="nd" :class="[kind(p), { last: i == run.path.length - 1 && !run.res }]">
          <div class="ic"><i v-if="no(i)" class="no" :title="`第 ${no(i)} 步（和流程画布上的编号一致）`">{{ no(i) }}</i><ArtSvgIcon :icon="p.n == '客服' && p.k == '系统' ? 'ri:user-heart-line' : META[p.n]?.[0] || 'ri:circle-line'" /></div>
          <div class="tx"><b>{{ p.n }}</b><small>{{ p.d }}</small></div>
        </div>
      </TransitionGroup>
      <div v-if="run && run.res" class="res" :class="resCls">{{ run.res }}</div>
      <div v-if="!run" class="idle"><p>顾客说一句，这里会一步步亮出智能体做了什么。</p></div>
    </div>
    <div class="lg"><span class="模型"><i></i>模型判断</span><span class="代码"><i></i>系统把关</span><span class="人"><i></i>人来定</span></div>
  </div>
</template>
<script setup lang="ts">
  import { S } from '@/demo/ui.js'
  defineEmits(['dev'])
  const META: Record<string, [string, string]> = {
    记起顾客: ['ri:user-heart-line', '代码'], 意图识别: ['ri:mind-map', '模型'], 拆成几件事: ['ri:git-branch-line', '模型'], 缺参追问: ['ri:question-answer-line', '模型'], 知识检索: ['ri:book-open-line', '代码'], 换说法再找: ['ri:loop-left-line', '模型'],
    权限判定: ['ri:shield-keyhole-line', '代码'], 业务办理: ['ri:survey-line', '代码'], 提交办理: ['ri:send-plane-line', '代码'], 核实办成没有: ['ri:search-eye-line', '代码'], 异常兜底: ['ri:alarm-warning-line', '代码'], 自查: ['ri:checkbox-multiple-line', '模型'], 回应并记住: ['ri:chat-smile-3-line', '模型'], 人工交接: ['ri:hand-heart-line', '人'],
    // 真流程（LangGraph 六个节点）
    客服: ['ri:sparkling-2-line', '模型'], 系统把关: ['ri:shield-keyhole-line', '代码'], 回话核对: ['ri:checkbox-multiple-line', '代码'], 顾客确认: ['ri:checkbox-circle-line', '人'], 办理: ['ri:send-plane-line', '代码'], 人来定: ['ri:user-voice-line', '人']
  }
  const kind = (p: any) => (p.k === '模型' || p.k === '人' ? p.k : p.k === '拦下' ? '代码 拦' : p.k === '系统' ? '代码' : META[p.n]?.[1] || '代码')
  const run = computed(() => (S.runs[0] && S.runs[0].live ? S.runs[0] : null))
  // 第几步：同一个节点连着记的几条算一步，只在这一步的第一条上标号
  const nos = computed(() => { let k = 0; return (run.value?.path || []).map((p: any, i: number, a: any[]) => (i && a[i - 1].n === p.n ? 0 : ++k)) })
  const no = (i: number) => nos.value[i]
  const resCls = computed(() => (/已回答|已办好|已决定/.test(run.value.res) ? 'ok' : /没资料|拦下|出错/.test(run.value.res) ? 'no' : 'wait'))
  const box = ref<HTMLElement>()
  watch(() => run.value && run.value.path.length, () => nextTick(() => box.value?.scrollTo({ top: 9999, behavior: 'smooth' })))
</script>
<style scoped lang="scss">
  .dv { position: absolute; top: 12px; right: 12px; z-index: 2; display: flex; gap: 3px; align-items: center; padding: 3px 9px; font-size: 11.5px; color: var(--art-gray-600); cursor: pointer; background: var(--art-gray-100); border: 1px solid var(--art-card-border); border-radius: 9px; &:hover { color: var(--theme-color); border-color: var(--theme-color); } }
  .trace { position: relative; --m: #4f7bf7; --c: #12a594; --h: #ee7b3c; display: flex; flex-direction: column; align-items: center; height: 100%; padding: 22px 16px 14px; overflow: hidden; background: var(--default-box-color); border: 1px solid var(--art-card-border); border-radius: 22px; }
  .orb { position: relative; display: grid; flex-shrink: 0; place-items: center; width: 66px; height: 66px; font-size: 27px; color: #fff; background: radial-gradient(circle at 30% 25%, #9ec0ff, #4f7bf7 55%, #3656d8); border-radius: 50%; box-shadow: 0 14px 30px -10px #4f7bf7; animation: br 3.2s ease-in-out infinite; span { position: absolute; inset: 0; border: 2px solid #4f7bf7; border-radius: 50%; opacity: 0; } &.busy { animation-duration: 0.9s; span { animation: wv 1.5s infinite; &:nth-child(2) { animation-delay: 0.7s; } } } }
  .tt { margin-top: 13px; font-size: 14px; font-weight: 600; color: var(--art-gray-900); text-align: center; }
  .q { display: -webkit-box; max-width: 100%; padding: 5px 11px; margin-top: 8px; overflow: hidden; -webkit-line-clamp: 2; font-size: 12px; line-height: 1.5; color: var(--art-gray-700); text-align: center; background: var(--art-gray-200); border-radius: 11px; -webkit-box-orient: vertical; }
  .ls { flex: 1; width: 100%; min-height: 0; padding: 16px 2px 4px; overflow: hidden auto; scrollbar-width: none; &::-webkit-scrollbar { display: none; } }
  .nd { --k: var(--c); position: relative; display: flex; gap: 10px; padding-bottom: 14px; &.模型 { --k: var(--m); } &.人 { --k: var(--h); } &.拦 .ic { color: #fff; background: #d9622b; } &::before { position: absolute; top: 32px; bottom: -2px; left: 15px; width: 2px; content: ''; background: color-mix(in srgb, var(--k) 32%, transparent); } &:last-of-type::before { display: none; }
    .ic { position: relative; z-index: 1; display: grid; flex-shrink: 0; place-items: center; width: 32px; height: 32px; font-size: 16px; color: var(--k); background: color-mix(in srgb, var(--k) 13%, var(--default-box-color)); border-radius: 11px; } .tx { min-width: 0; padding-top: 1px; b { display: block; font-size: 13px; color: var(--art-gray-900); } small { display: block; font-size: 11.5px; line-height: 1.45; color: var(--art-gray-600); overflow-wrap: anywhere; } }
    .no { position: absolute; top: -6px; left: -6px; display: grid; place-items: center; min-width: 16px; height: 16px; padding: 0 3px; font-size: 10px; font-style: normal; font-weight: 700; line-height: 1; color: #fff; background: var(--k); border: 1.5px solid var(--default-box-color); border-radius: 8px; }
    &.last .ic { color: #fff; background: var(--k); box-shadow: 0 0 0 5px color-mix(in srgb, var(--k) 20%, transparent); animation: br 1s infinite; } }
  .res { width: max-content; max-width: 100%; padding: 5px 14px; margin: 2px auto 0; font-size: 12.5px; font-weight: 600; border-radius: 14px; animation: in 0.4s; &.ok { color: #0b6f63; background: #dcf5f0; } &.no { color: #9a3412; background: #ffe9dc; } &.wait { color: #2f55c9; background: #e6eeff; } }
  .idle p { padding: 20px 10px; margin: 0; font-size: 12.5px; line-height: 1.7; color: var(--art-gray-600); text-align: center; }
  .lg { display: flex; gap: 10px; padding-top: 10px; font-size: 11px; color: var(--art-gray-600); white-space: nowrap; span { display: flex; gap: 4px; align-items: center; } i { width: 8px; height: 8px; border-radius: 3px; } .模型 i { background: var(--m); } .代码 i { background: var(--c); } .人 i { background: var(--h); } }
  .nd-enter-active { transition: 0.45s cubic-bezier(0.2, 1.3, 0.4, 1); } .nd-enter-from { opacity: 0; transform: translateX(-16px); } .nd-leave-active { display: none; }
  @keyframes br { 50% { transform: scale(1.06); } }
  @keyframes wv { from { opacity: 0.7; } to { opacity: 0; transform: scale(1.75); } }
  @keyframes in { from { opacity: 0; transform: scale(0.8); } }
</style>
