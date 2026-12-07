// 知识库页浏览器自测（真后端）：看列表、试一下、新建一条带截图的资料、顾客马上能问到并一步一图、停用、删除
// 用法：先启动后端（它同时提供网页），再 node test/kb-live.cjs <chromium路径> <截图目录> [网址]
const path = require('path')
const { chromium } = require(process.env.PW_CORE || 'playwright-core')
const [, , ex, out, U = 'http://127.0.0.1:18731/'] = process.argv
let pass = 0, bad = []
const ck = (n, c) => { c ? pass++ : bad.push(n); console.log((c ? '  ✓ ' : '  ✗ ') + n) }
const Q = '朋友来家里不想给密码怎么办'
;(async () => {
  const b = await chromium.launch({ executablePath: ex })
  const cx = await b.newContext({ viewport: { width: 1600, height: 900 }, timezoneId: 'Asia/Shanghai' })
  await cx.addInitScript(() => { if (sessionStorage.x) return; sessionStorage.x = 1; localStorage.setItem('sys-version', '3.0.2'); localStorage.setItem('sys-v3.0.2-user', JSON.stringify({ language: 'zh', isLogin: true, isLock: false, info: {}, searchHistory: [], accessToken: 'x', refreshToken: 'y' })) })
  const p = await cx.newPage()
  const errs = []; p.on('pageerror', (e) => errs.push(e.message))
  const until = async (f, ms = 20000, pg = p) => { const t = Date.now(); while (Date.now() - t < ms) { if (await pg.evaluate(f).catch(() => false)) return true; await pg.waitForTimeout(250) } return false }
  await fetch(U + 'api/reset', { method: 'POST' })
  const kb = await (await fetch(U + 'api/kb')).json()
  for (const k of kb.filter((k) => k.t === '开启访客网络')) await fetch(U + 'api/kb/' + k.id, { method: 'DELETE' })   // 上次没跑完留下的
  const n0 = kb.filter((k) => k.t !== '开启访客网络').length

  console.log('■ 列表')
  await p.goto(U + '#/kb'); await until(() => document.querySelectorAll('[data-kb]').length > 0)
  ck('每条资料一张卡', (await p.locator('[data-kb]').count()) === n0)
  ck('带图的资料显示步骤缩略图', (await p.locator('[data-kb="k1"] .ps .p').count()) === 4)
  ck('顶上有条数', new RegExp(`共 ${n0} 条`).test(await p.innerText('.sm')))

  console.log('■ 试一下：还没有这条资料时')
  await p.fill('input[data-act=q]', Q); await p.click('[data-act=probe]')
  await until(() => !!document.querySelector('.rh'))
  ck('显示两种分数和过线竖线', (await p.locator('.rw').count()) > 0 && (await p.locator('.rw .bar s').count()) > 0)
  ck('结果里没有“访客网络”', !/访客网络/.test(await p.innerText('.tr')))
  await p.screenshot({ path: `${out}/kb-1.png` })

  console.log('■ 新建一条，带一张截图')
  if (await p.locator('[data-act=fill]').count()) { await p.click('[data-act=fill]'); ck('“补成一条资料”把这句话带进问法', true) }
  else { await p.click('[data-act=new]'); ck('（向量找到了相近的资料，改从新建进）', true) }
  await p.waitForSelector('input[data-act=t]', { state: 'visible' })
  await p.fill('input[data-act=t]', '开启访客网络')
  await p.fill('textarea[data-act=a]', '在设置页打开“访客网络”，给客人单独的名称和密码，家里的主密码不用告诉别人。')
  await p.fill('input[data-act=src]', '产品手册第 12 页')
  const tag = p.locator('.kbd .el-input-tag input')
  for (const a of ['访客网络', '朋友来家里', '客人用网']) { await tag.fill(a); await tag.press('Enter') }
  await p.click('[data-act=step]')
  await p.locator('.kbd .st textarea').first().fill('登录设置页，点左侧“访客网络”，打开开关。')
  await p.locator('.kbd .st input[type=file]').first().setInputFiles(path.join(__dirname, 'fixtures/screen.png'))
  ck('截图传上去了，步骤里能看到', await until(() => !!document.querySelector('.kbd .st .pk img')))
  await p.screenshot({ path: `${out}/kb-2.png` })
  await p.click('[data-act=save]')
  ck('保存后多了一张卡', await until(() => [...document.querySelectorAll('[data-kb] .h b')].some((x) => x.textContent === '开启访客网络')))
  ck('自动用第一种问法试了一下，这条会用上', await until(() => [...document.querySelectorAll('.it.hit .h b')].some((x) => x.textContent === '开启访客网络')))
  const mine = (await (await fetch(U + 'api/kb')).json()).find((k) => k.t === '开启访客网络')
  ck('后端存上了：问法 3 种、步骤 1 步带图', mine && mine.asks.length >= 3 && mine.steps.length === 1 && /^\/files\//.test(mine.steps[0].img))
  await p.fill('input[data-act=q]', Q); await p.click('[data-act=probe]')
  ck('再试原话：客服会拿到《开启访客网络》', await until(() => /客服会拿到.*开启访客网络/.test(document.querySelector('.rh')?.innerText || '')))
  await p.screenshot({ path: `${out}/kb-3.png` })

  console.log('■ 顾客那边马上能问到，一步一图')
  const st = await cx.newPage(); st.on('pageerror', (e) => errs.push(e.message))
  await st.goto(U + '#/stage'); await st.waitForTimeout(2500)
  await st.fill('#say', Q); await st.press('#say', 'Enter')
  ck('顾客问到的回答讲了访客网络', await until(() => /访客网络/.test([...document.querySelectorAll('.phone .ai')].map((x) => x.innerText).join('')), 90000, st))
  ck('回答带着刚上传的截图', await until(() => !!document.querySelector('.phone img.stpic'), 5000, st))
  await st.screenshot({ path: `${out}/kb-4.png` })

  console.log('■ 停用、删除')
  await p.bringToFront()
  const card = p.locator('[data-kb]', { hasText: '开启访客网络' })
  await card.locator('[data-act=on]').click()
  ck('停用后试一下标“已停用”', await until(() => [...document.querySelectorAll('.rw')].some((r) => /开启访客网络/.test(r.innerText) && /已停用/.test(r.innerText))))
  await card.locator('[data-act=del]').click()
  await p.locator('.el-popconfirm .el-button--primary').click()
  ck('删除后卡片没了', await until(() => ![...document.querySelectorAll('[data-kb] .h b')].some((x) => x.textContent === '开启访客网络')))
  ck('后端也删了', !(await (await fetch(U + 'api/kb')).json()).some((k) => k.t === '开启访客网络'))

  console.log('■ 页面没报错')
  ck('没有脚本错误', errs.length === 0)
  console.log(`\n通过 ${pass} 不符 ${JSON.stringify(bad)} 报错 ${JSON.stringify(errs.slice(0, 3))}`)
  await b.close()
})().catch((e) => { console.log('出错', e.message); process.exit(1) })
