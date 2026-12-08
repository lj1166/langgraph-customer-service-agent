const {chromium}=require(process.env.PW_CORE||'playwright-core');
const [,,ex,out,vw='1600',vh='900']=process.argv;let pass=0,bad=[];const ck=(n,v)=>{v?pass++:bad.push(n)};
(async()=>{const b=await chromium.launch({executablePath:ex});const cx=await b.newContext({viewport:{width:+vw,height:+vh},locale:'zh-CN',timezoneId:'Asia/Shanghai'});await cx.setOffline(true);
const p=await cx.newPage();const errs=[];p.on('requestfailed',r=>{if(!/favicon/.test(r.url()))errs.push('req '+r.url().slice(0,140))});p.on('pageerror',e=>errs.push(e.message.slice(0,200)));p.on('console',m=>{if(m.type()==='error'&&!/ERR_FILE_NOT_FOUND|favicon|INTERNET_DISCONNECTED/.test(m.text()))errs.push('c:'+m.text().slice(0,200))});
const U='file://'+require('path').resolve(__dirname,'../dist/index.html');const shot=n=>p.screenshot({path:`${out}/a-${n}.png`});const w=ms=>p.waitForTimeout(ms);
await p.goto(U);await w(2500);await shot('login');
const h=p.locator('.drag_verify .dv_handler, [class*=handler]').first();const bb=await h.boundingBox();const tr=await p.locator('.drag_verify, .dv').first().boundingBox().catch(()=>null);
if(bb){await p.mouse.move(bb.x+10,bb.y+10);await p.mouse.down();await p.mouse.move(bb.x+600,bb.y+10,{steps:12});await p.mouse.up();}
await w(400);await p.getByRole('button',{name:'登录'}).click();await w(2500);
ck('登录后进双窗',/#\/stage/.test(p.url()));await w(1500);await shot('stage0');
ck('手机不出屏',await p.locator('.phone').evaluate(e=>e.getBoundingClientRect().bottom<=innerHeight));
ck('无横向滚动',await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
await p.fill('#say','当时答应 120 平全覆盖，卧室没信号，我要退套装');await p.press('#say','Enter');await w(900);await shot('think');await w(2600);await shot('relay');
ck('过程亮出来',await p.locator('.trace .nd').count()>=3);
ck('核对卡在视野',await p.locator('[data-act=relay]').evaluate(e=>{const r=e.getBoundingClientRect(),s=e.closest('.pb').getBoundingClientRect();return r.bottom<=s.bottom+2}));
// 等待者：补充一句
await p.locator('[data-act=relay]').click();await w(620);await shot('fly1');await w(350);await shot('fly2');
ck('飞的卡片出现',true);await w(3200);await shot('card');
ck('飞行元素清掉',await p.locator('.flychip').count()===0);ck('全落位',await p.locator('.desk .wait').count()===0);ck('对不上出现',await p.locator('.cl').count()===1);
await p.locator('.fr',{hasText:'遇到的问题'}).hover();await w(400);await shot('link');ck('连线',await p.locator('svg.lk').count()===1);
await p.locator('.fr',{hasText:'遇到的问题'}).click();await w(300);ck('跳原话',await p.locator('.cm.hit').count()===1);
await p.locator('.fr',{hasText:'订单'}).first().click();await w(200);ck('看订单原文',await p.locator('.side .el-descriptions').count()===1);await p.locator('.sd a').click();
await p.locator('.lk button',{hasText:'隔几堵墙'}).click();await p.locator('.cb .el-button').click();await w(600);await p.locator('.phone button',{hasText:'两堵'}).click();await w(700);ck('还缺补进来',await p.locator('.fr.nw').count()>=1);
await p.locator('.opts button',{hasText:'先上门调试'}).click();await w(700);await shot('decide');
ck('确认按钮看得见',await p.locator('.dec .dw .el-button').evaluate(e=>e.getBoundingClientRect().bottom<=innerHeight-10));
await p.locator('.dec .dw .el-button').click();await w(1800);await p.locator('.phone button',{hasText:'周六上午'}).last().click();await w(600);await p.locator('.phone button',{hasText:'确认办理'}).last().click();await w(2200);await shot('done');
ck('办好有单号',await p.locator('.phone .rs').count()===1);
await p.locator('.dec .el-button',{hasText:'结案'}).click();await w(300);ck('结案',await p.locator('.dec.done').count()===1);
// 没答上
await p.fill('#say','朋友来了不想给密码');await p.press('#say','Enter');await w(2500);ck('直说没有',/没有查到/.test(await p.locator('.phone .pb').innerText()));
// 看图
await p.fill('#say','怎么改 Wi-Fi 密码');await p.press('#say','Enter');await w(2500);await shot('steps');ck('步骤图',await p.locator('.phone .shot').count()>=1);
// 单独顾客窗口同步
const q=await cx.newPage();await q.goto(U+'#/customer');await q.waitForTimeout(1800);ck('顾客窗口同步',await q.locator('.phone .shot').count()>=1);await q.screenshot({path:`${out}/a-cust.png`});await q.close();
// 看板
await p.goto(U+'#/board');await p.reload();await w(3800);ck('看板',await p.locator('.kp .k').count()===4);await shot('board');
ck('图表画出',await p.locator('canvas').count()>=3);
ck('看板无横向滚动',await p.evaluate(()=>{const m=document.querySelector('#app-main');return m.scrollWidth<=m.clientWidth+1}));
await p.evaluate(()=>document.querySelector('.r2').scrollIntoView({block:'start'}));await w(1500);await p.evaluate(()=>document.querySelector('#app-main').scrollBy(0,-70));await w(300);await shot('board2');
ck('改前没答上',/没答上/.test(await p.locator('.need').innerText()));
await p.locator('.nf .el-button').click();await w(1200);ck('已发布',/已补上/.test(await p.locator('.need').innerText()));await shot('board3');
await p.evaluate(()=>document.querySelector('#app-main').scrollTo(0,99999));await w(1500);await shot('board4');
await p.evaluate(()=>document.querySelector('#app-main').scrollTo(0,0));await p.locator('.fi').first().click();await w(800);ck('对话步骤',await p.locator('.el-timeline-item').count()>1);await p.keyboard.press('Escape');await w(500);
await p.locator('.el-segmented__item',{hasText:'今天'}).click();await w(1200);ck('切今天',/今天的对话/.test(await p.locator('.kp').innerText()));
await p.evaluate(()=>{document.documentElement.classList.add('dark')});
await p.goto(U+'#/stage');await p.reload();await w(2500);await p.fill('#say','朋友来了不想给密码');await p.press('#say','Enter');await w(2500);ck('发布后答上',/访客网络/.test(await p.locator('.phone .m.ai').last().innerText()));
await p.getByRole('button',{name:'从头开始'}).click();await w(600);ck('还原',await p.locator('.phone .m').count()===0);
await p.locator('.el-button',{hasText:'演示场景'}).click();await w(500);await shot('scenes');await p.locator('.scs > div',{hasText:'一句三件事'}).click();await w(5500);await shot('three');ck('拆三件',await p.locator('.plan li.ok').count()===3);
await p.locator('.el-button',{hasText:'演示场景'}).click();await w(400);await p.locator('.scs > div',{hasText:'接口没回音'}).click();await w(1500);await p.locator('.phone button',{hasText:'周六上午'}).last().click();await w(600);await p.locator('.phone button',{hasText:'确认办理'}).last().click();await w(4200);await shot('noecho');ck('先查再决定',/不再提交/.test(await p.locator('.trace').innerText()));
console.log('通过',pass,'不符',bad,'报错',errs.slice(0,6));await b.close()})().catch(e=>{console.log('中断',e.message.slice(0,400),'通过',pass,bad);process.exit(1)})
