'use strict';
const fs=require('fs'),path=require('path'),{spawn}=require('child_process');
const {createCanvas,loadImage}=require('@napi-rs/canvas');
const {once}=require('events');
process.chdir(__dirname);
const D=require('./record.json'),T=require('./timeline_v3.json'),C=require('../credits.json');
const [mode='preview',aa='0',bb='308',custom='']=process.argv.slice(2),a=Number(aa),b=Number(bb);
const fps=60,w=1920,h=1080;
const moments=[.83,2.7,5.7,8.7,12.5,15,18.6,21.5,26.4,29,34,41.5,48.2,54.5,60,63,67,71.6,74,77.6,80.5,85.5,90.6,94.3,97.8,99.47,101.1,105,109,112.8,116.2,119.4,123.5,127.5,131,134,138.5,140.1,143.9,147.7,151.6,155.6,159,162.8,166.2,169.5,171.7,174.4,178.5,182,185,188.4,191.9,195.9,200,204.9,208,211.8,215.8,218.1,221.2,223.7,226.7,229.8,232,235.7,237.8,241,245.4,248.9,251.2,254,257.4,261.3,264.1,268.6,270.7,272.6,274.8,278.1,282,285.3,288.8,291.9,294.8,298.5,302.1,304.9,306.95];
async function main(){
 const draw=require('./film.js'),canvas=createCanvas(w,h);
 const render=draw(canvas,createCanvas,await Promise.all(D.images.map(key=>loadImage('assets/'+key))),D,T,C);
 const notes=new Map();
 const check=(i)=>{const e=render(i/fps);for(let key of e)if(!notes.has(key))notes.set(key,+(i/fps).toFixed(4))};
 fs.mkdirSync('qc',{recursive:true});fs.mkdirSync('parts',{recursive:true});
 const start=Date.now();
 if(mode==='preview'||mode==='check'){
   const times=custom?custom.split(',').map(Number):moments.filter(x=>x>=a&&x<b);
   if(mode==='preview'){
    for(let t of times){
     const i=Math.round(t*fps);check(i);
     fs.writeFileSync('qc/f'+String(i).padStart(5,'0')+'.jpg',canvas.toBuffer('image/jpeg',94))
    }
   }else for(let i=Math.round(a*60);i<b*60;i+=6)check(i);
 }else {
    let movie='parts/clip_'+a+'.mp4';
    let enc=spawn('ffmpeg',['-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','veryfast','-threads','6','-crf','16','-g','120','-pix_fmt','yuv420p','-video_track_timescale','60000',movie],{stdio:['pipe','ignore','inherit'],windowsHide:true});
    const end=once(enc,'close');
    for(let i=Math.round(a*fps);i<Math.round(b*fps);i++){
     check(i);
     if(!enc.stdin.write(canvas.data()))await once(enc.stdin,'drain');
     if(!(i%900))console.log(i/60,Math.round((Date.now()-start)/1000)+'s')
    }
    enc.stdin.end();const [code]=await end;if(code)throw Error('encode '+code)
 }
 let q={a,b,mode,elapsed:(Date.now()-start)/1000,warnings:[...notes]};
 console.log(JSON.stringify(q).slice(0,1800));fs.writeFileSync('qc/'+mode+'_'+a+'.json',JSON.stringify(q,null,2))
}
main().catch(e=>{console.error(e);process.exit(1)})
