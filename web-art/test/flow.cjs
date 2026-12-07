const {chromium}=require(process.env.PW_CORE||'playwright-core');
const [,,ex,out,vw='1600',vh='900']=process.argv;let pass=0,bad=[];const ck=(n,v)=>{v?pass++:bad.push(n)};
(async()=>{const b=await chromium.launch({executablePath:ex});const cx=await b.newContext({viewport:{width:+vw,height:+vh},locale:'zh-CN',timezoneId:'Asia/Shanghai'});await cx.setOffline(true);
const p=await cx.newPage();const errs=[];p.on('requestfailed',r=>{if(!/favicon/.test(r.url()))errs.push('req '+r.url().slice(0,140))});p.on('pageerror',e=>errs.push(e.message.slice(0,200)));p.on('console',m=>{if(m.type()==='error'&&!/ERR_FILE_NOT_FOUND|favicon|INTERNET_DISCONNECTED/.test(m.text()))errs.push('c:'+m.text().slice(0,200))});
const U='file://'+require('path').resolve(__dirname,'../dist/index.html');const shot=n=>p.screenshot({path:`${out}/a-f-${n}.png`});const w=ms=>p.waitForTimeout(ms);
await p.goto(U);await w(2200);const h=p.locator('.drag_verify .dv_handler, [class*=handler]').first();const bb=await h.boundingBox();await p.mouse.move(bb.x+10,bb.y+10);await p.mouse.down();await p.mouse.move(bb.x+600,bb.y+10,{steps:12});await p.mouse.up();await w(400);await p.getByRole('button',{name:'登录'}).click();await w(2600);
await p.evaluate(()=>location.hash='#/flow');await w(2600);await shot('0');
const N=id=>p.locator(`[data-node=${id}]`);const txt=s=>p.locator(s).innerText();const run=async q=>{await p.fill('#tq',q);await p.locator('[data-act=run]').click()};const until=async(t,ms=24000)=>p.waitForFunction(t,null,{timeout:ms});
ck('19 个节点',await p.locator('.gn').count()===19);ck('连线画出',await p.locator('.ge .bd').count()===36);
ck('节点不出画布',await p.evaluate(()=>{const c=document.querySelector('.cv').getBoundingClientRect();return [...document.querySelectorAll('.gn')].every(e=>{const r=e.getBoundingClientRect();return r.left>=c.left&&r.right<=c.right&&r.top>=c.top+40&&r.bottom<=c.bottom-40})}));
ck('无横向滚动',await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
ck('节点不重叠',await p.evaluate(()=>{const r=[...document.querySelectorAll('.gn')].map(e=>e.getBoundingClientRect());return !r.some((a,i)=>r.some((c,j)=>j>i&&a.left<c.right&&c.left<a.right&&a.top<c.bottom&&c.top<a.bottom))}));
// 跑一条：转人工
await run('当时答应 120 平全覆盖，卧室没信号，我要退套装');await w(1600);await shot('run');ck('正在走的亮',await p.locator('.gn.hot').count()===1);ck('光点在流',await p.locator('.ge .dot').count()===3);
await until(()=>document.querySelector('.wt'));ck('停下等客服',/等客服/.test(await txt('.wt')));ck('人来定在闪',await p.locator('[data-node=human].wait').count()===1);await w(400);await shot('wait');
await p.locator('.wt button',{hasText:'先上门调试'}).click();await until(()=>/想约什么时候/.test(document.querySelector('.wt')?.innerText||''));await p.locator('.wt button',{hasText:'周六上午'}).click();await until(()=>/确认上门安装/.test(document.querySelector('.wt')?.innerText||''));await p.locator('.wt button',{hasText:'确认办理'}).click();await until(()=>document.querySelector('.ln .end'));await w(400);await shot('done');
ck('有单号',/单号 AZ/.test(await txt('.try .tk')));ck('权限判定走了两次',/×2/.test(await N('own').innerText()));
// 回到某一步，看写了什么
await p.locator('.ln .s',{hasText:'核对规则'}).first().click();await w(700);await shot('back');ck('面板打开',await p.locator('.ins').count()===1);ck('说得出理由',/超过 7 日/.test(await txt('.ins .why')));
ck('面板不出画布',await p.evaluate(()=>{const c=document.querySelector('.cv').getBoundingClientRect(),r=document.querySelector('.ins').getBoundingClientRect();return r.bottom<=c.bottom-60&&r.right<=c.right}));
// 改值重跑
await p.locator('.ins .ed',{hasText:'订单'}).locator('.el-select').click();await w(400);await p.locator('.el-select-dropdown__item:visible',{hasText:'R1001'}).click();await w(300);await p.locator('[data-act=fork]').click();await until(()=>/确认退货/.test(document.querySelector('.wt')?.innerText||''));ck('改订单后走到确认',true);ck('标出从哪改的',/从第 1 次/.test(await txt('.fk')));await w(300);await shot('fork');
ck('原来那次还在',await p.locator('.hs > div').count()===2);
// 断点、单步
await N('own').hover();await N('own').locator('.bp').click();await run('帮我查订单 R2001');await until(()=>document.querySelector('.ps'));ck('断点停住',/权限判定/.test(await txt('.ps'))&&await p.locator('[data-node=own].stopat').count()===1);await shot('bp');
await p.locator('[data-act=one]').click();await w(1100);ck('走一步',/收尾/.test(await txt('.ps')));await p.locator('[data-act=go]').click();await until(()=>document.querySelector('.ln .end'));ck('拦下',/没有查到这一单/.test(await txt('.try .tk')));await p.locator('.bk a').click();
// 锁着的
await N('verify').click();await w(500);ck('底线写明',/不重复建单/.test(await txt('.ins .lk')));await p.locator('.ins .el-segmented__item',{hasText:'配置'}).click();await w(300);ck('底线没开关',await p.locator('.ins .el-switch').count()===0);
// 关换说法，比、查、发布
await N('rewrite').click({force:true});await w(600);await p.locator('[data-act=sw]').click();await w(500);await shot('cfg');ck('节点变虚',await p.locator('[data-node=rewrite].off').count()===1);await p.locator('.ins .x').click();await w(500);
await run('无线口令换一下');await until(()=>document.querySelector('.ln .end'));ck('关了就没找到',/没有查到/.test(await txt('.try .tk')));
await p.getByRole('button',{name:'和线上比'}).click();await w(700);await shot('cmp');ck('两边不同',await p.locator('.ps .df').count()>=1);await p.keyboard.press('Escape');await w(500);
await p.locator('[data-act=pub]').click();await w(800);await shot('pub');ck('三条底线过',await p.locator('.ck.ok').count()===3);ck('说出变差',/变差/.test(await txt('.pb')));
await p.getByRole('button',{name:'放弃修改'}).click();await w(600);ck('放弃后没改动',await p.locator('[data-act=pub]').isDisabled());
await N('retrieve').click();await w(500);await p.locator('.ins .el-segmented__item',{hasText:'配置'}).click();await w(300);const sl=p.locator('.ins .el-slider__button-wrapper').first();await sl.focus();for(let i=0;i<9;i++)await p.keyboard.press('ArrowRight');await w(300);ck('阈值改了',/0\.95/.test(await txt('.ins .fd >> nth=0')));await p.locator('.ins .x').click();await p.locator('[data-act=pub]').click();await w(700);await p.locator('[data-act=dopub]').click();await w(700);ck('发布第 2 版',/第 2 版/.test(await txt('.tp')));
// 双窗跟着
const q=await cx.newPage();await q.goto(U+'#/stage');await q.waitForTimeout(2500);await p.locator('.tp .el-segmented__item',{hasText:'跟着双窗'}).click();await w(400);
await q.fill('#say','套装卧室没信号，能不能退？顺便改下密码');await q.press('#say','Enter');await w(1800);await shot('live');ck('跟着亮',await p.locator('.gn.done,.gn.hot').count()>=3);await w(4500);await shot('live2');await q.close();
await p.locator('.tp .el-segmented__item',{hasText:'走过的量'}).click();await w(700);await shot('heat');ck('没有替人做决定',await p.evaluate(()=>![...document.querySelectorAll('.el.done')].some(e=>/^(同意|试满了|给结果|改派上门)$/.test(e.innerText)&&e.innerText==='同意')));ck('分派有次数',/走过/.test(await N('dispatch').innerText()));ck('显示次数',/走过 \d+ 次/.test(await N('recall').innerText()));
await p.locator('.tp .el-segmented__item',{hasText:'调试'}).click();await shot('light');await p.goto(U+'#/flow');await p.evaluate(()=>{const b=[...document.querySelectorAll('header *, .layout-top-bar *')].find(e=>/moon|sun/.test(e.className||'')||/moon|sun/.test(e.getAttribute('icon')||''));});await p.mouse.click(1519*vw/1600+(vw>1600?0:0),30);await w(1500);await run('我要退 AX 路由器');await until(()=>document.querySelector('.wt'));await w(500);await shot('dark');
console.log('通过',pass,'不符',bad,'报错',errs.slice(0,6));await b.close()})().catch(e=>{console.log('中断',e.message.slice(0,500),'通过',pass,bad);process.exit(1)})
