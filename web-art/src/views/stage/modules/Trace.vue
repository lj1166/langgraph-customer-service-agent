<!-- 智能体实时过程 -->
<template>
  <ElCard class="trace" shadow="never">
    <ElButton class="dv" size="small" title="切到详细链路：每次调模型、查资料、调工具的原样输入输出和耗时（给开发者调试）" data-act="dev" @click="$emit('dev')"><ArtSvgIcon icon="ri:bug-line" />详细</ElButton>
    <ElAvatar class="orb" :class="{ busy: !!S.status }" data-orb :size="60" style="background: #4f7bf7"><ArtSvgIcon icon="ri:sparkling-2-fill" class="text-2xl" /></ElAvatar>
    <div class="tt">{{ S.status || (run ? (run.res ? '这一轮走完了' : '正在处理') : '等顾客开口') }}</div>
    <ElTag v-if="run" class="q" type="info" effect="plain">{{ run.q }}</ElTag>
    <div ref="box" class="ls">
      <ElTimeline v-if="run" class="tlv">
        <ElTimelineItem v-for="(p, i) in run.path" :key="run.id + i" class="nd" :class="[kind(p), { last: i == run.path.length - 1 && !run.res }]" :color="color(p)" :size="i == run.path.length - 1 && !run.res ? 'large' : 'normal'" :hollow="!(i == run.path.length - 1 && !run.res)">
          <div class="tx"><ElTag v-if="no(i)" class="no" size="small" effect="dark" round :color="color(p)" :title="`第 ${no(i)} 步（和流程画布上的编号一致）`">{{ no(i) }}</ElTag><ArtSvgIcon :icon="p.n == '客服' && p.k == '系统' ? 'ri:user-heart-line' : META[p.n]?.[0] || 'ri:circle-line'" :style="{ color: color(p) }" /><b>{{ p.n }}</b><ElText type="info" size="small" class="d">{{ p.d }}</ElText></div>
        </ElTimelineItem>
      </ElTimeline>
      <ElTag v-if="run && run.res" class="res" size="large" :type="resCls == 'ok' ? 'success' : resCls == 'no' ? 'danger' : 'primary'" :class="resCls">{{ run.res }}</ElTag>
      <ElEmpty v-if="!run" class="idle" :image-size="48" description="顾客说一句，这里会一步步亮出智能体做了什么。" />
    </div>
    <div class="lg"><ElTag size="small" effect="dark" color="#4f7bf7">模型判断</ElTag><ElTag size="small" effect="dark" color="#12a594">系统把关</ElTag><ElTag size="small" effect="dark" color="#e0702f">人来定</ElTag></div>
  </ElCard>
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
  const KC: Record<string, string> = { 模型: '#4f7bf7', 人: '#e0702f', 代码: '#12a594', 拦: '#d9622b' }
  const color = (p: any) => (kind(p).includes('拦') ? KC.拦 : KC[kind(p)])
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
  .trace { height: 100%; overflow: hidden; border-radius: 22px; :deep(.el-card__body) { position: relative; display: flex; flex-direction: column; align-items: center; height: 100%; padding: 20px 16px 12px; } }
  .dv { position: absolute; top: 10px; right: 10px; z-index: 2; }
  .orb { flex-shrink: 0; animation: br 3.2s ease-in-out infinite; &.busy { animation-duration: 0.9s; } }
  .tt { margin-top: 12px; font-size: 14px; font-weight: 600; text-align: center; }
  .q { display: -webkit-box; max-width: 100%; height: auto; margin-top: 8px; overflow: hidden; -webkit-line-clamp: 2; line-height: 1.5; text-align: center; white-space: normal; -webkit-box-orient: vertical; }
  .ls { flex: 1; width: 100%; min-height: 0; padding: 14px 2px 4px; overflow: hidden auto; scrollbar-width: none; &::-webkit-scrollbar { display: none; } }
  .tlv { padding-left: 2px; }
  .nd { animation: in 0.4s; .tx { display: flex; flex-wrap: wrap; gap: 2px 6px; align-items: center; } .d { flex-basis: 100%; overflow-wrap: anywhere; } .no { height: 16px; padding: 0 5px; } }
  .res { display: flex; width: max-content; max-width: 100%; margin: 2px auto 0; animation: in 0.4s; }
  .lg { display: flex; gap: 6px; padding-top: 10px; }
  @keyframes br { 50% { transform: scale(1.06); } }
  @keyframes in { from { opacity: 0; transform: translateX(-12px); } }
</style>
