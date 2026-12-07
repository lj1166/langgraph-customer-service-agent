# 网页端

顾客聊天窗口、人工客服工作台、运行看板、流程画布（调试面板）。

基于开源中后台模板 [Art Design Pro](https://github.com/Daymychen/art-design-pro)（MIT，版权声明见本目录 `LICENSE`）改造，画布用 [Vue Flow](https://vueflow.dev/)。

```bash
npx -y pnpm@10 install
npx vite build      # 产出 dist/index.html，单文件、断网可双击打开
npx vite            # 开发模式
```

> 由后端打开（或开发时后端在跑）就走真流程（`src/demo/live.js`）；双击离线打开则用 `src/demo/` 里的演示引擎。
