const fs=require('fs'),vm=require('vm'),path=require('path'),{spawn}=require('child_process');
const [dir,engine,mode,rate,seconds,filename]=process.argv.slice(2),fps=+rate;
const page=path.resolve(dir,'animation.html'),frames=Math.round(fps*Number(seconds));
const source=fs.readFileSync(page,'utf8');
const [d,tl]=JSON.parse(source.split('<script id="clip" type="application/json">')[1].split('</script>')[0]);
const frameList=tl.shots.flatMap(s=>[s.start+.12,(s.start+s.end)/2,s.end-.12]);
const samples=Array.from(new Set([...frameList,1.75,2.95,6.85,9.65,13.5,17.72,22.22,26.82,31.4,32.65,34.44,35.21,41.74,42.28,42.7,45.9,47.65,49.2,52.9,54.3,61,64.25,66.31,69.75,72.4,74.65,78.3,81.5,85.4].map(t=>Math.round(t*fps)))).sort((a,b)=>a-b);
async function go(){
 let browser,draw,capture,canvas;
 if(engine==='canvas'){
   const {createCanvas,loadImage,GlobalFonts}=require('@napi-rs/canvas');
   const factory=vm.runInNewContext(source.split('<script id="draw">')[1].split('</script>')[0]+';makeFilm',{console});
   canvas=createCanvas(1920,1080);
   const f=factory(canvas,createCanvas,await Promise.all(d.images.map(u=>loadImage(u))),d,tl);
   draw=t=>f(t);
   capture=qc=>qc?canvas.toBuffer('image/jpeg',94):canvas.data();
 }else{
   const { chromium }=require('playwright');
   browser=await chromium.launch(process.env.EDGE_EXE?{executablePath:process.env.EDGE_EXE}:{});
   const p=await browser.newPage({viewport:{width:1920,height:1080}});
   await p.goto(require('url').pathToFileURL(page).href);
   await p.evaluate(()=>window.ready);
   draw=t=>p.evaluate(t=>window.seekTo(t),t);
   capture=async qc=>Buffer.from(await p.evaluate(()=>document.querySelector('canvas').toDataURL('image/png').split(',')[1]),'base64');
 }
 const qc=mode==='qc',check=mode==='check';
 const folder=path.join(dir,'qc_frames');fs.mkdirSync(folder,{recursive:true});
 let encoder,promise;
 if(!qc&&!check){
   const input=engine==='canvas'?['-f','rawvideo','-pix_fmt','rgba','-s','1920x1080']:['-f','image2pipe','-vcodec','png'];
   encoder=spawn('ffmpeg',['-loglevel','error','-y',...input,'-r',rate,'-i','pipe:0','-i',path.join(dir,'audio/mix.wav'),'-map','0:v:0','-map','1:a:0','-t',seconds,'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','10','-preset','veryfast','-crf','16',...(mode==='intro'?['-af','afade=t=out:st=13.65:d=0.35']:[]),'-c:a','aac','-ar','48000','-b:a','256k','-movflags','+faststart',path.join(dir,filename)],{stdio:['pipe','ignore','inherit'],windowsHide:true});
   promise=new Promise((ok,no)=>encoder.on('close',c=>c?no(Error('ffmpeg '+c)):ok()));
 }
 const warnings=new Set();let n=0;
 try{
   for(const i of qc?samples:[...Array(frames).keys()]){
     const t=i/fps;
     const status=await draw(t);
     for(const err of status)if(!warnings.has(err)){warnings.add(err);console.error(t.toFixed(3),err)}
     if(qc){
       const id=tl.shots.find(s=>s.start<=t&&s.end>t).id;
       fs.writeFileSync(path.join(folder,id+'_'+String(i).padStart(4,'0')+(engine==='canvas'?'.jpg':'.png')),await capture(true));
     }else if(!check){
       if(!encoder.stdin.write(await capture(false)))await new Promise(ok=>encoder.stdin.once('drain',ok));
     }
     n++;
     if(n%240===0)console.log(n+'/'+frames, (new Date).toISOString());
   }
 }finally{
   if(encoder){encoder.stdin.end();await promise}
   if(browser)await browser.close();
 }
 const report={engine,mode,fps,frames:n,warnings:[...warnings]};
 console.log(JSON.stringify(report));
 fs.writeFileSync(path.join(dir,'qc_'+engine+'_'+mode+'.json'),JSON.stringify(report,null,2));
 if(warnings.size)process.exitCode=2;
}
go().catch(e=>{console.error(e);process.exit(1)})
