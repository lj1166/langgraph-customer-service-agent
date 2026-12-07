<!-- 路由器设置页（自制示意界面，用作知识里的截图） -->
<template>
  <div class="shot" :class="{ big }" @click="$emit('zoom')">
    <div class="sbar"><i></i><i></i><i></i><span>{{ s == 'led' ? '路由器背面' : s == 'place' ? '摆放示意' : '192.168.8.1 路由器设置' }}</span></div>
    <div v-if="s == 'login'" class="sbody"><div class="slogin"><b>路由器登录</b><div class="inp" :class="h('pwd')">管理密码</div><div class="btn" :class="h('in')">登录</div></div></div>
    <div v-else-if="s == 'led'" class="sbody led"><div class="box"><span class="lamp" :class="h('lamp')">指示灯</span><span :class="h('wan')">WAN</span><span>LAN1</span><span>LAN2</span><span :class="h('power')">电源</span></div></div>
    <div v-else-if="s == 'place'" class="sbody place"><div class="rm"><b>客厅</b><span class="dot">主路由</span></div><div class="rm"><b>过道</b><span class="dot" :class="h('sub')">子路由</span></div><div class="rm"><b>卧室</b></div></div>
    <div v-else class="sbody">
      <div class="smenu"><div>网络状态</div><div :class="[h('m-wifi'), { on: s == 'wifi' }]">无线设置</div><div :class="[h('m-guest'), { on: s == 'guest' }]">访客网络</div><div>系统</div></div>
      <div v-if="s == 'home'" class="spage"><b>网络状态</b><div class="row">宽带<em>已连接</em></div><div class="row" :class="h('mesh')">组网状态<em>良好</em></div><div class="row">在线设备<em>6 台</em></div></div>
      <div v-else-if="s == 'wifi'" class="spage"><b>无线设置</b><div class="row">名称<span class="inp">Home-5G</span></div><div class="row">无线密码<span class="inp" :class="h('wpwd')">••••••••</span></div><div class="btn" :class="h('save')">保存</div></div>
      <div v-else class="spage"><b>访客网络</b><div class="row">开启<span class="sw" :class="h('sw')"></span></div><div class="row">访客名称<span class="inp">Home-Guest</span></div><div class="btn" :class="h('save')">保存</div></div>
    </div>
  </div>
</template>
<script setup lang="ts">
  const props = defineProps<{ s: string; b: string; big?: boolean }>()
  defineEmits(['zoom'])
  const h = (k: string) => (props.b === k ? 'hl' : '')
</script>
<style scoped lang="scss">
  .shot { overflow: hidden; font-size: 12px; color: #31454c; cursor: zoom-in; background: #fff; border: 1px solid #d5def0; border-radius: 10px;
    .sbar { display: flex; gap: 4px; align-items: center; padding: 5px 9px; background: #eef2fb; i { width: 7px; height: 7px; background: #c3cfe8; border-radius: 50%; } span { margin-left: 8px; color: #6b7894; } }
    .sbody { display: flex; min-height: 122px; } .smenu { width: 78px; padding: 6px 0; background: #f6f8fd; div { padding: 5px 9px; } .on { color: #4f7bf7; background: #fff; } }
    .spage { flex: 1; padding: 9px 11px; .row { display: flex; justify-content: space-between; padding: 4px 0; } em { font-style: normal; color: #0e8b7c; } }
    .inp { padding: 1px 9px; color: #7b88a3; background: #fff; border: 1px solid #d5def0; border-radius: 4px; } .btn { display: inline-block; padding: 3px 15px; margin-top: 5px; color: #fff; background: #4f7bf7; border-radius: 5px; }
    .slogin { display: flex; flex-direction: column; gap: 7px; align-items: center; padding: 10px; margin: auto; } .sw { width: 30px; height: 16px; background: #4f7bf7; border-radius: 8px; }
    .led { align-items: center; justify-content: center; background: #f3f6fc; .box { display: flex; gap: 7px; padding: 20px 12px; color: #fff; background: #2b3550; border-radius: 9px; } span { padding: 5px 6px; background: #47536f; border-radius: 4px; } .lamp { background: #b23b34; } }
    .rm { flex: 1; min-height: 122px; padding: 8px; border-right: 3px solid #b4c2df; &:last-child { border: 0; } } .dot { display: block; width: max-content; padding: 2px 9px; margin: 18px auto 0; color: #fff; background: #4f7bf7; border-radius: 12px; }
    .hl { position: relative; border-radius: 4px; outline: 2.5px solid #e0451f !important; outline-offset: 2px; animation: ring 1.4s ease-in-out infinite; }
  }
  .big { font-size: 17px; .sbody { min-height: 260px; } .smenu { width: 150px; } }
  @keyframes ring { 50% { outline-offset: 5px; outline-color: #e0451f88; } }
</style>
