const {chromium}=require('playwright'),path=require('path'),{pathToFileURL}=require('url'),fs=require('fs');
(async()=>{
 let root=path.resolve(process.argv[2]),browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--mute-audio']});
 try{
 let ctx=await browser.newContext({offline:true,viewport:{width:1280,height:720}}),page=await ctx.newPage(),errors=[],net=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(r.url().startsWith('http'))net.push('network')});
 await page.goto(pathToFileURL(path.join(root,'本机试看.html')).href,{waitUntil:'load'});
 let player=page.locator('video');await page.waitForFunction(()=>document.querySelector('video').duration===308);
 const readings=[];const nav=[];
 for(let [width,height] of [[1280,720],[1920,1080]]){
   await page.setViewportSize({width,height});
   const test=await page.evaluate(()=>{let v=document.querySelector('video');let r=v.getBoundingClientRect();return [innerWidth,innerHeight,r.width,r.height,document.body.scrollWidth,document.body.scrollHeight,v.duration,v.videoWidth,v.videoHeight]});
   nav.push(await page.locator('nav').evaluate(el=>[el.scrollWidth,el.clientWidth]));readings.push(test);if(test[4]>width||test[5]>height||test[7]!==1920)throw Error('viewport '+test)
 }
 await page.setViewportSize({width:1280,height:720});
 await page.locator('#rail button').nth(5).click();
 await page.waitForFunction(()=>{let v=document.querySelector('video');return v.currentTime>176.1&&v.currentTime<183&&!v.paused&&v.readyState>1});
 await player.evaluate(v=>v.pause());
 let before=await player.evaluate(v=>v.currentTime);
 await page.locator('#score').click();
 await page.waitForFunction(()=>{let v=document.querySelector('video');return decodeURI(v.currentSrc).includes('纯配乐')&&v.currentTime>=176&&v.readyState>1&&!v.seeking});
 let after=await player.evaluate(v=>v.currentTime);
 await page.locator('#rail button').nth(8).click();
 await page.waitForFunction(()=>document.querySelector('video').currentTime>280.6);
 await page.locator('#full').click();await page.waitForFunction(()=>{let v=document.querySelector('video');return v.currentTime>280.8&&!v.paused&&v.readyState>1&&decodeURI(v.currentSrc).includes('全AI')});
 await page.locator('#rail button').nth(2).click();await page.waitForFunction(()=>{let v=document.querySelector('video');return v.currentTime>=61.8&&v.currentTime<65&&v.readyState>=2});
 await page.screenshot({path:'qc/player.jpg',quality:88});
 await page.keyboard.press('Space');await page.waitForFunction(()=>document.querySelector('video').paused,{},{timeout:3500});
 await page.keyboard.press('f');await page.waitForFunction(()=>!!document.fullscreenElement,{},{timeout:3500});
 await page.keyboard.press('Space');
 await page.waitForFunction(()=>!document.querySelector('video').controls&&document.querySelector('video').currentTime>63,{}, {timeout:5500});
 await page.screenshot({path:'qc/fullscreen.jpg',quality:92});
 await page.keyboard.press('f');await page.waitForFunction(()=>!document.fullscreenElement,{},{timeout:3500});
 const q={readings,before,after,errors,net,nav,fullscreen:true};if(nav.some(([a,b])=>a>b))throw Error('navigation '+JSON.stringify(nav));console.log(q);
 if(errors.length||net.length||Math.abs(before-after)>.05)throw Error('playback');
 fs.writeFileSync(path.join(root,'player_check.json'),JSON.stringify(q,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
