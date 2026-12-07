const { chromium } = require('/home/jc230/.cache/ms-playwright-go/1.50.1/package');
(async()=>{
 const browser=await chromium.launch({executablePath:'/home/jc230/.cache/ms-playwright/chromium-1200/chrome-linux64/chrome',headless:true,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});const errors=[];
 page.on('pageerror',e=>errors.push(e.message));await page.goto('http://127.0.0.1:8095');
 await page.waitForFunction(()=>window.planetDebug?.voxels>0);await page.waitForTimeout(1000);
 await page.screenshot({path:'results/planet/viewer-terrain.png'});
 await page.click('#ownership');await page.locator('canvas').hover();await page.mouse.wheel(0,-250);
 await page.selectOption('#feature',{index:1});await page.waitForTimeout(300);
 await page.screenshot({path:'results/planet/viewer-regions.png'});
 const debug=await page.evaluate(()=>window.planetDebug);
 await page.setViewportSize({width:390,height:844});await page.screenshot({path:'results/planet/viewer-mobile.png'});
 console.log(JSON.stringify({debug,errors}));await browser.close();if(errors.length||debug.glError)process.exit(1);
})().catch(e=>{console.error(e);process.exit(1)});
