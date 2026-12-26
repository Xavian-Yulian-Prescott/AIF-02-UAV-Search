const {chromium}=require('playwright'),path=require('path'),{pathToFileURL}=require('url'),fs=require('fs');
(async()=>{
 const out=path.resolve(process.argv[2]);
 const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_EXE||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--mute-audio']});
 try {
  const ctx=await browser.newContext({offline:true,viewport:{width:1920,height:1080}}),p=await ctx.newPage();
  const errors=[],network=[];
  p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(r.url().startsWith('http'))network.push('request')});
  await p.goto(pathToFileURL(path.join(out,'本机试看.html')).href);
  await p.evaluate(()=>{window.stops=[];const v=document.querySelector('video');for(let e of ['waiting','stalled','error'])v.addEventListener(e,()=>window.stops.push([v.currentTime,e]))});
  await p.locator('#rail button').first().click();await p.keyboard.press('f');
  await p.waitForFunction(()=>document.fullscreenElement&&document.querySelector('video').currentTime>.15);
  const checks=[];let i=0;
  for(let target of [8.5,26,39,56,76,99.25,117,139,151,174,195,222,235,263,277,286,299,306.35]){
    await p.waitForFunction(x=>document.querySelector('video').currentTime>=x,target,{timeout:44000});
    const state=await p.evaluate(()=>{let v=document.querySelector('video'),s=v.getVideoPlaybackQuality();return [v.currentTime,v.playbackRate,s.totalVideoFrames,s.droppedVideoFrames]});
    console.log(JSON.stringify(state));checks.push(state);
    await p.screenshot({path:'qc/live_'+String(i++).padStart(2,'0')+'.jpg',quality:88});
  }
  await p.waitForFunction(()=>document.querySelector('video').ended);
  const info=await p.evaluate(()=>{let v=document.querySelector('video'),s=v.getVideoPlaybackQuality();return {at:v.currentTime,ended:v.ended,rate:v.playbackRate,decoded:s.totalVideoFrames,dropped:s.droppedVideoFrames,events:window.stops,fullscreen:!!document.fullscreenElement}});
  console.log(JSON.stringify(info));
  fs.writeFileSync(path.join(out,'playthrough.json'),JSON.stringify({info,checks,errors,network},null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
