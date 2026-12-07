const {chromium}=require(process.env.PW_CORE||'playwright-core');const [,,ex,out]=process.argv;
(async()=>{const b=await chromium.launch({executablePath:ex});const U='file://'+require('path').resolve(__dirname,'../dist/index.html');
for(const [n,w,h,dark] of [['d',1600,900,1],['xl',1920,1080,0],['s',1366,768,0]]){const cx=await b.newContext({viewport:{width:w,height:h},timezoneId:'Asia/Shanghai'});await cx.setOffline(true);
await cx.addInitScript(d=>{if(sessionStorage.x)return;sessionStorage.x=1;localStorage.setItem('sys-version','3.0.2');localStorage.setItem('sys-v3.0.2-user',JSON.stringify({language:'zh',isLogin:true,isLock:false,info:{},searchHistory:[],accessToken:'x',refreshToken:'y'}));},dark);
const p=await cx.newPage();await p.goto(U+'#/stage');await p.waitForTimeout(2500);
if(dark){await p.locator('[class*=art-svg-icon]').first();await p.evaluate(()=>{});await p.mouse.click(1518,30);await p.waitForTimeout(1200)}
await p.fill('#say','当时答应 120 平全覆盖，卧室没信号，我要退套装');await p.press('#say','Enter');await p.waitForTimeout(3600);await p.locator('[data-act=relay]').click();await p.waitForTimeout(4200);await p.screenshot({path:`${out}/a-${n}1.png`});
console.log(n,await p.evaluate(()=>({dark:document.documentElement.className,x:document.documentElement.scrollWidth-innerWidth,ph:Math.round(document.querySelector('.phone').getBoundingClientRect().bottom-innerHeight),cardw:Math.round(document.querySelector('.card').clientWidth)})));
await p.goto(U+'#/board');await p.waitForTimeout(3500);await p.evaluate(()=>document.querySelector('#app-main').scrollTo(0,n=0));await p.screenshot({path:`${out}/a-${n}2.png`});await cx.close()}await b.close()})().catch(e=>console.log(e.message))
