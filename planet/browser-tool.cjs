// Persistent, serialized WebGL inspection worker. JSON lines on stdin/stdout.
const {chromium}=require(process.env.PLANET_PLAYWRIGHT || '/home/jc230/.cache/ms-playwright-go/1.50.1/package');
const fs=require('node:fs/promises'), readline=require('node:readline');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.PLANET_CHROMIUM || '/home/jc230/.cache/ms-playwright/chromium-1200/chrome-linux64/chrome',headless:true,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:448,height:448},deviceScaleFactor:1});
 let artifact=null,loadedArtifact=null;
 await page.route('**/planet.json',route=>route.fulfill({path:artifact,contentType:'application/json'}));
 await page.route('**/progress.json',route=>route.fulfill({body:'{}',contentType:'application/json'}));
 for await(const line of readline.createInterface({input:process.stdin})){
   let req;try{
     req=JSON.parse(line);artifact=req.artifact;
     if(loadedArtifact!==artifact){await page.goto(req.url+'?inspection=1');await page.waitForFunction(()=>window.planetDebug?.voxels>0);loadedArtifact=artifact;}
     await page.evaluate(({center,overview,detail})=>window.planetCamera.focus(center,overview,detail),req);
     await page.waitForTimeout(80);
     await page.screenshot({path:req.output});
     console.log(JSON.stringify({ok:true,output:req.output}));
   }catch(e){console.log(JSON.stringify({error:String(e)}));}
 }
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
