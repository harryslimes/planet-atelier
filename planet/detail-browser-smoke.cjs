const {chromium}=require('/home/jc230/.cache/ms-playwright-go/1.50.1/package');
(async()=>{
 const browser=await chromium.launch({executablePath:'/home/jc230/.cache/ms-playwright/chromium-1200/chrome-linux64/chrome',headless:true,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:8095/?world=planet-asterion');await page.waitForFunction(()=>window.planetDebug?.voxels>400000);await page.evaluate(()=>document.querySelector('#spin').checked=false);
 async function timing(){return page.evaluate(async()=>{const values=[];let previous=await new Promise(requestAnimationFrame);for(let i=0;i<15;i++){let now=await new Promise(requestAnimationFrame);values.push(now-previous);previous=now;}values.sort((a,b)=>a-b);return {...window.planetDebug,medianFrameMs:values[7],p90FrameMs:values[13],glRenderer:document.querySelector('canvas').getContext('webgl2').getParameter(7937)};});}
 const overview=await timing();await page.screenshot({path:'results/planet/detail-v3-final/viewer-overview.png'});
 const shots={};for(const kind of ['river','crater','island']){await page.selectOption('#kind',kind);await page.selectOption('#feature',{index:1});await page.waitForTimeout(500);shots[kind]=await page.evaluate(()=>window.planetDebug);await page.screenshot({path:`results/planet/detail-v3-final/viewer-${kind}.png`});}
 const detail=await timing();await page.selectOption('#feature','');await page.waitForFunction(()=>window.planetDebug.lod==='overview');
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>{document.querySelector('#reset').click();document.querySelector('aside').scrollTop=0;});await page.screenshot({path:'results/planet/detail-v3-final/viewer-mobile.png'});
 const result={overview,detail,shots,errors};require('fs').writeFileSync('results/planet/detail-v3-final/browser-check.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result));await browser.close();
 if(errors.length||overview.lod!=='overview'||detail.lod!=='full'||detail.drawnVoxels>=detail.voxels*.75||Object.values(shots).some(s=>s.glError))process.exit(1);
})().catch(e=>{console.error(e);process.exit(1)});
