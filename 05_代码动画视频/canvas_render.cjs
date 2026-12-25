const fs=require("fs"),vm=require("vm");
const html=fs.readFileSync(process.argv[2],"utf8"),qc=process.argv[3]==="qc";
const {createCanvas,loadImage}=require("@napi-rs/canvas");
const canvas=createCanvas(1920,1080),scope={};
vm.createContext(scope);
vm.runInContext(html.split('<script id="film">')[1].split('</script>')[0]+';Object.assign(this,{init,frame,D,timeline})',scope);
(async()=>{
scope.init(canvas,createCanvas,await Promise.all((scope.D.images||[]).map(s=>loadImage(s))));
function draw(t){let bad=scope.frame(t);if(bad.length)throw Error(t+' '+bad.join(','))}
if(qc){
 for(let shot of scope.timeline){
  for(let beat of shot.beats)draw(beat.at+.55);
  draw(shot.end-.08);
  fs.writeFileSync('qc_frames/'+shot.id+'.png',canvas.toBuffer('image/png'))
 }
}else{
 const n=Math.round(scope.timeline.at(-1).end*30);
 for(let i=0;i<n;i++){
  draw(i/30);
  if(!process.stdout.write(canvas.data()))await new Promise(ok=>process.stdout.once('drain',ok));
 }
}
})().catch(e=>{console.error(e);process.exitCode=1})
