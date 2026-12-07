const {chromium}=require('/home/jc230/.cache/ms-playwright-go/1.50.1/package');
const fs=require('fs');
(async()=>{
 const browser=await chromium.launch({executablePath:'/home/jc230/.cache/ms-playwright/chromium-1200/chrome-linux64/chrome',headless:true,args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:1440,height:1100}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:8095/build.html');await page.waitForFunction(()=>document.querySelector('#connection').textContent.startsWith('Connected'));
 await page.fill('#target','320000');await page.fill('#seed','933');await page.fill('#instructions','A forest continent with connected mountain valleys, a grassland continent with river basins, and a dry desert continent with mesas and crater fields. Keep broad oceans and varied coastlines.');
 const responsePromise=page.waitForResponse(r=>r.url().endsWith('/api/builds')&&r.request().method()==='POST');await page.click('#startBuild');const response=await responsePromise;if(response.status()!==202)throw Error(await response.text());const run=await response.json();fs.writeFileSync('/tmp/planetbench-dashboard-run.json',JSON.stringify(run));
 await page.waitForFunction(()=>document.querySelector('#totalTokens').textContent!=='0',{},{timeout:60000});
 await page.waitForFunction(()=>document.querySelectorAll('.agent').length===9);
 const status=await(await page.request.get('http://127.0.0.1:8095/api/status')).json();if(status.output_tokens!==status.agents.reduce((n,a)=>n+a.tokens,0))throw Error('Token totals mismatch');
 await page.screenshot({path:'/tmp/planetbench-dashboard-desktop.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});await page.screenshot({path:'/tmp/planetbench-dashboard-mobile.png',fullPage:true});
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('Mobile overflow');
 await page.reload();await page.waitForFunction(()=>document.querySelector('#totalTokens').textContent!=='0');
 console.log(JSON.stringify({id:run.id,status:status.status,tokens:status.output_tokens,agents:status.agents.length,errors}));await browser.close();if(errors.length)process.exit(1);
})().catch(e=>{console.error(e);process.exit(1)});
