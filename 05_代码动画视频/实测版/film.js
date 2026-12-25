function makeFilm(canvas,create,images,D,T){
'use strict';
const c=canvas.getContext('2d'), W=1920,H=1080, tau=Math.PI*2;
const ink='#0a1725', navy='#102237', chalk='#fffaf0', paper='#f4f1e8', mint='#82ffde', gray='#b9c8d4', blue='#1449dc', gold='#ffce5a';
const [R,B]=D.examples, E=R.reviews.E,F=R.reviews.E_fixed,U=B.reviews.E;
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
   if(z<26||X<38||X+w>1882||rect[1]<36||rect[3]>1044)alerts.push('margin '+s);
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
const wall=baked.at(-1);
const tiles=D.dots.map((_,i)=>{const v=create(100,100);v.getContext('2d').drawImage(wall,i%20*100,Math.floor(i/20)*100,100,100,0,0,100,100);return v});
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
function stamp(){
 const light=(t>=20&&t<34)||(t>=78&&t<86),col=light?ink:chalk,acc=light?blue:mint,im=t<56?'S0030':t<75?'S0255':'FULL EVAL';
 if(!light)box(0,0,W,158,grad(0,0,0,158,[0,'#061321c9'],[1,'#06132100']));
 bracket(73,57,41,41,acc,13,4);dot(93,77,5,acc);
 text('AIF–02',139,78,30,col,'left',code);
 line([[268,62],[268,94]],col+'85',2);
 text('航拍目标搜索',294,78,27,col);
 text('离线实测   /   Qwen3-VL   /   '+im,1847,78,27,col,'right',cn);
 const shot=T.shots.find(s=>s.start<=t&&s.end>t);
 if(shot.line){
   let w=width(shot.line,36)+92;
   box(960-w/2,972,w,78,'#061322f5',6);
   box(960-w/2+20,1001,6,21,mint);text(shot.line,965,1011,36,chalk,'center')
 }
}
function wipe(at,col=blue,span=.5){
 let u=lim((t-at)/span+.5);if(u<=0||u>=1)return;
 const x=mix(-550,2470,smooth(u)),d=180*sin(PI*u);
 path([[x,0],[x+d,0],[x-420+d,1080],[x-420,1080]],col)
}
function field(col=paper){
 box(0,0,W,H,col);const dark=col!==paper;
 for(let y=160;y<952;y+=64)for(let x=62+(t*14%64);x<1870;x+=64)box(x,y,2,2,dark?'#ffffff22':'#12233b22');
 pluses(dark?'#f9f9f956':'#0a172559');
}
function arrow(x,y,X,Y,col,l=4){let a=Math.atan2(Y-y,X-x);line([[x,y],[X,Y]],col,l);for(let u of [-1,1])line([[X,Y],[X-24*cos(a+u*.56),Y-24*sin(a+u*.56)]],col,l)}
function wide(s=1){return frame(700,404,1.375*s,960,522)}
function intro(){
 if(t<2){
  let cam=blend(wide(1.035),wide(1),fast(t/2));photo(0,cam,.19);tone(.43,.51);
  for(let [i,id] of ['1','3','6','7','5','4','2'].entries()){
    const z=[0,.5,.5,1,1,1.5,1.5][i],p=on(z-.012,.29);
    aim(cam,id,p,{down:id==='7'||id==='4',dx:id==='7'?25:id==='6'?-20:0,col:mint});
    let [x,y]=point(cam,...mid(R.boxes[id]));
    layer(win(z,z+.48,.085),()=>ring(x,y,46+105*on(z,.52),mint,4*(1-on(z,.63))+.4));
  }
  const x=200+1460*t/2;box(x-148,0,148,H,grad(x-148,0,x,0,[0,'#78ffdb00'],[1,'#78ffdb23']));line([[x,150],[x,978]],mint+'8a',2)
 }else if(t<4.5){
  let h=on(2,.36),p=on(2.5,.47),q=on(3.5,.45),out=k(4.15,.35);
  photo(0,frame(706,439,1.48+.10*(t-2)),.78);
  layer(1-out,()=>{
   const X=144+62*(1-h);
   box(117,254,7,424,mint);
   text('满屏相似目标，',X+22,294,54,chalk);
   layer(h,()=>text('只多看一眼，',X+12,466,137,chalk));
   layer(p,()=>text('你看哪里？',X+9,691+(1-p)*108,178,mint));
   const x=1420+21*(t-3),y=526;
   layer(h,()=>{
    const r=273*h;ring(x,y,r+26,mint+'40',2);
    layer(1,()=>{c.beginPath();c.arc(x,y,r,0,tau);c.clip();photo(0,close(2,x+34-54*q,y,5.8+.46*p),.12)});
    dial(x,y,r+3,h);bracket(x-198,y-109,396,218,chalk,37,6);
    line([[x+218,y+250],[x+263,y+296]],mint,13)
   })
  })
 }else if(t<8){
  let cam=frame(696+16*(t-4.5),420,1.51+.063*(t-4.5),968,515);
  photo(0,cam,.22);tone(.84,.9);
  const p=on(4.5,1.62);
  let pts=[];for(let i=0;i<=160*p;i++){let u=i/160;pts.push(point(cam,100+1200*u,444-106*u+167*u*u))}
  if(pts.length>2){line(pts,ink+'8a',11);c.lineDashOffset=-88*t;line(pts,mint,5,[26,15]);arrow(...pts.at(-3),...pts.at(-1),mint)}
  layer(on(4.5,.32),()=>{text('在弯曲道路上行驶的白色汽车。',110,219,69);rule(112,295,995*p,mint)});
  for(let [i,s] of ['白色车身','正在行驶','位于弯道'].entries()){
    let z=on(5+i*.5,.44),x=513+447*i;
    layer(z,()=>{let y=829+40*(1-z);box(x-197,y-51,394,102,'#081624ef',51);ring(x-128,y,29,mint,3);text(i+1,x-128,y,30,mint,'center',code);text(s,x+34,y,42,chalk,'center')})
  }
 }else if(t<12){
  let p=k(8,.78),q=k(11.45,.55),u=t-8;
  photo(0,wide(),.4);
  for(let i=0;i<2;i++){
   let x=i?1440:480,cam=blend(wide(),close(i+1,x,507,3.05+.27*u),p);
   if(i===0)cam=blend(cam,close(1,680,458,5.8),q);
   layer(1,()=>{clip(i===0?0:960+970*q,0,i===0?961+970*q:960,1080);photo(0,cam,.135);tone(.54,.6);
    const [X,Y]=point(cam,...mid(R.boxes[i+1]));let g=on(9+i,.46);
    focus(X,Y,247,.44);dial(X,Y,223+25*(1-g),g*(1-q));
    aim(cam,i+1,on(8+.5*i,.5),{tag:false});
    layer((1-q)*p,()=>{text('0'+(i+1),x,815,98,chalk,'center',big);tickRail(x-126,896,252,lim((t-8-i*.5)/3),mint)})
   })
  }
  layer(1-q,()=>box(957+970*q,0,6,1080,chalk))
 }
}

function portrait(){
 const j=t<16?0:1,st=j?16:12,u=t-st,move=k(16,.63);
 const one=close(1,680-20*min(4,t-12),458,5.8+.28*min(4,t-12));
 const two=close(2,1230+14*u,518,5.8+.31*u);
 let cam=blend(one,two,move);
 photo(0,cam,.04);tone(.5,.72);if(t<16.2){let bottom=cam[2]+788*cam[0];box(0,bottom-121,W,122,grad(0,bottom-121,0,bottom,[0,'#07172900'],[1,'#09182afa']))}
 const id=j+1,[X,Y]=point(cam,...mid(R.boxes[id])),l=win(st,st+4,.4);
 const active=j?l*move:l;
 layer(active,()=>{
   focus(X,Y,351,.66);dial(X,Y,335+17*cos(u*1.65),1);aim(cam,id,1,{tag:false});
   let p=on(st+.5,.64),a=j?108:1148;let z=on(st+1.5,.52);
   text('0'+id,a,260,127,mint,'left',big);text('号车',a+153,284,47,chalk);
   rule(a,365,600*p,mint);
   layer(p,()=>{text(j?'白色车身':'白色车顶',a,454,79,chalk);text(j?'颜色判断更确定':'两端仍能看到红色',a,563,43,chalk)});
   layer(z,()=>{
     text('模型判断',a,708,30,gray);text('符合',a+173,708,39,mint);
     text('可靠度',a,795,30,gray);text(j?'1.0':'0.5',a+173,794,54,mint,'left',code);
     tickRail(a+326,796,276,z*(j?1:.5),mint)
   });
   let px=j?X+108:X-12,py=j?Y-59:Y-10;
   let sy=j?Y-187:Y-210,ex=j?844:1020;
   layer(p,()=>{
    let ix=mix(px,ex,p);
    line([[px,py],[px,sy],[ix,sy]],ink+'bb',9);c.lineDashOffset=-t*76;line([[px,py],[px,sy],[ix,sy]],mint,5,[16,10]);arrow(px,py-49,px,py,mint)
    dot(px,py,6,mint);
   })
 })
}
function thumb(id,x,y,w,h,rec=R,s=1){
 let b=rec.boxes[id],a=mid(b),sw=(b[2]-b[0])*s,sh=sw*h/w;
 let l=max(0,min(a[0]-sw/2,baked[rec.im].width-sw)),u=max(0,min(a[1]-sh/2,baked[rec.im].height-sh));
 crop(rec.im,[l,u,l+sw,u+sh],x,y,w,h)
}
function heading(title,sub=''){
 text(title,121,201,63,ink);
 if(sub)text(sub,1795,207,31,blue,'right');
 rule(120,273,1680,ink);
}
function check(x,y,ok,col,sz=20){
  if(ok)line([[x-sz,y-1],[x-sz*.27,y+sz*.65],[x+sz,y-sz*.68]],col,5);
  else for(let q of [1,-1])line([[x-sz*.7,y-q*sz*.7],[x+sz*.7,y+q*sz*.7]],col,5)
}
const names=['白色车身','正在行驶','位于弯道'];
function evidence(){
 field();
 if(t<24){
   heading('都是「符合」，把握有多大？','模型的逐项判断');
   const g=on(20);
   for(let i=0;i<2;i++){
    let x=876+i*612;
    const h=k(23.58,.72);
    thumb(i+1,mix(x-195,128+i*340,h),326+32*h,235+65*h,111+89*h,R,mix(1.4-.028*(t-20),1.53,h));
    layer(1-k(23.37,.24),()=>text(i+1+' 号',x+125,391,49,ink,'center'));
   }
   for(let j=0;j<3;j++){
    const y=536+j*148,p=on(20.5+j*.5,.5);
    rule(122,y+73,1678,ink+'36');
    layer(win(21.5+j*.5,22.55+j*.5,.34)*.78,()=>box(120,y-70,1680,140,'#daebff'));
    layer(p*(1-k(23.48,.47)),()=>{text('0'+(j+1),140,y,35,blue,'left',code);text(names[j],265+32*(1-p),y,48,ink);
     for(let i=0;i<2;i++){
      let x=876+612*i,m=R.checks[i][j][1];
      check(x-167,y,true,blue);text('符合',x-121,y,40,ink);text('× '+m.toFixed(1),x+32,y,49,blue,'left',code);
      box(x-118,y+43,310,7,'#ccced1');box(x-118,y+43,310*m*p,7,blue)
     }
    })
   }
   layer(win(22,23.9,.34),()=>{let x=1314;line([[x,471],[x-34,471],[x-34,745],[x,745]],blue,5)})
 }else if(t<28){
  heading('等权核验','C    /    符合 +1　不符 −1　未知 0');
  for(let i=0;i<5;i++){
    let p=on(24+i*.25,.6),x=128+i*340,y=358+48*(1-p),lit=(i===0?on(26,.46):0);
    if(i<2){
      let z=k(23.58,.72);
      thumb(i+1,mix(681+i*612,x,z),326+32*z,235+65*z,111+89*z,R,mix(1.288,1.53,z))
    }
    layer(p,()=>{
      if(i>=2)thumb(i+1,x,y,300,200,R,1.53+.1*sin(t*1.4+i));
      box(x,y+200,300,176,lit>.5?blue:chalk);
      text(i+1+' 号',x+27,y+249,38,lit>.5?chalk:ink);
      text(R.C.scores[i+1].toFixed(3),x+26,y+328,60,lit>.5?chalk:blue,'left',code);
      layer(lit,()=>bracket(x-9,y-9,318,394,blue,48,7))
    })
  }
  layer(on(26),()=>{text('并列第一',132,852,44,ink);arrow(366,852,366+220*on(26,1.05),852,blue);layer(on(26.5,.75),()=>text('按候选顺序，先取 1 号',651,852,44,blue))})
 }else{
  heading('哪条线索能把它们分开？','D    /    未知不计入正反分布');
  let p=k(31.68,.55);
  for(let i=0;i<7;i++)text(i+1+' 号',525+124*i,361,30,ink,'center');
  text('区分权重',1579,361,32,blue,'center');
  for(let i=0;i<3;i++){
    const y=478+i*145,u=on(28+i*.5,.58),value=R.D.weights[i];
    layer(u,()=>{
     const q=i===2?win(29.5,32,.38):p;
     if(i!==2)layer(p,()=>rule(110,y+64,1695*k(31.83+i*.35,1.34),blue));
     layer(q*.95,()=>box(112,y-65,1696,130,'#dbe4fe',4));
     text(names[i],149,y,45,ink);
     for(let j=0;j<7;j++){
       const x=525+124*j,state=R.checks[j][i][0],yes=state==='match';
       dot(x,y,34,yes?blue:'#465470');check(x,y,yes,chalk,17)
     }
     let g=on(30+i*.5,.85);
     if(i<2){
       let r=k(32+i*.5,1.13);
       layer(win(32+i*.5,33.5+i*.5,.2),()=>{
         let x=525+744*r;
         box(x-8,y+40,16,13,blue);
         rule(525,y+49,744*r,blue);
         for(let j=0;j<7;j++){
           const dist=lim(1-Math.abs(x-(525+124*j))/159);
           if(dist>.01)ring(525+124*j,y,37+5*dist,blue,6*dist)
         }
       })
     }
     tickRail(1380,y+25,252,value/2*g,blue);layer(g,()=>text('×'+value.toFixed(2),1794,y,40,blue,'right',code))
    })
  }
  layer(on(29.5),()=>text(p<.5?'7 个都符合，这一项权重最低。':'5 个符合，2 个不符，前两项权重更高。',960,899,36,blue,'center'))
 }
}
function ranking(){
 photo(0,frame(690+73*(t-34),412,1.86+.032*(t-34)),.23);
 box(0,0,W,H,'#072eb7d8'); tone(.37,.4);
 for(let j=0;j<2;j++){
   let x=j?1630:290;
   let y=438+255*(j?k(34,1.12):1-k(34,1.12));
   layer(on(35.2,.78),()=>dial(x,y,115+11*cos(t*1.4),.42));
 }
 const K=lim((t-34)/1.12),sh=smooth(K/.27)*smooth((1-K)/.27),v=smooth((K-.23)/.54);
 text('动态加权',960,209,68,chalk,'center');
 text('区分权重  ×  可靠度  ×  判断值',960,308,36,chalk,'center');
 for(let i=0;i<2;i++){
   const x=960+(i?1:-1)*474*sh,y=490+217*mix(i,1-i,v),lead=(K<.5?i===0:i===1);
   let l=x-450;
   box(l+10,y-78,900,176,'#06193694',6);box(l,y-88,900,176,lead?mint:chalk,6);
   text(lead?'#1':'#2',l+37,y,66,ink,'left',big);thumb(i+1,l+167,y-68,246,136,R,1.55-.04*sin(t*2));
   text(i+1+' 号',l+454,y,52,ink);
   let ratio=R.D.scores[i+1];
   box(l+455,y+51,389,7,ink+'22');box(l+455,y+51,389*ratio*on(35+i*.5,1.46),7,blue)
   const num=(K<.5?R.C:R.D).scores[i+1];text(num.toFixed(3),l+856,y,66,blue,'right',code);
 }
 layer(on(35.5,.65),()=>{if(t<37.5)text('第 1 名    2 号车',960,891,41,mint,'center');else {text('一次放大机会，给谁？',960,891,48,chalk,'center');rule(694,947,532*k(37.5,2.38),mint)}})
}

const camReview=frame(584,475,1.16,960,556);
function mini(x,y,im,regions,w=363){
 const s=w/im.width,h=im.height*s;let l=x-w/2,u=y-h/2;
 c.drawImage(im,l,u,w,h);box(l,u,w,h,'#09182944');edge(l,u,w,h,chalk+'99',2);
 for(let b of regions){
  let [x0,y0,r,d]=b;edge(l+x0*s,u+y0*s,(r-x0)*s,(d-y0)*s,mint,4)
 }
}
function pullout(rec,v,cam,C,Y,S,p,a){
 let [l,u,w]=rect(cam,v.rect);
 let side=mix(w,S,p),x=mix(l,C-S/2,p),y=mix(u,Y,p);
 layer(1,()=>{
   clip(x,y,side,side);crop(rec.im,v.rect,x,y,side,side);
   layer(p,()=>{
     let [X,U]=mid(rec.boxes[v.chosen]),dx=(X-v.rect[0])/(v.rect[2]-v.rect[0]),dy=(U-v.rect[1])/(v.rect[3]-v.rect[1]);
     let z=1+a*.12*p;
     c.drawImage(baked[v.im],x-side*(z-1)*dx,y-side*(z-1)*dy,side*z,side*z);
     layer(a,()=>dial(x+side*dx,y+side*dy,rec===B?157:61+7*sin(t*3),.87));
   });
 });
 edge(x,y,side,side,mint+'de',2);bracket(x,y,side,side,mint,35,6);
}
function reveal(rec,id,cam,at,x,y,title){
 let ok=on(at,.58),[l,u,w,h]=rect(cam,rec.gt);
 layer(ok,()=>{
   c.lineDashOffset=-t*28;c.setLineDash([19,9]);edge(l-3,u-3,w+6,h+6,gold,6);c.setLineDash([]);
   let m=49*(1-ok);bracket(l-15-m,u-15-m,w+30+m*2,h+30+m*2,gold,39,6);
   box(x-33,y-95,580,270,'#061626ef',6);box(x-33,y-95,9,270,gold);
   text(title,x+16,y-28,57,chalk);
   text('原图标注',x+16,y+66,35,gold);text('IoU  '+rec.ious[id].toFixed(3),x+203,y+67,41,gold,'left',code)
 })
}
function compare(){
 const cam=blend(frame(676,411,1.42),camReview,k(40,1.13));
 const p=k(42,.6)*(1-k(50.5,.6)),z=k(51.1,1.62);
 let C=blend(cam,close(2,1305,497,5.55+.22*(t-51.1)),z);
 photo(0,C,.16+.63*p);tone(.57,.64);
 if(t<42){
  for(let [i,v] of [E,F].entries()){
    const g=on(41-i*.5,.49),[x,y,w]=rect(cam,v.rect);
    layer(g,()=>{
      let h=(1-g)*42;
      box(x,y,w,w,'#88ffdc16');edge(x-h,y-h,w+2*h,w+2*h,mint,3);bracket(x-h,y-h,w+2*h,w+2*h,mint,37,6);
      let m=x+w/2;flag(i?'固定复查   /   第 1 名':'选择性复查   /   查疑点',m,max(150,y-45));
      layer(win(41-i*.5,42,.19),()=>line([[x,y+w*g],[x+w,y+w*g]],mint,3))
    })
  }
 }
 if(t>=42&&t<51.1){
   const a=win(45,50.5,.4)*(.78+.22*cos(t*2.1));
   for(const [i,v] of [E,F].entries()){
    const x=438+i*1044,sz=523;
    pullout(R,v,camReview,x,241,sz,p,i?win(43,45,.22):a);
    layer(k(42.5,.35)*(1-k(50.5,.25)),()=>{
      text((i?'固定复查':'选择性复查')+'   /   '+v.chosen+' 号',x,176,46,chalk,'center');
      if(t<45){text(i?'查看第一名':'核实车身颜色',x,850,42,mint,'center')}
      else if(t<48){
        text('正在行驶',x,815,32,gray,'center');
        const curr=v.before[1][1],after=v.after[1][1];
        text('符合 ×'+curr.toFixed(1),x-57,891,40,chalk,'right');
        layer(on(46.5,.41),()=>{arrow(x-28,891,x+28,891,mint);text('符合 ×'+after.toFixed(1),x+57,891,40,mint)})
      }else{
        let id=v.chosen;
        text(id+' 号得分',x,815,31,gray,'center');
        text(R.D.scores[id].toFixed(3),x-60,889,50,chalk,'right',code);arrow(x-34,889,x+34,889,mint);
        text(v.rank.scores[id].toFixed(3),x+60,889,50,mint,'left',code)
      }
    })
   }
   layer(win(42.5,50.55,.3),()=>{
     text('原图定位',960,319,33,chalk,'center');mini(960,472,baked[0],[E.rect,F.rect],364);
     text('512 × 512',960,657,42,mint,'center',code);text('每种策略一次',960,724,29,gray,'center');
     layer(on(48.5,.37),()=>flag('都选 2 号',960,857))
   })
 }
 if(t>=51.1){
  let a=on(51.1,.55);
  let [x,y]=point(C,...mid(R.boxes[2]));
  focus(x,y,312,.57);dial(x,y,327+sin(t*2)*18,a*.88);
  layer(1-k(52.77,.23),()=>{aim(C,2,a,{tag:false});layer(on(51.5),()=>{text('两种复查',151,414,60,chalk);text('都选 2 号',141,569,120,mint)})});
  reveal(R,2,C,53,181,482,'2 号命中');
  layer(on(53.5),()=>text('弯道上的白车',197,745,47,chalk))
 }
}
function bus(){
 const wideB=frame(680,509,1.415,961,540);
 const person=close(13,660,409,4.34,B),street=frame(512,655,1.45,655,536);
 const out=close(1,664,537,2.51+.046*(t-72),B);
 const cam=blend(blend(blend(blend(frame(766,382,1.83),wideB,k(56,3.25)),person,k(59.57,.79)),street,k(62,.93)),out,k(72.6,.78));
 let p=k(66,.6)*(1-k(72,.6));
 photo(B.im,cam,.16+.67*p);tone(.7,.49);
 if(t<60){
  layer(win(56,60,.32),()=>{
    box(118,218,8,213,mint);text('第二题',158,246,46,mint);text('黄色公交车',150,359,111,chalk);
    text('在道路上行驶',162,494,46,chalk);
    const q=on(57,1.5);tickRail(162,568,567,q,mint);
    let x=1480-285*sin((t-56)*1.11),y=460+172*sin((t-56)*1.57);
    dial(x,y,135,win(56.5,59.82,.5)*.7)
  })
 }else if(t<62.5){
  focus(660,409,248,.67);aim(cam,13,on(60),{where:B,tag:false});
  const [x,y]=point(cam,...mid(B.boxes[13]));dial(x,y,136+42*(1-on(60,.73)),on(60));
  layer(win(60.2,62.5,.26),()=>{
    text('直接选择',1088,365,54,chalk);text('13 号',1079,539,137,mint);
    rule(1088,655,568*on(60.6),mint);text('框里是行人',1093,746,46,chalk)
  })
 }else if(t<66){
  let q=on(62.5,.56);aim(cam,1,q,{where:B,tag:false});let [bx,by]=point(cam,...mid(B.boxes[1]));dial(bx,by,230+13*sin(t*2.7),q*.63);
  layer(q,()=>{
   box(1040,214,710,633,'#061626ef',8);
   text('1 号   /   逐项核验',1100,296,46,chalk);
   for(let j=0;j<3;j++){
     let y=410+j*97;rule(1100,y-46,573,'#566578');
     layer(on(63+j*.5,.28),()=>{text(['公交车','黄色车身','在路上行驶'][j],1100,y,39);text('？  未知',1664,y,38,mint,'right')})
   }
   layer(on(64.5,.38),()=>flag('无匹配',1391,748,ink,chalk,43))
  })
 }else if(t<72.6){
  pullout(B,U,street,533,190,695,p,win(66.6,71.6,.6));
  layer(win(66.47,72.1,.28),()=>{
   if(t<69){
    text('同一处，只看一次',1017,310,69);
    mini(1234,582,baked[B.im],[U.rect],399);
    text('固定复查',1500,515,40,chalk);text('选择性复查',1500,622,40,chalk);
    let z=on(67.5,.9);for(let y of [515,622])line([[1487,y],[1487-36*z,y]],mint,5);
    layer(z,()=>text('共用同一张 512 × 512 裁剪',1028,841,40,mint))
   }else{
    text('1 号   /   复查后',983,268,56);
    for(let j=0;j<3;j++){
      const y=411+j*145,z=on(69+j*.5,.38);
      rule(987,y-66,776,'#8692a6');
      text(['公交车','黄色车身','在路上行驶'][j],989,y,37);
      text('未知',1261,y,37,gray);layer(z,()=>{arrow(1367,y,1425,y,mint);text('符合 ×1.0',1479,y,42,mint)})
    }
    layer(on(70.5),()=>flag('两种策略都选 1 号',1369,855))
   }
  })
 }else{
  const [x,y]=point(cam,...mid(B.boxes[1]));
  focus(x,y,370,.58);dial(x,y,417,win(72.6,75,.44)*.5);
  reveal(B,1,cam,73,1184,467,'1 号命中')
 }
}

const idx=D.dots.findIndex(a=>a.id===B.id);
function ending(){
 if(t<78){
   const z=k(75,2.85),n=1-z;
   const size=96*Math.exp(3.077*n),x=960-(idx%20+.5)*size+(idx%20-9.5)*size*z,y=540-(Math.floor(idx/20)+.5)*size+(Math.floor(idx/20)-4.5)*size*z;
   box(0,0,W,H,ink);
   for(let i=0;i<200;i++){
     const col=i%20,row=Math.floor(i/20),X=x+col*size,Y=y+row*size;
     if(X>W||X+size<0||Y>H||Y+size<0)continue;
     if(i===idx){
       const im=baked[B.im];c.drawImage(im,213,380,608,608,X,Y,size-3,size-3)
     }else c.drawImage(tiles[i],X,Y,size-3,size-3)
   }
   box(0,0,W,H,'rgba(3,17,31,'+(.22+.55*on(75,.35))+')');
   layer(win(75,78,.35),()=>{
     text('多看一眼，',960,394,83,chalk,'center');
     text('整体更准了吗？',960,583,126,mint,'center');
     rule(586,745,748*on(75.5,1.24),mint)
   })
 }else if(t<86){
  field();
  const g=k(78.63,1.09),mark=lim((t-80)/2.37);
  let count=0;
  for(let i=0;i<D.dots.length;i++){
   const v=D.dots[i],col=i%20,row=Math.floor(i/20),delay=(col*.62+row*.38)/16;
   const l=k(78+delay*.87,.86);
   const x=mix(96*col,126+48*col,l),y=mix(60+96*row,365+48*row,l),w=mix(93,40,l);
   const lit=v.e&&mark>delay;
   if(lit)count++;
   const a=lit?on(80+delay*2.37,.29):0;
   const dx=mix(0,4,a);
   c.drawImage(tiles[i],x,y,w,w);
   box(x,y,w,w,'rgba(244,241,232,'+l*.68+')');
   if(lit)box(x+4-dx,y+4-dx,w-8+dx*2,w-8+dx*2,blue);
   layer(win(83+delay,84.3+delay,.21),()=>{if(v.fixed)check(x+20,y+20,true,chalk,10)})
  }
  layer(k(78.94,.82),()=>heading('200 道单目标题','命中标准    IoU ≥ 0.5'));
  layer(g,()=>{
    box(126,888,27,27,blue);text(t<83?'选择性复查命中':'两种复查共同命中',175,902,30,ink);
    text('每格一道题',1078,902,30,ink,'right')
  })
  layer(on(79.95),()=>{
    text(String(count),1193,439,170,blue,'left',big);text('/ 200',1413,474,74,ink,'left',big);
    rule(1196,576,574,ink);
    for(let i=0;i<2;i++){
      const y=661+i*97;
      layer(on(80+i*.5),()=>{text(i?'固定复查':'选择性复查',1196,y,41,ink);
      if(mark<.96)tickRail(1496,y,265,mark,blue);
      else text('36.0%',1774,y,52,blue,'right',code)})
    }
    layer(on(83),()=>{box(1196,841,578,88,blue);text('改对 0 题     改错 0 题',1485,885,38,chalk,'center')})
  })
 }else{
   const p=on(86,.38);
   layer(1,()=>{clip(0,0,960,H);photo(0,close(2,554,499,4.12+.14*(t-86)),.56)});
   layer(1,()=>{clip(960,0,960,H);photo(B.im,close(1,1397,499,2+.14*(t-86),B),.56)});
   box(0,0,W,H,'#08152c5d');tone();
   layer(p,()=>{
    text('两种复查',960,372,64,chalk,'center');
    text('命中同样的 72 题',960,548+34*(1-p),123,mint,'center');
    const w=687*(.75+.25*on(86,1.8));bracket(960-w,263,2*w,452,chalk,58,6);
    text('直接选择   53%      /      固定复查   36%      /      选择性复查   36%',960,826,37,chalk,'center',cn)
   })
 }
}
return function draw(seconds){
 t=max(0,min(87.999999,seconds));alerts=[];printed=[];
 c.save();c.lineCap='butt';c.lineJoin='round';c.imageSmoothingEnabled=true;
 if(t<12)intro();else if(t<20)portrait();else if(t<34)evidence();else if(t<40)ranking();else if(t<56)compare();else if(t<75)bus();else ending();
 for(const z of [20,28,34,40,56,75,86])wipe(z,z===34||z===86?mint:blue,z===56?.7:.42);
 stamp();
 c.restore();return alerts;
}
}
