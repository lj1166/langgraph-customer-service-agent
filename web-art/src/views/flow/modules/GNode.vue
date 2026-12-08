<!-- 图上的一个节点 -->
<template>
  <div class="gn" :class="[data.n.kind, data.st, { sel: data.sel, off: data.off, dim: data.dim }]" :data-node="data.n.id">
    <Handle v-for="h in HS" :id="h[0]" :key="h[0] + h[1]" :type="h[1]" :position="h[2]" :connectable="false" />
    <button v-if="data.canBp" class="bp" :class="{ on: data.bp }" :title="data.bp ? '取消断点' : '走到这里停下'" @click.stop="data.toggle(data.n.id)"></button>
    <span class="ic"><ArtSvgIcon :icon="data.n.icon" /></span>
    <span class="tx"><b>{{ data.n.name }}</b><small>{{ data.sub }}</small></span>
    <i v-if="data.n.lock" class="lk" title="底线，关不掉"><ArtSvgIcon icon="ri:lock-2-fill" /></i>
    <em v-if="data.num" :key="data.num">{{ data.num }}</em>
    <span v-if="data.seq && data.seq.length" class="sq" :title="`第 ${data.seq.join('、')} 步走到这里`"><i v-for="k in data.seq.slice(-4)" :key="k" :class="{ on: k === data.cur }">{{ k }}</i><i v-if="data.seq.length > 4" class="more">+{{ data.seq.length - 4 }}</i></span>
  </div>
</template>
<script setup lang="ts">
  import { Handle, Position } from '@vue-flow/core'
  defineProps<{ data: any }>()
  const P: any = { t: Position.Top, b: Position.Bottom, l: Position.Left, r: Position.Right }
  const HS = ['t', 'b', 'l', 'r'].flatMap((k) => [['s' + k, 'source', P[k]], ['t' + k, 'target', P[k]]]) as any
</script>
<style scoped lang="scss">
  .gn { --k: #12a594; position: relative; display: flex; gap: 8px; align-items: center; width: 164px; height: 66px; padding: 0 9px; margin: -2px; cursor: pointer; background: var(--default-box-color); border: 1.5px solid var(--art-card-border); border-radius: 16px; box-shadow: 0 6px 18px -12px rgb(30 50 110 / 40%); transition: border-color 0.25s, box-shadow 0.25s, opacity 0.25s, transform 0.25s; &.模型 { --k: #4f7bf7; } &.人 { --k: #e0702f; }
    .ic { display: grid; flex-shrink: 0; place-items: center; width: 36px; height: 36px; font-size: 18px; color: var(--k); background: color-mix(in srgb, var(--k) 14%, var(--default-box-color)); border-radius: 12px; transition: 0.25s; }
    .tx { flex: 1; min-width: 0; b { display: block; font-size: 15px; line-height: 1.35; color: var(--art-gray-900); white-space: nowrap; } small { display: block; overflow: hidden; font-size: 12.5px; line-height: 1.4; color: var(--art-gray-600); text-overflow: ellipsis; white-space: nowrap; } }
    .lk { position: absolute; top: -8px; right: 12px; display: grid; place-items: center; width: 18px; height: 18px; font-size: 11px; color: #fff; background: #5b6785; border-radius: 50%; }
    em { position: absolute; right: -9px; bottom: -8px; display: grid; place-items: center; min-width: 21px; height: 21px; padding: 0 6px; font-size: 11.5px; font-style: normal; font-weight: 700; color: #fff; background: var(--k); border: 2px solid var(--default-box-color); border-radius: 11px; animation: pop 0.35s; }
    .sq { position: absolute; top: -11px; left: 10px; display: flex; gap: 3px; i { display: grid; place-items: center; min-width: 20px; height: 20px; padding: 0 5px; font-size: 11.5px; font-style: normal; font-weight: 700; color: #fff; background: var(--k); border: 2px solid var(--default-box-color); border-radius: 10px; animation: pop 0.35s; &.on { box-shadow: 0 0 0 3px color-mix(in srgb, var(--k) 35%, transparent); transform: scale(1.12); } &.more { color: var(--art-gray-700); background: var(--art-gray-200); } } }
    .bp { position: absolute; top: 50%; left: -8px; z-index: 5; width: 15px; height: 15px; padding: 0; margin-top: -7.5px; cursor: pointer; background: #fff; border: 2px solid #e5484d; border-radius: 50%; opacity: 0; transition: 0.15s; &.on { background: #e5484d; opacity: 1; box-shadow: 0 0 0 4px rgb(229 72 77 / 22%); } }
    &:hover { transform: translateY(-2px); .bp { opacity: 1; } }
    &.done { border-color: color-mix(in srgb, var(--k) 70%, transparent); }
    &.hot { border-color: var(--k); box-shadow: 0 0 0 6px color-mix(in srgb, var(--k) 20%, transparent), 0 16px 34px -12px var(--k); .ic { color: #fff; background: var(--k); animation: br 0.8s infinite; } }
    &.wait { border-color: #e0702f; box-shadow: 0 0 0 6px rgb(224 112 47 / 18%); animation: wt 1.4s infinite; .ic { color: #fff; background: #e0702f; } }
    &.stopat { border-color: #e5484d; box-shadow: 0 0 0 6px rgb(229 72 77 / 16%); }
    &.sel { border-color: var(--theme-color); outline: 2.5px solid var(--theme-color); outline-offset: 3px; }
    &.dim { opacity: 0.52; } &.off { background: transparent; border-style: dashed; opacity: 0.5; .ic { filter: grayscale(1); } } }
  :deep(.vue-flow__handle) { width: 1px; min-width: 0; height: 1px; min-height: 0; pointer-events: none; background: transparent; border: 0; }
  @keyframes br { 50% { transform: scale(1.1); } }
  @keyframes wt { 50% { box-shadow: 0 0 0 11px rgb(224 112 47 / 8%); } }
  @keyframes pop { from { transform: scale(0); } 60% { transform: scale(1.3); } }
</style>
