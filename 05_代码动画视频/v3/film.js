function makeFilm(canvas,create,images,D,T,credits){
'use strict';
const c=canvas.getContext('2d'), W=1920,H=1080, tau=Math.PI*2;
const ink='#071923', navy='#102237', chalk='#fffaf0', paper='#f5f3eb', mint='#82ffde', gray='#b9c8d4', blue='#1c49d6', gold='#ffce5a';
const [R,B,A,J,Z]=D.examples, E=R.reviews.E,F=R.reviews.E_fixed,U=B.reviews.E;
const PI=Math.PI, sin=Math.sin, cos=Math.cos,min=Math.min,max=Math.max,lim=v=>max(0,min(1,v)),mix=(a,b,k)=>a+(b-a)*k;
const smooth=v=>(v=lim(v),v*v*(3-2*v)),ease=v=>(v=lim(v),v*v*v*(10+v*(-15+6*v))),fast=v=>1-(1-lim(v))**4;
let t,alerts,printed;
const on=(s,d=.5)=>fast((t-s)/d),k=(s,d=.5)=>ease((t-s)/d),win=(s,e,d=.24)=>smooth((t-s)/d)*smooth((e-t)/d);
function layer(a,f){if(a<.001)return;c.save();c.globalAlpha*=lim(a);f();c.restore()}
function box(x,y,w,h,col,r=0){c.fillStyle=col;if(!r)c.fillRect(x,y,w,h);else {c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}}
function edge(x,y,w,h,col,l=2){c.lineWidth=l;c.strokeStyle=col;c.strokeRect(x,y,w,h)}
function line(pts,col,l=2,dash=[]){c.beginPath();c.setLineDash(dash);for(const [x,y] of pts)c.lineTo(x,y);c.lineWidth=l;c.strokeStyle=col;c.stroke();c.setLineDash([])}
function path(pts,col){c.beginPath();for(const [x,y] of pts)c.lineTo(x,y);c.closePath();c.fillStyle=col;c.fill()}
function ring(x,y,r,col,l=2,a=0,b=tau){c.beginPath();c.arc(x,y,max(.01,r),a,b);c.strokeStyle=col;c.lineWidth=l;c.stroke()}
function dot(x,y,r,col){c.beginPath();c.arc(x,y,r,0,tau);c.fillStyle=col;c.fill()}
function cross(x,y,s,col,w=2){line([[x-s,y],[x+s,y]],col,w);line([[x,y-s],[x,y+s]],col,w)}
function clip(x,y,w,h){c.beginPath();c.rect(x,y,w,h);c.clip()}
function grad(x,y,X,Y,...stops){let g=c.createLinearGradient(x,y,X,Y);for(let [f,v] of stops)g.addColorStop(f,v);return g}
const cn='"Microsoft YaHei","Noto Sans SC",sans-serif',code='"Consolas","Courier New",monospace',big='"Arial Narrow","Arial",sans-serif';
function font(z,f=cn){c.font='bold '+z+'px '+f}
function width(s,z,f=cn){font(z,f);return c.measureText(String(s)).width}
function text(s,x,y,z,col=chalk,align='left',f=cn,guard=true){
 s=String(s);font(z,f);let w=c.measureText(s).width;
 let X=x-(align==='center'?w*.5:align==='right'?w:0),rect=[X,y-z*.48,X+w,y+z*.48];
 if(guard&&c.globalAlpha>.31){
   if(z<21||X<32||X+w>1888||rect[1]<27||rect[3]>1054)alerts.push('margin '+s);
   for(let [name,b] of printed)if(rect[0]<b[2]-1&&rect[1]<b[3]-1&&b[0]<rect[2]-1&&b[1]<rect[3]-1)alerts.push('overlap '+s+' / '+name);
   printed.push([s,rect]);
 }
 c.textAlign=align;c.textBaseline='middle';c.fillStyle=col;c.fillText(s,x,y+(f===cn?-.025:.054)*z);return w
}
function type(s,x,y,z,col,a='left',f=cn){return text(s,x,y,z,col,a,f,false)}
function bracket(x,y,w,h,col=mint,size=26,l=5){
 for(let u of [-1,1])for(let v of [-1,1]){let X=x+(u>0?w:0),Y=y+(v>0?h:0);line([[X-u*size,Y],[X,Y],[X,Y-v*size]],col,l)}
}
function flag(s,x,y,f=ink,b=mint,z=31){let w=width(s,z)+40;box(x-w/2,y-z*.5-11,w,z+22,b,5);text(s,x,y,z,f,'center')}
function rule(x,y,w,col=chalk){line([[x,y],[x+w,y]],col,2)}
function tickRail(x,y,w,p,color){let a=lim(p);rule(x,y,w,color+'50');box(x,y-2,w*a,5,color);for(let i=0;i<=24;i++){let j=x+i*w/24;box(j-1,y-1,2,i%6?7:13,i<=24*a?color:color+'52')}}
function pluses(col){for(const x of [78,1842])for(const y of [155,912])cross(x,y,10,col,2)}
const mid=([l,u,r,b])=>[(l+r)/2,(u+b)/2],frame=(x,y,s,px=960,py=540)=>[s,px-x*s,py-y*s],blend=(a,b,v)=>a.map((x,i)=>mix(x,b[i],v)),point=([s,dx,dy],x,y)=>[s*x+dx,s*y+dy],rect=(cam,q)=>[...point(cam,q[0],q[1]),(q[2]-q[0])*cam[0],(q[3]-q[1])*cam[0]];
function close(id,px=960,py=510,s=5.75,record=R){return frame(...mid(record.boxes[id]),s,px,py)}
const baked=images.map((im,i)=>{
 const p=create(im.width,im.height),g=p.getContext('2d');g.drawImage(im,0,0);
 if(i===0||i===B.im){g.fillStyle='rgba(7,31,57,.105)';g.fillRect(0,0,p.width,p.height)}
 return p;
});
const wall=baked.at(-1),tiles=D.dots.map((_,i)=>{let u=create(180,144);u.getContext('2d').drawImage(images.at(-1),(i%20)*180,Math.floor(i/20)*144,180,144,0,0,180,144);return u});

const bg=baked.map((im,i)=>{let p=create(44,26),g=p.getContext('2d');g.drawImage(im,0,0,44,26);return p});
function photo(i,cam,shade=.12){
 let [s,dx,dy]=cam,im=baked[i],a=im.width*s,b=im.height*s;
 if(dx>0||dy>0||dx+a<W||dy+b<H){c.drawImage(bg[i],-90,-110,W+180,H+220);box(0,0,W,H,'#061227bc')}
 c.drawImage(im,dx,dy,a,b);
 box(0,0,W,H,'rgba(4,19,37,'+shade+')')
}
function crop(i,b,x,y,w,h){c.drawImage(baked[i],b[0],b[1],b[2]-b[0],b[3]-b[1],x,y,w,h)}
function tone(top=.69,bottom=.7){box(0,0,W,320,grad(0,0,0,320,[0,'rgba(4,15,28,'+top+')'],[1,'#04101b00']));box(0,660,W,420,grad(0,660,0,1080,[0,'#04101b00'],[1,'rgba(4,15,28,'+bottom+')']))}
function focus(x,y,r,a=.65){let g=c.createRadialGradient(x,y,r*.62,x,y,r*1.88);g.addColorStop(0,'#04132500');g.addColorStop(.46,'rgba(4,19,37,'+a*.68+')');g.addColorStop(1,'rgba(4,19,37,'+a+')');box(0,0,W,H,g)}
function dial(x,y,r,phase=1,col=mint){
 layer(phase,()=>{
  ring(x,y,r,col+'66',2);const a=t*.8;
  for(let i=0;i<4;i++)ring(x,y,r+1,col,4,a+i*PI/2,a+i*PI/2+.61*phase)
  for(let i=0;i<48;i++){let m=i*tau/48,rr=r+6;let z=rr+(i%6?5:13);line([[x+cos(m)*rr,y+sin(m)*rr],[x+cos(m)*z,y+sin(m)*z]],col+'af',2)}
 })
}
function label(id,x,y,p,col=mint){layer(p,()=>{const l=String(id).length>1?76:55;box(x-l/2,y-25,l,50,col,4);text(id,x,y,36,ink,'center',code)})}
function aim(cam,id,p,opt={}){
 const [x,y,w,h]=rect(cam,(opt.where||R).boxes[id]),m=10+35*(1-p),color=opt.col||mint;
 layer(p,()=>{
  edge(x-m,y-m,w+2*m,h+2*m,color+'8a',2);
  bracket(x-m,y-m,w+2*m,h+2*m,color,min(33,w*.27+5),5);
  if(opt.tag!==false)label(id,x+w*.5+(opt.dx||0),y+(opt.down?h+48:-48)+(opt.dy||0),1,color);
 })
}


const coral='#ff836c', rust='#c23826', dim='#546370', pale='#cbd6d7', cloud='#e5eae8', dusk='#05111b', cyan='#88f5dc';
const headline='"Microsoft YaHei",sans-serif',roman='"Georgia",serif';
let section, light, mode, detail;
const stats=D.stats, sm=D.summary, pc=v=>(100*v).toFixed(1)+'%', score=v=>Number(v).toFixed(3);
const X=(s,x,y,z,col=chalk)=>text(s,x,y,z,col,'center'), num=(s,x,y,z,col=chalk,align='left')=>text(s,x,y,z,col,align,big);
const mono=(s,x,y,z,col=chalk,align='left')=>text(s,x,y,z,col,align,code);
const fit=(s,x,y,z,maxw,col=chalk,align='left',face=cn)=>text(s,x,y,min(z,Math.floor(z*maxw/width(s,z,face))),col,align,face);
const enter=(at,s,d=.44)=>{let q=on(at,d);layer(q,()=>s(1-q))};
const arc=(cam,id,rec=R)=>point(cam,...mid(rec.boxes[id]));
function arr(x,y,X,Y,col,l=4){let a=Math.atan2(Y-y,X-x);line([[x,y],[X,Y]],col,l);for(let u of [-1,1])line([[X-25*cos(a+u*.65),Y-25*sin(a+u*.65)],[X,Y]],col,l)}
function screen(col=ink){box(0,0,W,H,col);light=col===paper;let g=light?'#293e550c':'#bde8f209';
 for(let y=156;y<970;y+=72)for(let x=72+(t*14%72);x<1880;x+=72)box(x,y,2.2,2.2,g)}
function darkSides(side=0,alpha=.95,end=1000){
 let x=side?1920:0;box(0,0,W,H,grad(x,0,x+(side?-1:1)*end,0,[0,'rgba(2,13,24,'+alpha+')'],[.58,'rgba(3,15,26,'+alpha*.82+')'],[1,'#06172300']))}
function band(y,h,c1,c2){box(0,y,W,h,grad(0,y,0,y+h,[0,c1],[1,c2]))}
function photoScene(rec,cam,shade=.21){light=false;photo(rec.im,cam,shade);tone(.77,.86)}
function graticule(x,y,w,h,col='#b7ffeb88',n=5){
 for(let i=1;i<n;i++){let a=x+w*i/n,b=y+h*i/n;line([[a,y],[a,y+h]],col,1);line([[x,b],[x+w,b]],col,1)}
 bracket(x,y,w,h,col,21,3)
}
function scan(x,y,w,h,v,col=mint){
 if(v<=0||v>=1)return;
 let s=x+v*w;layer(sin(v*PI)**.5,()=>{box(s-182,y,182,h,grad(s-182,0,s,0,[0,col+'00'],[1,col+'4c']));box(s,y,3,h,col);box(s-5,y,13,6,col);box(s-5,y+h-6,13,6,col)})
}
function dashed(rec,cam,start){
 let [x,y,w,h]=rect(cam,rec.gt),v=on(start,.44);
 layer(v,()=>{let margin=6+33*(1-v);c.save();c.lineDashOffset=-t*19;c.setLineDash([15,10]);edge(x-margin,y-margin,w+margin*2,h+margin*2,gold,5);c.restore()})
}
function tile(i,x,y,w,h,v=1){layer(v,()=>{c.drawImage(tiles[i],x,y,w,h)})}
function inset(rec,v,x,y,w=258){
 const im=baked[rec.im],h=im.height*w/im.width,C=[w/im.width,x,y];box(x-5,y-5,w+10,h+10,ink);
 c.drawImage(im,x,y,w,h);box(x,y,w,h,'#06274445');edge(x,y,w,h,'#b5d0d8',2);let [a,b,d,e]=rect(C,v.rect);edge(a,b,d,e,mint,3);let p=arc(C,v.chosen,rec);dot(...p,5,mint)
}
function view(rec,camera,x,y,w,h,shade=0){
 c.save();clip(x,y,w,h);let [s,u,v]=camera,im=baked[rec.im];c.drawImage(im,u,v,s*im.width,s*im.height);if(shade)box(x,y,w,h,'rgba(3,17,31,'+shade+')');c.restore()
}
function sample(rec,id,x,y,w,h,zoom=1){
 let im=baked[rec.im],b=rec.boxes[id],scale=min(w/(b[2]-b[0]),h/(b[3]-b[1]))*.69*zoom;
 let dx=max(x+w-scale*im.width,min(x,x+w/2-mid(b)[0]*scale)),dy=max(y+h-scale*im.height,min(y,y+h/2-mid(b)[1]*scale));
 view(rec,[scale,dx,dy],x,y,w,h)
}
function truth(rec,id,at,x,y){
 enter(at,dy=>{
  text('原图标注',x,y+dy*15,31,gold);
  line([[x+153,y],[x+292,y]],gold,4,[12,9]);
  text(id+' 号命中',x,y+91+dy*24,73,chalk);
  mono('IoU',x,y+197,37,gray);num(rec.ious[id].toFixed(2),x+95,y+186,87,gold)
 })
}
function tag(rec,cam,id,q,col=mint,options={}){
 let [x,y,w,h]=rect(cam,rec.boxes[id]),cx=x+w/2,cy=y+h/2;let b=String(id).length>1?39:28;
 let tx=max(72,min(1846,cx+(options.dx||0))),ty=options.down||y<193?y+h+50:y-50;ty=max(156,min(905,ty+(options.dy||0)));
 layer(q,()=>{let m=(1-q)*32+8;
  edge(x-m,y-m,w+2*m,h+2*m,col+'99',2);bracket(x-m,y-m,w+2*m,h+2*m,col,min(28,6+w*.24),5);
  if(!options.hide)label(id,tx,ty,1,col)
 })
}
function fineBoxes(rec,cam,time,fade=1,all=Object.keys(rec.boxes)){
 for(let [i,id] of all.entries()){
 let [x,y,w,h]=rect(cam,rec.boxes[id]),p=on(time+i*min(.17,1.7/all.length),.24);
 layer(p*fade,()=>{edge(x-2,y-2,w+4,h+4,'#092433c4',5);edge(x-2,y-2,w+4,h+4,mint,2.4);if(w>44)bracket(x-2,y-2,w+4,h+4,mint,11,4);
 if(p<1)ring(x+w/2,y+h/2,8+84*p,mint+'c5',2)})
 }}
function meta(){
 if(mode==='silent')return;
 const col=light?ink:chalk,hi=light?blue:mint;
 if(!light)band(0,147,'#050f18b6','#05131d00');
 bracket(80,56,37,37,hi,12,4);dot(98.5,74.5,4,hi);
 mono('AIF–02',141,74,31,col);box(273,60,2,29,light?'#263c555c':'#ebeceb66');
 text(section,303,74,26,col);
 if(detail)mono(detail,1843,74,27,col,'right');
 let sub=T.subtitles.find(q=>t>=q.start&&t<q.end);
 if(sub){
   let w=width(sub.line,39)+88;box(960-w/2,967,w,79,'#04101bfa',5);
   X(sub.line,960,1006,39,'#fffef7')
 }
 let p=t/308;
 box(0,1074,1920,6,light?'#10242c1a':'#edf6ff19');box(0,1074,1920*p,6,hi)
}
function wide(s=1){return frame(700,404,1.385*s,960,523)}
function opening(){
 section='航拍目标搜索';detail='S0030   /   1400 × 788';
 const near=close(2,906,513,8.84);
 let cam=blend(blend(wide(1.115),wide(),on(0,2.85)),near,k(4.36,2.53));
 if(t>6.89)cam=blend(near,close(2,906,513,9.53),k(6.89,4.3));
 photoScene(R,cam,.12);
 layer(1-k(3.66,1),()=>{
  for(let [i,id] of ['1','3','6','7','5','4','2'].entries()){
    let time=.55+i*.29,v=on(time,.43);
    tag(R,cam,id,v,mint,{down:id==='7'||id==='4',dx:id==='7'?23:id==='6'?-22:0});
    let [x,y]=arc(cam,id);
    layer(win(time,time+.49,.07),()=>ring(x,y,46+105*on(time,.55),mint,3*(1-on(time,.6))+.9))
  }
  scan(20,136,1860,850,(t-.08)/2.69);
  for(let i=0;i<29;i++)box(62,172+i*25,i%4?8:19,2,'#d8fcf188')
 });
 layer(win(.3,4.4,.41),()=>{band(620,460,'#05152400','#03131fcd');text('只多看一眼',858,799,89,chalk);mono('UAV   /   VISUAL SEARCH',863,883,30,mint)});
 layer(on(4.45,.48),()=>{
 let [x,y]=arc(cam,2),[u,v,w,h]=rect(cam,R.gt);
 focus(x,y,441,.68);dial(x,y,382,on(4.64,.62)*(1-k(6.23,.79)),mint);
 layer(on(5.86,.62),()=>{bracket(u-9,v-8,w+18,h+16,mint,28,5);
  let l=on(6.69,.88);line([[u,v-59],[u+w*l,v-59]],mint,3);
  for(let i=0;i<=78*l;i++)box(u+i*w/78,v-59,1.5,i%5?7:16,mint);
  line([[u+w+51,v],[u+w+51,v+h*l]],mint,3);
  for(let i=0;i<=39*l;i++)box(u+w+51-(i%5?7:16),v+i*h/39,i%5?7:16,1.5,mint);
  layer(on(7.46,.65),()=>{c.save();clip(u,v,w*on(7.46,.66),h);for(let i=0;i<78;i++)box(u+i*w/78,v,1,h,'#0b213434');for(let i=0;i<39;i++)box(u,v+i*h/39,w,1,'#0b213434');c.restore()});
  enter(7.09,dy=>{mono('78 px',x,v-105-dy*22,41,mint,'center');mono('39 px',u+w+87+dy*18,y,41,mint)});
  enter(7.88,dy=>{X('原图上的实际大小',x,v+h+78+dy*19,31,chalk)})
 })
 })
}
function question(){
 section='一次放大的机会';detail='S0030   /   01';
 let cam=blend(close(2,906,513,9.53),wide(1.01),k(11,1.36));
 // The edge of candidate 1 lies near the lower-left corner. Keep the full source visible.
 cam=blend(cam,close(1,506,730,5.04),k(13.35,1.48));
 cam=blend(cam,close(2,1222,537,4.3),k(15.78,1.81));
 cam=blend(cam,wide(1.07),k(18.77,1.24));photoScene(R,cam,.2);
 layer(win(12.14,13.88,.47),()=>fineBoxes(R,cam,11.88));
 layer(win(14,16.23,.4),()=>tag(R,cam,1,1));
 layer(win(17.08,19.44,.4),()=>tag(R,cam,2,1));
 layer(win(11.15,19.58,.52),()=>{band(0,469,'#03111fea','#07182800');text('在弯曲道路上行驶的',90,207,51,chalk);enter(15.44,r=>text('白色汽车',86,314+r*28,92,mint))});
 const p=k(19.18,1.12);layer(p,()=>{box(0,0,W,H,'#05121bea');
  X('只多看一眼，应该看哪里？',960,221,77,chalk);
  for(let i=0;i<2;i++){
   let x=182+i*804,q=on(19.57+i*.15,.84),id=i?'1':'2';
   layer(q,()=>{let w=753,h=350;sample(R,id,x,342,w,h,.94+.07*sin((t-20)*.7+i));bracket(x,342,w,h,mint,26,5);
    label(id,x+62,395,1);let a=on(i?24.43:22.48,.54);
    layer(a,()=>{X(i?'最拿不准的':'最像的',x+w/2,799+25*(1-a),62,mint);box(x+239,879,274*a,5,mint)})
   })
  }
 })
}
function gallery(){
 section='独立留出测试';detail='REFDRONE   /   VISDRONE';screen(dusk);
 let q=k(27.54,4.31),z=k(31.92,2.24),a=k(35.88,2.47);
 // Perspective changes by row. At landing each cell represents one held-out image.
 const f=mix(5.3,1,q);
 for(let i=0;i<233;i++){
  let col=i%20,row=Math.floor(i/20),neg=i>=200,ix=i-200;
  let dw=neg?135:82,dh=neg?98:59;
  let depth=1+(1-q)*(row-5)*.052,scale=f/depth;
  let x=960+(col-9.5)*85*scale-770*(1-q),y=535+(row-5.5)*67*scale+148*(1-q);
  let dx=neg?1394+(ix%6)*78:144+col*56.5,dy=neg?350+Math.floor(ix/6)*77:307+row*54;
  let w=mix(79*scale,neg?73:53,a),h=mix(61*scale,neg?72:51,a);
  x=mix(x-w/2,dx,a);y=mix(y-h/2,dy,a);
  if(x+w>0&&x<W&&y+h>0&&y<H)tile(i,x,y,w,h,.91-.43*z+.43*a)
 }
 if(a<1)box(0,0,W,H,'rgba(0,16,27,'+(.53*(1-a))+')');
 tone(.85,.92);
 layer(win(27.8,31.97,.6),()=>{X('这场测试，',960,425,65,chalk);X('有没有藏起来的难题？',960,552,92,mint)});
 layer(win(31.87,36.77,.55),()=>{
  box(0,0,W,H,'#04142366');num('233',960,454+(1-z)*52,249,chalk,'center');
  X('张独立航拍图',960,659,61,mint);X('图像互不重复',960,779,33,chalk)
 });
 layer(on(37.54,.53),()=>{
  num('200',137,214,95,mint);text('单目标题',317,224,42,chalk);
  line([[1322,180],[1322,855]],gray+'60',2);
  enter(39.48,d=>{num('33',1389,214+20*d,95,mint);text('无目标题',1528,224,42,chalk)});
  let u=k(38,3.6);box(144,876,1127*u,4,mint);box(1394,876,465*on(40.64,1.52),4,mint)
 })
}
function coverage(){
 section='检测器的上限';detail='GROUNDING DINO   /   200';
 let cam=frame(660,408,1.56+.04*(t-44.5));
 if(t<51.6){photoScene(R,cam,.2);fineBoxes(R,cam,45.24);scan(10,137,1860,785,(t-44.67)/3.28);
 layer(win(44.65,50.87,.53),()=>{band(570,510,'#03142000','#021321fe');text('先画框，再做选择',88,777,75,chalk);text('检测时不读取正确答案',93,872,36,mint)})}
 let a=k(50.22,1.12);layer(a,()=>{
 screen(paper);detail='FULL EVAL   /   IoU ≥ 0.50';
 let b=k(51.65,2.25),e=on(55.39,1);
 text('候选框覆盖率',106,219,61,ink);
 for(let i=0;i<200;i++){
  let x=111+i%20*50,y=352+Math.floor(i/20)*47;
  let go=on(50.68+i*.004,.51),re=on(51.48+(i%20)*.086+Math.floor(i/20)*.043,.36);
  layer(go,()=>{tile(i,x,y,45,42);box(x,y,45,42,'rgba(248,246,235,'+(.25*(1-re))+')');
    layer(re,()=>{box(x,y,45,42,D.dots[i].covered?blue+'da':'#bcc3c6f2');if(!D.dots[i].covered)layer(e,()=>{line([[x+15,y+27],[x+30,y+12]],rust,3)})})
  })
 }
 enter(51.54,d=>{num(pc(sm.coverage),1190,365+d*48,153,blue);text(stats.covered+' / 200  题框住了目标',1202,500,38,ink)});
 enter(55.29,d=>{text('另有 '+(200-stats.covered)+' 题漏检',1202,573+17*d,34,rust)});
 for(let i=0;i<3;i++)enter(56.14+i*.6,d=>{
  let y=683+i*76,f=stats.scales[i][0]/stats.scales[i][1];text(['小目标','中目标','大目标'][i],1202,y,29,dim);
  box(1325,y-10,317,20,'#cfd6d6');box(1325,y-10,317*f*(1-d),20,blue);mono(pc(f),1796,y,35,ink,'right')
 });
 enter(53.34,d=>{box(112,873,22,22,blue);text('已覆盖',153,885,29,ink);box(319,873,22,22,'#b6bfc0');text('未覆盖',361,885,29,ink);text('每格代表 1 道题',1104,885,27,dim,'right')})
 })
}



const conditions=['白色','行驶中','在弯道上'];
function matrix(){
 section='等权初判';detail='S0030   /   C';
 let v=k(66.42,.68);
 if(t<67.52){
  let cam=blend(close(2,1190,524,4.41),wide(),k(62.6,2.15));photoScene(R,cam,.14);
  darkSides(0,.85,1154);
  layer(1-k(66.07,.5),()=>enter(61.72,d=>{text('弯道上的',108,363+d*22,64,chalk);text('白色汽车',103,486+d*36,106,mint)}));
  layer(win(62.13,64.58,.48),()=>tag(R,cam,2,1));layer(win(64.21,66.63,.48),()=>{fineBoxes(R,cam,64.02);scan(56,186,1750,712,(t-64.04)/2.07)})
 }
 layer(v,()=>{
  screen(paper);
  let move=k(72.43,1.49);
  let x0=105;
  layer(1-k(72.42,.63),()=>{
   text('把一句话拆开看',110,220,61,ink);
   for(let i=0;i<3;i++){
    let x=110+i*575,when=67.02+i*.385,choose=[70.54,71.48,72.24][i],g=on(choose,.36);
    enter(when,d=>{let y=333+d*92;sample(R,[2,1,4][i],x,y,535,309,i===2?.36:.8+.05*sin(t*.9+i));layer(g,()=>bracket(x,y,535,309,blue,24,6));
      mono('0'+(i+1),x,y+381,34,blue);text(conditions[i],x+85,y+378,52,ink);box(x,y+450,535,3,'#abb7bd');box(x,y+449,535*g,6,blue)
    },.75)
   }
  });
  layer(move,()=>table(false))
 })
}
function mark(x,y,item,col,conf){
 let [state,rel]=item,match=state==='match',unknown=state==='unknown';
 if(unknown){X('?',x,y,39,dim);return}
 if(match)line([[x-17,y],[x-5,y+11],[x+16,y-14]],col,6);
 else {line([[x-12,y-12],[x+12,y+12]],col,5);line([[x+12,y-12],[x-12,y+12]],col,5)}
 if(conf)mono('×'+rel.toFixed(1),x+33,y,29,col)
}
function table(dynamic){
 let q=dynamic?on(83.84,1.12):0,sep=dynamic?on(89.15,.7):0,pow=dynamic?k(92.54,1.1):0,conf=dynamic?on(94.58,1):0;
 let a=dynamic?1:on(73.2,.58);
 let title=dynamic?(t<92.54?'哪条证据更有用？':'按区分度与把握度重算'):'三条证据，先看作同样重要';
 text(title,103,182,54,ink);
 let colX=[515,814,1113];
 for(let j=0;j<3;j++){
  let x=colX[j],strong=j<2,focus=strong?sep:q*(1-sep);
  layer(focus,()=>{box(x-137,237,274,650,strong?'#dde7fc':'#dedfd9');box(x-137,238,274,5,strong?blue:dim)});
  X(conditions[j],x,286,34,strong&&sep>.5?blue:ink);
  if(dynamic)layer(pow,()=>{mono('×'+(1+(R.D.weights[j]-1)*pow).toFixed(2),x,339,32,strong?blue:dim,'center')})
 }
 text('候选',112,286,31,dim);text(dynamic?'当前得分':'等权得分',1374,286,31,dim);
 let reveal=dynamic?1:on(75.25,1.14);
 for(let i=0;i<7;i++){
  let id=String(i+1),y=409+i*73,g=dynamic?1:on(73.32+i*.12,.59);
  layer(g,()=>{
   if(i===0&&!dynamic)layer(win(77.97,82,.4),()=>{box(94,y-32,1733,63,'#e2eafb');box(94,y-32,6,63,blue)});
   mono(id,138,y,38,ink,'center');sample(R,id,198,y-25,103,50,.9);
   rule(105,y+36,1707,'#17293a24');
   for(let j=0;j<3;j++){
    let x=colX[j],cell=R.checks[i][j],strong=j<2,col=strong&&sep>.5?blue:q>.5&&j===2?dim:ink;
    let h=dynamic?1:on(73.34+i*.11+j*.21,.45);
    layer(h,()=>{let u=conf>0?on(94.57+j*.24+i*.068,.32):0;mark(x-43*u,y,cell,col,u>.49)})
   }
   let val=mix(R.C.scores[id],R.D.scores[id],conf);
   layer(reveal,()=>{
    box(1374,y-11,242,22,'#d0d7d9');box(1374,y-11,242*max(0,val)*reveal,22,i<5?blue:dim);
    mono(i<5?score(val):'否决',1781,y,31,i<5?ink:dim,'right')
   })
  })
 }
 if(dynamic){
  let title=t<88.8?'弯道  7 / 7 符合':t<92.55?'颜色、状态均为 5 对 2':t<94.66?'区分度权重':'把握度计入得分';
  enter(83.94,d=>text(title,1804,182,34,blue,'right'))
 }else{
  enter(75.74,d=>text(t<78.65?'前 5 辆车并列':'按编号取 1 号',1804,182+d*20,36,blue,'right'))
 }
}
function weights(){
 section='加权初判';detail='S0030   /   D';screen(paper);
 if(t<96.83)table(true);
 const v=k(96.08,.74);
 layer(v,()=>{
  box(0,116,W,830,paper);printed=[];
  text('同一份证据，重新排位',110,200,57,ink);
  enter(97.19,d=>text('额外模型调用  0 次',1802,202+d*20,35,blue,'right'));
  let q=k(98.61,1.35);
  for(let i=0;i<2;i++){
   let id=String(i+1),y=433+mix(i,1-i,q)*291,x=280+(i?1:-1)*sin(q*PI)*95;
   num('0'+(i+1),102,433+i*291,71,'#8f9f9f');
   let dist=sin(q*PI);
   let center=540+(i?812:-34)*dist,w=520*(1-.19*dist),h=224*(1-.19*dist);
   sample(R,id,center-w/2,y-h/2,w,h);
   layer(dist,()=>bracket(center-w/2,y-h/2,w,h,blue,21,5));
   label(id,center-w/2+47,y-h/2+47,1);
   layer(1-lim(dist*5.5),()=>{
    text(id+' 号',898,y-49,39,ink);box(898,y+27,524,29,'#d5dace');box(898,y+27,R.D.scores[id]*524,29,blue);
    num(score(R.D.scores[id]),1780,y,94,id==='2'?blue:ink,'right');
   })
  }
  enter(100.04,d=>{box(273,291,1529*on(100.05,.61),5,blue);bracket(267,307,1538,250,blue,22,4)})
 })
}
function pull(rec,v,cam,x,y,size,amt){
 const [u,w,a]=rect(cam,v.rect),X=mix(u,x,amt),Y=mix(w,y,amt),side=mix(a,size,amt);
 let im=baked[v.im];
 layer(min(1,amt*3),()=>{box(X-7,Y-7,side+14,side+14,ink);c.drawImage(im,X,Y,side,side);bracket(X,Y,side,side,mint,24,5)})
}
function duel(){
 section='同样的复查预算';detail='S0030   /   E_FIXED  +  E';
 let cam=blend(wide(1.24),wide(1),k(102.52,2.06));
 const back=k(119.29,2.07),zoom=close(2,1221,502,7.2);
 cam=blend(cam,zoom,back);photoScene(R,cam,.18);
 layer(win(102.62,107.27,.48),()=>{
  box(0,0,W,H,'#041521a8');X('只准再看',960,355,70,chalk);
  num('1',851,575,239,mint,'center');text('张',954,597,92,chalk);
  enter(104.79,d=>mono('512 × 512  px',960,802+30*d,45,mint,'center'))
 });
 let group=win(106.5,120.82,.73);
 layer(group,()=>{
  let l=k(110.94,.74),r=k(113.63,.74);let s=on(109.6,1.6);
  box(0,0,W,H,'rgba(3,16,30,'+(.3+s*.63)+')');
  layer(1-l,()=>{tag(R,cam,'2',1);let [x,y,w,h]=rect(cam,F.rect);edge(x,y,w,h,mint,3)});
  layer((1-r)*(1-l),()=>{tag(R,cam,'1',1);let [x,y,w,h]=rect(cam,E.rect);edge(x,y,w,h,mint,3)});
  const left=104,right=989;
  for(let i=0;i<2;i++){
   let x=i?right:left,g=i?r:l,src=i?E:F,numid=src.chosen,xx=x+(i?0:0);
   let step=g*(1-back);
   pull(R,src,cam,xx,280,548,step);
   layer(g*(1-k(119.32,.47)),()=>{
    mono(i?'E':'E_FIXED',x,191,37,mint);text(i?'复查最不确定的':'固定复查第一名',x+186,191,40,chalk);
    let tx=x+587;inset(R,src,tx,291,225);
    text(numid+' 号',tx,498,56,chalk);
    text(i?'行驶把握度':'原得分',tx,592,28,gray);
    let ch=i?k(117.14,.79):0;
    mono(i?'×'+mix(E.before[1][1],E.after[1][1],ch).toFixed(1):score(R.D.scores['2']),tx,665,46,chalk);
    num(score(mix(R.D.scores[numid],src.rank.scores[numid],ch)),tx,778,68,mint)
   })
  }
  layer(on(114.59,.44),()=>{line([[953,171],[953,873]],'#99b5c875',2);enter(117.43,d=>X('两种策略最终都选 2 号',960,903+d*19,35,chalk))})
 });
 layer(on(120.79,.47),()=>{
  darkSides(0,.95,908);tag(R,cam,'2',1,mint,{dy:-26});dashed(R,cam,121.57);truth(R,'2',121.62,138,363)
 })
}


function yellow(){
 section='01   提取细节';detail='S0255   /   20';
 let cam=blend(frame(629,497,2.16),frame(686,498,1.395),k(125.5,4));
 cam=blend(cam,frame(555,568,2.25),k(131.4,2.7));
 cam=blend(cam,close(13,1191,483,12.24,B),k(135.28,2.08));
 cam=blend(cam,frame(541,607,2.29),k(140.24,1.43));
 photoScene(B,cam,.16);
 layer(win(125.58,129.6,.52),()=>{box(0,0,W,H,'#04121e87');mono('01   /   03',960,370,41,mint,'center');X('放大，能救回错题吗？',960,518,86,chalk);rule(838,645,245*on(126.24,1),mint)});
 layer(win(129,136.12,.65),()=>{fineBoxes(B,cam,129.08);scan(50,140,1834,755,(t-129.15)/2.1);
   band(0,405,'#041221f0','#02172200');text('20 个候选框',89,201,50,chalk);
   enter(132.07,d=>text('在路上行驶的黄色公交车',89,297+d*31,62,mint))
 });
 layer(win(135.8,140.94,.51),()=>{
   darkSides(0,.97,1084);text('直接选号  A',116,293,43,chalk);text('长提示    B',116,377,43,chalk);
   tag(B,cam,'13',on(136.18,.6),t<138.33?mint:coral);
   enter(137.14,d=>text('都选了 13 号',110,524+d*33,74,chalk));
   enter(138.31,d=>{box(115,652,70,5,coral);text('检测类别为行人',115,723+d*14,43,coral)})
 });
 layer(win(140.65,146,.56),()=>{
   darkSides(1,.98,1244);text('1 号的结构化初判',1039,253,54,chalk);mono('C  /  D',1748,255,31,mint,'right');
   for(let i=0;i<3;i++)enter(141.08+i*.34,d=>{let y=399+i*116;rule(1044,y+56,705,'#9cb5c451');text(['公交车','黄色','道路上行驶'][i],1045+d*25,y,39,chalk);text('未知',1516,y,37,gray);mono('× 0',1747,y,35,gray,'right')});
   enter(143.23,d=>{text('放弃选择',1042,821-d*26,56,mint);mono('NONE',1748,821,43,mint,'right')})
 })
}
function realSquare(rec,v,cam,x,y,side,g){
 // Coordinates in the returned transform stay in original-image pixels.
 let [u,w,a]=rect(cam,v.rect),X=mix(u,x,g),Y=mix(w,y,g),sz=mix(a,side,g);
 let l=sz/(v.rect[2]-v.rect[0]);
 layer(on(0),()=>{box(X-5,Y-5,sz+10,sz+10,ink);c.drawImage(baked[v.im],X,Y,sz,sz);bracket(X,Y,sz,sz,mint,24,5)});
 return [l,X-v.rect[0]*l,Y-v.rect[1]*l]
}
function recover(){
 section='01   提取细节';detail='S0255   /   E  +  E_FIXED';
 let cam=blend(frame(541,607,2.29),frame(651,531,1.49),k(146,1.1));
 photoScene(B,cam,.23);
 let a=k(146.27,.94),ret=k(153.05,1.35);
 if(ret===0){
  box(0,0,W,H,'rgba(0,13,23,'+(.28+.68*a)+')');
  let cc=cam;layer(on(146,.43),()=>cc=realSquare(B,U,cam,126,161,745,a));
  layer(k(146.81,.45)*(1-k(152.65,.4)),()=>{
   text('1 号局部复查',994,224,61,chalk);mono('512 × 512',1782,227,31,mint,'right');
   for(let i=0;i<3;i++){
    let g=k(149.22+i*.50,.46),y=394+i*124;
    text(['公交车','黄色','道路上行驶'][i],1001,y,41,chalk);rule(995,y+60,791,'#9eb4c651');
    let h=max(.03,Math.abs(1-2*g));c.save();c.translate(0,y*(1-h));c.scale(1,h);
    text(g<.5?'未知':'符合',1501,y,40,g<.5?gray:mint);mono(g<.5?'×0':'×1.0',1782,y,37,g<.5?gray:mint,'right');c.restore()
   }
   inset(B,U,1004,748,209);
   enter(151.18,d=>{text('三项全部确认',1304,826+16*d,48,mint)})
  });
  dashed(B,cc,152.34)
 }
 if(ret>0){
  let cc=blend(frame(U.rect[0],U.rect[1],745/(U.rect[2]-U.rect[0]),126,161),close(1,1221,510,3.28+.21*k(154.37,3.64),B),ret);
  box(0,0,W,H,dusk);
  let [x,y,w,h]=rect(cc,U.rect);
  c.save();clip(x*(1-ret),y*(1-ret),mix(w,W,ret),mix(h,H,ret));photoScene(B,cc,.1);c.restore();
  layer(1-ret,()=>bracket(x,y,w,h,mint,24,5));dashed(B,cc,152.34);
  layer(k(153.98,.39),()=>{darkSides(0,.97,951);tag(B,cc,1,1,mint,{dy:-24});truth(B,'1',154.1,120,365)})
 }
}
function redCar(){
 section='02   排除误判';detail='S0002   /   12';
 let m=A.reviews.E;let p=k(166.95,1.05),r=k(171.18,1.43);
 let cam=blend(frame(956,535,1.04),frame(984,601,1.66),k(158.2,4.22));
 cam=blend(cam,frame(988,603,4.75),k(163.72,1.54));
 cam=blend(cam,close(7,1172,498,6.81,A),r);
 photoScene(A,cam,.13);
 layer(win(158.12,162.27,.6),()=>{
   box(0,0,W,H,'#06152286');mono('02   /   03',960,372,36,mint,'center');X('第一名也可能看错',960,514,87,chalk);rule(816,637,288*on(158.66,1),mint)
 });
 layer(win(161.89,164.42,.48),()=>{fineBoxes(A,cam,161.69);scan(60,157,1790,743,(t-161.81)/2.17);band(0,429,'#081621ed','#03162600');text('停在住宅区的红色汽车',103,229,65,chalk)});
 layer(win(164.3,167.64,.48),()=>{
  darkSides(0,.96,967);mono('C  /  D',125,349,35,mint);text('初判选择',123,441,55,chalk);text('6 号',116,592,120,mint);
  tag(A,cam,6,on(164.59,.63))
 });
 layer(p*(1-k(171.12,.55)),()=>{
  box(0,0,W,H,'#05111cf5');realSquare(A,m,cam,104,156,746,p);
 });
 layer(k(167.69,.42)*(1-k(171.07,.42)),()=>{
  text('复查 6 号',969,235,66,chalk);mono('512 × 512',1807,234,32,mint,'right');inset(A,m,971,341,248);
  let g=on(169.45,.48);
  text('红色',970,598,47,chalk);text('符合',1159,598,47,gray);
  layer(g,()=>{arr(1296,598,1410,598,coral,5);text('不符',1460,598,53,coral);box(1152,594,115*g,5,coral)});
  enter(170.18,d=>{text('硬否决',969,769+23*d,68,coral);mono('×1.0',1523,769,47,coral)})
 });
 layer(k(171.69,.66),()=>{
  darkSides(0,.98,964);tag(A,cam,7,1,mint,{dy:-21});
  dashed(A,cam,172.93);truth(A,'7',172.97,121,366);
  layer(1-k(172.58,.34),()=>text('顺位看 7 号',124,486,68,chalk))
 })
}
function counter(){
 section='03   丢失方位';detail='S0155   /   01';
 let v=J.reviews.E,p=k(187.21,1.49),g=k(190.06,1.17);
 let cam=blend(frame(743,357,1.73),frame(700,394,1.3714),k(176.01,3.34));
 photoScene(J,cam,.13);box(0,0,W,H,'rgba(6,24,52,'+(.22+.5*p)+')');
 layer(win(176,179.25,.46),()=>{mono('03   /   03',102,370,36,gray);text('切掉了什么？',92,518,94,chalk)});
 layer(win(179.21,187.82,.46),()=>{
  let h=k(179.75,1.18);box(960,126,905*h,414,'#93c7fd17');
  line([[960,127],[960,904]],'#bee3feaa',2,[11,10]);line([[55,540],[1850,540]],'#bee3feaa',2,[11,10]);
  bracket(960,126,905,414,'#b7dcff',28,4);
  layer(on(180.86,.48),()=>{tag(J,cam,1,1,'#b3e2ff');dashed(J,cam,184.17)});
  darkSides(0,.88,950);text('画面偏右上',114,308,65,chalk);text('的公交车',114,401,65,'#cde4ff');
  for(let i=0;i<4;i++)enter(183.53+.34*i,d=>{let x=122+i*133;mono('ABCD'[i],x,668+24*d,62,mint);line([[x-1,736],[x+14,750],[x+41,719]],mint,6)});
  enter(184.77,d=>mono('IoU   '+J.ious['1'].toFixed(2),118,851+15*d,43,gold))
 });
 layer(on(186.93,.44),()=>{
   box(0,0,W,H,'rgba(3,12,24,'+(.24+.72*g)+')');
   let cc=realSquare(J,v,cam,135,167,729,p);
   layer(p,()=>{
    let r=on(192.96,.52);
    text('只剩局部之后',972,254,64,chalk);
    layer(1-k(192.67,.35),()=>{
     enter(188.8,d=>{text('它还是公交车',977,458+18*d,46,chalk);text('符合',1758,458,42,mint,'right')});
     enter(190.04,d=>{rule(980,539,786,'#d0e1ee66');text('还在画面右上吗？',977,635+18*d,46,chalk);mono('?',1758,635,57,gray,'right')});
     enter(191.29,d=>text('原图边界已经消失',977,804+d*18,36,gray))
    });
    layer(r,()=>{
     text('右上位置',978,406,44,chalk);text('不符  ×1.0',1776,406,43,coral,'right');
     text('1 号被否决',972,530,65,coral);mono('NONE',1776,529,52,coral,'right');
     enter(194.57,d=>{rule(980,610,800,'#bde5fe66');text('相对等权初判的命中率变化',978,665,30,gray);
      for(let j=0;j<3;j++){
       let item=sm.by_category[['fine_attribute','spatial_relation','multi_distractor'][j]],dx=(item.E.acc-item.C.acc)*100;
       let x=978+278*j;text(['外观','空间方位','多干扰'][j],x,747+d*10,34,chalk);mono((dx>0?'+':'')+dx.toFixed(1)+' pp',x,837+d*20,43,j?coral:mint)
      }
     })
    })
   });
   layer(p*(1-g),()=>{line([[500,134],[500,935]],'#c1eaff8f',2,[9,10]);line([[92,532],[895,532]],'#c1eaff8f',2,[9,10]);bracket(501,166,363,367,'#d4e5ff',22,4)})
 })
}


function overload(){
 section='单目标命中率';detail='FULL EVAL   /   200';screen(paper);
 let p=k(212.9,.64);
 if(p<1){
  layer(1-k(212.33,.56),()=>{
   enter(198.61,d=>{text('200 道单目标题',108,205+20*d,64,ink);text('同一批图，同一组候选框',1806,206,32,dim,'right')});
   let pull=k(201.42,2.79);
   for(let i=0;i<200;i++){
    let x=mix(129+i%20*83,110+i%40*42,pull),y=mix(308+Math.floor(i/20)*60,300+Math.floor(i/40)*11,pull);
    let a=on(198.73+.0055*i,.69);tile(i,x,y+55*(1-a),mix(78,39,pull),mix(55,9,pull),a*(1-pull))
   }
   layer(on(203.3,.53),()=>{
    for(let i=0;i<2;i++){
     let y=419+i*271,m=i?'C':'A',v=sm.full_eval[m],u=k(i?208.6:204.35,i?1.89:2.14);
     text(i?'C    等权初判':'A    直接选号',108,y,42,ink);
     let x=452,L=1010;
     box(x,y-39,L,78,'#dce0dc');box(x,y-39,L*u*v.acc/.60,78,blue);
     for(let j=0;j<7;j++){
      let xx=x+L*j/6;line([[xx,y-45],[xx,y+46]],'#09172d33',2);
      if(i===1)mono(j*10+'%',xx,y+103,28,dim,'center')
     }
     enter(i?209.98:206.22,d=>{num(pc(v.acc),1802,y+22*d,93,blue,'right');text(Math.round(v.acc*v.n)+' / '+v.n+' 题',1801,y+98+22*d,30,dim,'right')})
    }
    layer(on(210.61,.39),()=>{
      let X=452+1010*sm.full_eval.A.acc/.6,x=452+1010*sm.full_eval.C.acc/.6;
      line([[X,468],[X,566],[x,566]],rust,3,[6,5]);arr(x,566,x,630,rust,4);
      mono('−'+((sm.full_eval.A.acc-sm.full_eval.C.acc)*100).toFixed(1)+' pp',(x+X)/2,524,34,rust,'center')
    })
   })
  })
 }
 if(p>0)layer(p,()=>{
   text(t<218.72?'20 个候选，逐项填写':'错误出在哪里？',108,197,61,ink);
   let ramp=k(218.28,.88);let u=on(214.26,1.76);
   let x0=106,y0=301;
   for(let i=0;i<20;i++){
    let row=Math.floor(i/4),col=i%4,x=x0+col*196,y=y0+row*121;
    let q=on(213.07+i*.052,.4),id=String(i+1);
    layer(q,()=>{sample(B,id,x,y,175,73,.92);box(x,y,45,30,ink);mono(id,x+22,y+15,22,chalk,'center');
     for(let j=0;j<3;j++){
      layer(on(214.03+i*.135+j*.18,.24),()=>{box(x+60*j,y+75,55,35,'#dce3e5');mono(({match:'+',mismatch:'−',unknown:'?'})[B.checks[i][j][0]],x+60*j+28,y+92,29,dim,'center')})
     }
    })
   }
   line([[928,283],[928,894]],'#bec9c9',2);
   layer(1-k(217.61,.65),()=>{
    mono('S0255   /   32B',1021,353,33,dim);
    num('20 × 3',1014,498,134,ink);text('一张图要填',1021,680,54,ink);
    enter(215.91,d=>{num('60',1344,669+d*38,104,blue);text('个判断',1483,680,54,ink)});
    text('＋ 符合      − 不符      ? 未知',1021,832,32,dim)
   });
   layer(ramp,()=>{
    mono('A   →   C',1021,322,35,blue);
    for(let j=0;j<3;j++){
     let y=438+165*j;
     enter([218.27,219.31,221.18][j],d=>{
      text(['已覆盖但选错框','矩阵格式错误','误否决正确候选'][j],1021,y,38,ink);
      num([stats.wrong.join(' → '),stats.errors,stats.veto][j],1777,y+19*d,j?76:62,j?rust:blue,'right');
      if(j===2)text('已覆盖却拒答的 8 题中，有 7 题触发硬否决',1021,y+104,28,dim);
      else rule(1024,y+82,753,'#b7c4c7')
     })
    }
   })
 })
}
function paired(){
 section='复查策略对照';detail='FULL EVAL   /   E  +  E_FIXED';screen(ink);
 let join=k(230.67,1.31),lift=k(236.89,.73);
 let separation=1-join;let title=join<.52?'同一批题，两种选区策略':'命中的是同一批题';
 text(lift<.48?title:'两种策略看了哪里？',99,201,63,chalk);
 layer(1-k(236.26,.63),()=>{
  let l=win(225.44,231.21,.52);
  layer(l,()=>{text('E   选择性复查',97,324,38,mint);text('E_fixed   固定复查',1027,324,38,chalk)});
  for(let j=0;j<2;j++){
   let m=j?'E_fixed':'E',x0=mix(j?1023:98,97,join),y0=mix(413,311,join),cw=41+join*11,ch=39+join*14;
   for(let i=0;i<200;i++){
    let x=x0+i%20*cw,y=y0+Math.floor(i/20)*ch;
    let v=on(225.58+i*.004+j*.17,.64),hit=D.dots[i][m]==='hit';
    let q=on(227.65+.058*(i%20)+Math.floor(i/20)*.040+j*.53,.48);
    layer(v,()=>{
     tile(i,x,y+(1-v)*55,cw-4,ch-4,.79);
     box(x,y+(1-v)*55,cw-4,ch-4,'rgba(5,19,32,'+(.57*q)+')');
     if(hit)layer(q,()=>{box(x,y,cw-4,ch-4,j&&join<.7?chalk+'d6':mint+'db');
      let s=cw*.15;line([[x+cw*.26,y+ch*.48],[x+cw*.42,y+ch*.64],[x+cw*.69,y+ch*.32]],ink,3)})
    })
   }
  }
  layer(on(231.83,.42),()=>{
   num(String(sm.paired.both),1235,439,181,mint);text('题',1481,472,56,chalk);
   text('200 题逐一配对',1246,611,36,gray);
   enter(233.34,d=>{text('改对  '+sm.paired.gain,1245,751+15*d,51,chalk);text('改错  '+sm.paired.loss,1514,751+15*d,51,chalk)});
   mono('E   /   E_FIXED',98,906,31,mint)
  })
 });
 layer(lift,()=>{
   text('实际执行复查',102,342,41,gray);num(stats.reviews,99,493,143,chalk);text('题',350,531,47,chalk);
   let q=on(241.81,1.17);
   for(let i=0;i<184;i++){
    let x=599+i%23*50,y=327+49*Math.floor(i/23),m=on(236.82+i*.009,.35),v=on(241.55+i*.009,.38);
    layer(m,()=>{box(x,y,42,41,'#304452');
     if(i<stats.same)box(x,y+41*(1-v),42,41*v,mint)
     else if(q>.1)edge(x+1,y+1,40,39,gray,2)
    })
   }
   layer(1-k(241.51,.58),()=>{
    text('初判把握度高，较少给出未知',102,802,46,chalk);
    text('选择性策略可能回到第一名',105,892,33,gray)
   });
   enter(242.08,d=>{num(pc(stats.same/stats.reviews),96,729+24*d,121,mint);text('同一候选',106,845,42,chalk);
    box(600,808,26,26,mint);text(stats.same+' 题选区相同',650,821,37,chalk);
    edge(1146,808,26,26,gray,3);text((stats.reviews-stats.same)+' 题选区不同',1198,821,37,chalk)})
 })
}
function negative(){
 section='没有目标时';detail='NO TARGET   /   33';
 let u=k(251.94,.55);
 if(u<1){
  let cam=blend(frame(700,394,1.39),close(11,1235,475,5.8,Z),k(247.3,3.02));photoScene(Z,cam,.12);darkSides(0,.95,1105);
  layer(1-k(251.43,.48),()=>{
   text('找画面中心附近的',105,265,48,chalk);text('卡车',94,402,108,mint);
   enter(248.07,d=>{tag(Z,cam,11,1,coral,{dy:-16});text('直接选号选了 11 号',108,643+20*d,44,coral)});
   enter(249.83,d=>text('实际无目标，固定复查拒答',108,776+20*d,39,chalk));detail='S0001   /   NO TARGET'
  })
 }
 layer(u,()=>{
  screen(paper);text('33 道无目标题',105,196,62,ink);text('误报率',1810,199,37,dim,'right');
  const y1=421,y2=670;
  for(let i=0;i<2;i++){
   let m=i?'E_fixed':'A',v=sm.no_target[m],key=i?'固定复查':'直接选号',color=i?blue:rust,y=i?y2:y1;
   let when=i?258.31:252.59,a=on(when,.55);
   layer(a,()=>{
    text(key,108,y-22,42,ink);mono(i?'E_FIXED':'A',109,y+45,32,dim);
    for(let j=0;j<33;j++){
     let x=385+j*34,q=on(when+.34+j*.044,.46),res=D.dots[j+200][m];let h=88*q;
     let fill=res==='error'?'#687478':res==='miss'?color:'#d8ddda';
     box(x,y+44-h,29,h,fill);if(res==='error')line([[x+5,y+32],[x+24,y-28]],chalk,3)
    }
    enter(when+1.48,d=>{num(pc(v.false_alarm),1810,y-13+19*d,88,color,'right');mono(stats.false[i]+' / 33',1806,y+67,30,dim,'right')})
   })
  }
  enter(255.68,d=>{text('每列为同一道题',387,305,27,dim);box(1010,293,22,22,'#d8ddda');text('拒答',1052,304,27,dim);box(1237,293,22,22,'#687478');text('运行错误',1278,304,27,dim)});
  enter(261.14,d=>{arr(174,779,174,881-d*40,blue,7);text('误报率降低',257,847+19*d,55,ink);num(((sm.no_target.A.false_alarm-sm.no_target.E_fixed.false_alarm)*100).toFixed(1),590,833+20*d,104,blue);
    text('个百分点',804,846+20*d,52,ink);text('小样本观察，仍有 17 题误报',1805,853,30,dim,'right')})
 })
}
function conclusion(){
 section='什么时候多看一眼';detail='S0255   /   S0155   /   S0001';
 screen(dusk);
 let g=on(267.49,1.26);
 for(let i=0;i<3;i++){
  let x=67+600*i,rec=[B,J,Z][i],id=[1,1,11][i],q=on(266.52+.27*i,.97),a=on([269.27,271.39,273.12][i],.51),end=on(275.61,1.06);
  let s=[1.67,1.65,.85][i]*(1+.08*sin(t*.49+i*.74));
  let cam=close(id,x+289,481,s,rec);
  if(i===1)cam=frame(963,300,s,x+348,473);
  let h=566,top=198+91*(1-q);
  layer(q,()=>{
   view(rec,cam,x,top,574,h,.48*(1-a)+.15);c.save();clip(x,top,574,h);
   box(x,top,574,205,grad(0,top,0,top+205,[0,'#04111eee'],[1,'#05131b00']));
   mono('0'+(i+1),x+35,top+52,34,mint);let b=arc(cam,id,rec);
   layer(a,()=>{
    if(i===0){let [xx,y,w,h]=rect(cam,B.boxes[1]);bracket(xx,y,w,h,mint,22,4)}
    if(i===1){line([[x+178,top+76],[x+178,top+h-20]],mint,2,[11,9]);line([[x+18,top+337],[x+556,top+337]],mint,2,[11,9]);bracket(...rect(cam,J.boxes[1]),mint,21,4)}
    if(i===2)mono('NONE',x+287,top+284,62,mint,'center')
   });c.restore();
   layer(a,()=>{box(x,top+h,574*a,5,mint);X(['放大看细节','保住全局','坦诚说没有'][i],x+287,855+22*(1-a),54,chalk)})
  })
 }
 layer(on(275.56,.79),()=>{
  band(0,205,'#05111bba','#05111b00');X('何时需要多看一眼？',960,145,41,mint)
 })
}


const peaks=require('./voice_peaks.json'),brass='#eed6a1',snow='#faf4e6';
function stellar(bg){
 box(0,0,W,H,'#030d15');
 let grad1=c.createRadialGradient(342+9*(t-280),205,4,342+9*(t-280),205,1366);
 grad1.addColorStop(0,'#113440');grad1.addColorStop(.53,'#091c28');grad1.addColorStop(1,'#030d16');box(0,0,W,H,grad1);
 layer(bg,()=>{
 for(let i=0;i<109;i++){
  let r=210+((i*73)%1011),a=i*17.9+t*(.007+.00026*(i%19)),v=(.5+.48*sin(1.17*t+i)),x=960+r*cos(a),y=540+r*sin(a);
  layer(v,()=>{ring(960,540,r,'#e7dab239',1,a-.032-i%6*.011,a);dot(x,y,.6+(i%5)*.36,brass)})
 }
 for(let r of [721,943,1020])ring(960,540,r,'#e1f9ff17',1)
 })
}
function seal(x,y,s,q){
 c.save();c.translate(x,y);c.rotate((1-q)*.33);c.scale(s,s);bracket(-40,-40,80,80,brass,23,5);ring(0,0,22,brass,3,0,2*PI*q);dot(0,0,6,brass);c.restore()
}
function finale(){
 section='只多看一眼，应该看哪里？';detail='AIF–02    /    05:08';
 if(t>=294)mode='silent';
 let fog=k(292.91,1.97);
 stellar(1-fog*.55);
 if(t<290.41){
  let draw=win(280.56,290.14,.47);
  layer(draw,()=>{
   let m=k(282.11,2.88),items=[R,A,B,J,Z],pull=k(286.28,1.11);
   for(let i=0;i<5;i++){
    let rec=items[i],img=baked[rec.im],x=960+(i-2)*(377-88*pull);
    let u=on(280.78+.1*i,.9),dz=sin(i*.92+.72*t),w=mix(345,245,pull),h=w*.645,y=mix(349,317,pull)-Math.pow(2-i,2)*9+(1-u)*180+dz*8;
    let q=on(283.64+i*.56,.58);
    layer(u,()=>{let l=x-w/2;
      c.save();clip(l,y,w,h);c.drawImage(img,l,y,w,h);box(l,y,w,h,'rgba(3,17,28,'+(.56-.51*q)+')');c.restore();
      rule(l,y-12,w*q,brass);
      mono(rec.id.toUpperCase(),x,y+h+39,26,gray,'center');
      for(let j=0;j<14;j++)box(l+5+j*(w-10)/14,y-30,10,7,'#f1deba72')
    })
   }
   layer(1-k(286.18,.46),()=>{
     X(t<283.79?'从一张图，到一部短片':'数据  /  实验  /  动画渲染',960,770,55,snow)
   });
   layer(on(286.61,.44),()=>{
    const idx=Math.round((t-280.5)*240);
    for(let j=-165;j<=165;j++){
     let x=960+j*4.75,h=2+Math.pow(peaks[idx+j]||0,.58)*167*(1-Math.abs(j/166)**2);
     box(x,701-h,2.8,h*2,Math.abs(j)<3?snow:brass+'a8')
    }
    box(959,601,2,200,snow);
    X('配乐与声音',960,857,41,brass)
   })
  })
 }
 layer(win(290.12,294.10,.49),()=>{
   let v=on(290.03,1.22);seal(960,260,1.04+v*.17,v);
   X(credits.title,960,478+(1-v)*37,108,snow);
   mono(credits.subtitle,960,620,36,brass,'center');
   rule(530,717,860*v,'#efd29568');
   enter(291.61,d=>fit(credits.intro_caption,960,803+23*d,32,1580,pale,'center'))
 });
 layer(win(294.15,305.63,.55),()=>{
   let pan=on(294.16,.91);
   seal(115,96,.52,1);text(credits.title,180,97,50,snow);
   mono(credits.subtitle,1826,102,27,brass,'right');
   rule(90,160,1742*pan,'#eed6a185');
   line([[957,195],[957,911]],'#eed6a143',1.8);
   for(let [i,r] of credits.members.entries()){
    let left=i<5,x=left?101:1012,idx=i%5,y=228+idx*144;
    let a=on(294.19+idx*.105+(left?0:.10),.68);
    let {role,credit,scope}=r;
    const special=role.includes('原声配乐');
    if(special)scope=scope.replace('210 秒 ','');
    layer(a,()=>{
     let dy=18*(1-a);text(role,x,y+dy,28,brass);
     if(credit)fit(credit,x,y+46+dy,37,796,snow,'left',cn);
     fit(scope,x,y+(credit?93:53)+dy,credit?25:32,788,credit?pale:snow);
     if(idx!==4)rule(x,y+120,783,'#bbced321')
    })
   }
   rule(91,943,1737,'#eed6a178');
   enter(301.45,d=>{text(credits.footer_supervision.role,101,996+14*d,31,brass);text(credits.footer_supervision.credit,1827,996+14*d,31,snow,'right')},.87)
 });
 layer(on(305.49,.48),()=>{
   let q=on(305.48,.75);seal(960,290,1.05,q);
   let [title,action]=credits.closing_cta.split(' · ');
   fit(title,960,502+15*(1-q),84,1670,snow,'center');
   fit(action,960,695,44,1600,mint,'center');rule(837,816,246*q,brass)
 })
}

function scene(){
 section='航拍目标搜索';detail='';light=false;mode='';
 if(t<11)opening();
 else if(t<27.5)question();
 else if(t<44.5)gallery();
 else if(t<61.5)coverage();
 else if(t<82)matrix();
 else if(t<102.5)weights();
 else if(t<125.5)duel();
 else if(t<146)yellow();
 else if(t<158)recover();
 else if(t<176)redCar();
 else if(t<198.5)counter();
 else if(t<225)overload();
 else if(t<247)paired();
 else if(t<266.5)negative();
 else if(t<280.5)conclusion();
 else finale();
 meta();
}
const cuts=[27.5,44.5,61.5,102.5,125.5,158,198.5,225,247,266.5,280.5];
return time=>{
 t=time;alerts=[];printed=[];c.save();box(0,0,W,H,dusk);
 scene();
 for(let b of cuts){
  let u=(t-b)/.55+.5;
  if(u>0&&u<1){

   // Pull a slanted, full-height matte over the edit point.


   let l=mix(-120,2420,smooth(max(0,(u-.5)*2))),r=mix(-120,2420,smooth(min(1,u*2)));
   path([[l,0],[r,0],[r-383,H],[l-383,H]],b===61.5||b===225?blue:ink);
   path([[r-21,0],[r+1,0],[r-382,H],[r-404,H]],mint);
   path([[l,0],[l+6,0],[l-377,H],[l-383,H]],mint)
  }
 }
 if(t>175.12&&t<176.62)box(0,0,W,H,'rgba(0,6,12,'+(.96*win(175.12,176.62,.45))+')');
 if(t>307.55)box(0,0,W,H,'rgba(0,0,0,'+k(307.55,.44)+')');
 c.restore();return alerts;
}
}
module.exports=makeFilm;
