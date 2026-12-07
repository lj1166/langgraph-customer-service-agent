// 接真后端的浏览器自测：顾客窗口 + 人工客服台走真 LangGraph 流程
// 用法：先启动后端（它同时提供网页），再 node test/live.cjs <chromium路径> <截图目录> [网址]
const { chromium } = require(process.env.PW_CORE || 'playwright-core')
const [, , ex, out, U = 'http://127.0.0.1:18731/'] = process.argv
let pass = 0, bad = []
const ck = (n, c) => { c ? pass++ : bad.push(n); console.log((c ? '  ✓ ' : '  ✗ ') + n) }
;(async () => {
  const b = await chromium.launch({ executablePath: ex })
  const cx = await b.newContext({ viewport: { width: 1600, height: 900 }, timezoneId: 'Asia/Shanghai' })
  await cx.addInitScript(() => { if (sessionStorage.x) return; sessionStorage.x = 1; localStorage.setItem('sys-version', '3.0.2'); localStorage.setItem('sys-v3.0.2-user', JSON.stringify({ language: 'zh', isLogin: true, isLock: false, info: {}, searchHistory: [], accessToken: 'x', refreshToken: 'y' })) })
  const p = await cx.newPage()
  const errs = []; p.on('pageerror', (e) => errs.push(e.message))
  const until = async (f, ms = 20000) => { const t = Date.now(); while (Date.now() - t < ms) { if (await p.evaluate(f).catch(() => false)) return true; await p.waitForTimeout(250) } return false }
  const txt = (sel) => p.evaluate((s) => [...document.querySelectorAll(s)].map((e) => e.innerText).join('\n'), sel)
  const say = async (t) => { await p.fill('#say', t); await p.press('#say', 'Enter') }
  // 真模型有时直接转人工，有时先问“要不要转人工”：后一种就点一下“转人工”
  const relayed = async () => {
    const t = Date.now()
    while (Date.now() - t < 60000) {
      const st = await p.evaluate(() => ({ busy: !!document.querySelector('.phone .think'), relay: [...document.querySelectorAll('[data-act=relay]')].length, ask: [...document.querySelectorAll('.phone .acts button')].filter((b) => b.innerText.trim() === '转人工' && !b.disabled).length }))
      if (!st.busy && st.relay) return true
      if (!st.busy && st.ask) { await p.locator('.phone .acts button', { hasText: '转人工' }).last().click(); await p.waitForTimeout(500) }
      await p.waitForTimeout(400)
    }
    return false
  }
  await p.goto(U + '#/stage'); await p.waitForTimeout(2500)
  await p.getByRole('button', { name: '从头开始' }).click(); await p.waitForTimeout(1200)

  console.log('■ 问用法：走真流程，过程栏亮出六步里的节点')
  await say('密码忘了怎么改')
  ck('回复出来了，带依据', await until(() => /产品手册第 8 页/.test(document.querySelector('.phone').innerText)))
  const tr = await txt('.trace')
  ck('过程栏有 客服 → 系统把关 → 回话核对', /客服/.test(tr) && /系统把关/.test(tr) && /回话核对/.test(tr))
  ck('能对上带图步骤', (await p.locator('.phone .sp').count()) >= 1)
  await p.screenshot({ path: `${out}/live-1.png` })

  console.log('■ 点订单上的“退货”：确认卡 → 确认 → 办好')
  await p.locator('.phone .oc').first().getByRole('button', { name: '退货' }).click()
  ck('出确认卡，金额 299 元', await until(() => [...document.querySelectorAll('.phone .b.card')].some((e) => /确认退货/.test(e.innerText) && /299 元/.test(e.innerText))))
  await p.locator('.phone button', { hasText: '确认办理' }).last().click()
  ck('办好，有退货单号', await until(() => /退货已办好[\s\S]*TH\d{4}/.test(document.querySelector('.phone').innerText)))
  await p.screenshot({ path: `${out}/live-2.png` })

  console.log('■ 查别人的订单：拦下')
  await say('帮我查订单 R2001')
  ck('拦下，说没有这一单', await until(() => /R2001[\s\S]*(没有|没查到|无法)/.test(document.querySelector('.phone').innerText)))

  console.log('■ 超期退货：交接卡 → 转过去 → 人工台决定 → 顾客看到结果')
  await say('全屋套装我要退货')
  ck('顾客看到“我这样转告，对吗”', await relayed())
  await p.locator('[data-act=relay]').last().click()
  ck('人工台出现这张卡，处理中', await until(() => /是否破例退货/.test(document.querySelector('.desk')?.innerText || '') && /处理中/.test(document.querySelector('.desk').innerText), 20000))
  ck('事实由系统填：签收 10 天，1299 元', /签收 10 天，1299 元/.test(await txt('.desk')))
  ck('顾客那边看到“客服正在看”', await until(() => /客服正在看/.test(document.querySelector('.phone').innerText)))
  await p.locator('.desk .opts').getByRole('button', { name: '同意退货', exact: true }).click()
  await p.getByRole('button', { name: '确认并发给顾客' }).click()
  ck('顾客看到处理结果和退货单号', await until(() => /处理结果：同意退货[\s\S]*退货已办好/.test(document.querySelector('.phone').innerText)))
  await p.waitForTimeout(800)
  await p.screenshot({ path: `${out}/live-3.png` })

  console.log('■ 发指示灯照片：AI 看图，按资料作答，标“仅供参考”')
  const F = (n) => require('path').resolve(__dirname, 'fixtures', n)
  await p.setInputFiles('#pick', F('light.jpg'))
  await until(() => document.querySelectorAll('.att .th').length === 1 && !document.querySelector('.att .ld'))
  await p.click('.pf .inp > button')
  ck('顾客消息里有这张图', await until(() => [...document.querySelectorAll('.phone .me .md img')].some((i) => /\/files\//.test(i.src))))
  ck('图下标出 AI 看图结果和“仅供参考”', await until(() => /AI 看图：[\s\S]*红[\s\S]*仅供参考/.test(document.querySelector('.phone').innerText), 40000))
  ck('按资料作答（网线 / WAN 口 / 光猫）', await until(() => { const a = [...document.querySelectorAll('.phone .m.ai')].pop(); return a && /网线|WAN|光猫/.test(a.innerText) }, 40000))
  ck('过程栏有“看图”这一步', /看图/.test(await txt('.trace')))
  await p.screenshot({ path: `${out}/live-4.png` })

  console.log('■ 发视频＋找人工：交接卡带上图和视频，人工点开能看')
  await p.setInputFiles('#pick', F('light.webm'))
  await until(() => !document.querySelector('.att .ld'))
  await p.fill('#say', '灯一直这样闪，我要找人工')
  await p.click('.pf .inp > button')
  ck('出交接卡', await relayed())
  await p.locator('[data-act=relay]').last().click()
  ck('人工台事实里有图和视频', await until(() => { const d = document.querySelector('.desk'); return d && d.querySelector('.fr .mm img') && d.querySelector('.fr .mm .vd') }, 10000))
  await p.locator('.desk .fr .mm .vd').first().click()
  ck('点开能播视频', await until(() => !!document.querySelector('.el-dialog video'), 5000))
  await p.waitForTimeout(600)
  await p.screenshot({ path: `${out}/live-5.png` })
  await p.keyboard.press('Escape')

  console.log('■ 页面没报错')
  ck('没有脚本错误', errs.length === 0)
  console.log(`\n通过 ${pass} 不符 ${JSON.stringify(bad)} 报错 ${JSON.stringify(errs.slice(0, 3))}`)
  await b.close()
})().catch((e) => { console.log('出错', e.message); process.exit(1) })
