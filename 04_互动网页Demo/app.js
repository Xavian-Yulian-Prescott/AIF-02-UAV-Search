(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const data = window.AIF02_DATA;
  const names = {A:'直接选择',B:'长提示',C:'逐项核验',D:'动态加权',E:'选择性复查',E_fixed:'固定复查',W:'仅区分度',R:'仅可靠度'};
  const cats = {multi_distractor:'同类干扰',spatial_relation:'空间关系',fine_attribute:'局部属性',composite:'组合条件',no_target:'无目标'};
  const statuses = {match:'符合',mismatch:'不符',unknown:'未知'};
  const phases = ['现场投票','逐项核验','揭晓标注','动态加权','局部复查'];
  const filters = {all:'全部',gain:'改对',loss:'退化',neither:'同错'};
  const methods=Object.keys(names);
  const paths={
    focus:'M8 3H4a1 1 0 0 0-1 1v4m13-5h4a1 1 0 0 1 1 1v4M3 16v4a1 1 0 0 0 1 1h4m8 0h4a1 1 0 0 0 1-1v-4M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0Z',
    chart:'M4 3v17h17M9 15V9m5 6V5m5 10v-3',
    layers:'m2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
    full:'M3 9V4a1 1 0 0 1 1-1h5m6 0h5a1 1 0 0 1 1 1v5M3 15v5a1 1 0 0 0 1 1h5m6 0h5a1 1 0 0 0 1-1v-5',
    target:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 1v5m11 6h-5M12 23v-5M1 12h5m8 0a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
    time:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2',
    none:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM6 6l12 12',
    reset:'M3 4v6h6M3 10a9 9 0 1 1 1 7',
    right:'M4 12h16m-7-7 7 7-7 7',left:'M20 12H4m7 7-7-7 7-7',
    photo:'M3 4h18v16H3zM3 17l6-6 5 5 3-3 4 4M16 8h.1',
    zoom:'M11 7v8M7 11h8m4 0a8 8 0 1 1-16 0 8 8 0 1 1 16 0Zm-2 6 5 5',
    close:'m5 5 14 14M5 19 19 5',tick:'M4 12l5 5L20 6',
    folder:'M2 5h8l2 3h10v12H2z',offline:'M3 3l18 18M2 8l3-2M9 5q7-2 13 3M5 12q3-2 6-2m5 0 3 2m-11 4q4-3 8 0m-4 4h.01',
    list:'M4 6h1m4 0h11M4 12h1m4 0h11M4 18h1m4 0h11'
  };
  const icon=(k,n=22)=>`<svg aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
  const esc = x => String(x??'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
  const display=x=>x==null||x===''?'未测':esc(typeof x==='object'?JSON.stringify(x):x);
  const num=(x,n=2)=>Number.isFinite(x)?x.toFixed(n):'未测';
  const pct=x=>Number.isFinite(x)?num(100*x,1)+'%':'未测';
  const signed=x=>Number.isFinite(x)?(x>0?'+':'')+num(x,1):'未测';
  const btn=(action,text,cls='',attrs='')=>`<button class="${cls}" data-do="${esc(action)}" ${attrs}>${text}</button>`;
  let page=0, step=0, vote, current, opening, section=0, filter='all', counter=0, detail=0, timer;
  let failures=[], revealed=false, savedScroll=0;
  const s=data?.summary;
  function fit(){
    const scale=Math.min(innerWidth/1600,innerHeight/900);
    $('deck').style.transform='translate(-50%, -50%) scale('+scale+')';
  }
  window.addEventListener('resize',fit);
  fit();
  function notify(message){
    clearTimeout(timer);
    $('toast').textContent=message;
    $('toast').hidden=false;
    timer=setTimeout(()=>$('toast').hidden=true,2200);
  }
  function overlap(a,b){
    if(!a||!b)return 0;
    const area=r=>(r[2]-r[0])*(r[3]-r[1]);
    const shared=Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0]))*
                 Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]));
    return shared/(area(a)+area(b)-shared);
  }
  const boxFor=(r,label)=>r.candidates.find(c=>c.label===label)?.bbox;
  const hit=(r,p)=>p.error==null && (r.split==='no_target'?p.label===null:overlap(boxFor(r,p.label),r.gt_bbox)>=.5);
  const covered=r=>r.candidates.some(c=>overlap(c.bbox,r.gt_bbox)>=.5);
  function kind(r){
    if(r.split==='no_target')return 'no_target';
    return ['neither','loss','gain','both'][Number(hit(r,r.predictions.E))*2+Number(hit(r,r.predictions.E_fixed))];
  }
  function outcome(r){
    if(r.split==='no_target')return r.predictions.E.error?'运行错误':hit(r,r.predictions.E)?'正确拒答':'无目标误报';
    return ({...filters,both:'同对'})[kind(r)];
  }
  function choice(p){
    return p?.error?'运行错误':p?.label==null?'无匹配':esc(p.label)+' 号';
  }
  function result(r,p){
    if(p.error)return '<b class="bad" title="'+esc(p.error)+'">error</b>';
    const good=hit(r,p);
    return `<b class="${good?'good':'bad'}">${r.gt_bbox?(good?'命中':'未命中'):(good?'正确拒答':'误报')}</b>`;
  }
  function photo(path,title,cls=''){
    const url=data.assets?.[path];
    if(!url||!/^data:image\/(?:jpeg|png|webp|svg\+xml)[;,]/.test(url))
      return `<div class="missing">缺图 · ${esc(title)}<br>${esc(path||'未提供路径')}</div>`;
    return `<img class="${cls}" src="${esc(url)}" alt="${esc(title)}" draggable="false">`;
  }
  document.addEventListener('error',ev=>{
    const img=ev.target;
    if(img.tagName!=='IMG')return;
    const el=document.createElement('div');
    el.className='missing';
    el.textContent='图像解码失败 · '+img.alt;
    if(img.closest('.scene'))img.closest('.scene').replaceChildren(el);
    else img.replaceWith(el);
  },true);

  // 在固定投影坐标中布局。优先贴边，拥挤时搜索空位，最后缩图留边。
  function layout(records,w,h,iw,ih){
    const touch=(a,b,pad)=>a.x<b.x+b.w+pad&&a.x+a.w+pad>b.x&&a.y<b.y+b.h+pad&&a.y+a.h+pad>b.y;
    const measure=document.createElement('canvas').getContext('2d');
    measure.font='700 21px Arial';
    const nearEdge=records.some(o=>o.label&&Math.min(o.bbox[0]/iw,o.bbox[1]/ih,
      1-o.bbox[2]/iw,1-o.bbox[3]/ih)<.025);
    const pad=nearEdge?16:0;
    for(const factor of [1,.86,.72,.54]){
      const scale=Math.min((w-2*pad)/iw,(h-2*pad)/ih)*factor;
      const frame={x:(w-iw*scale)/2,y:(h-ih*scale)/2,w:iw*scale,h:ih*scale};
      const boxes=records.map(o=>{
        const [x,y,u,v]=o.bbox;
        return {...o,x:frame.x+x*scale,y:frame.y+y*scale,w:(u-x)*scale,h:(v-y)*scale};
      });
      const tags=[];
      for(const b of boxes){
        const tw=Math.max(39,Math.ceil(measure.measureText(b.text).width)+20),th=35;
        const valid=t=>t.x>=5&&t.y>=5&&t.x+t.w<=w-5&&t.y+t.h<=h-5&&
          !boxes.some(o=>touch(o,t,5))&&!tags.some(o=>touch(o,t,6));
        const tag=(x,y)=>({x:Math.round(x),y:Math.round(y),w:tw,h:th,b});
        const midX=b.x+(b.w-tw)/2,midY=b.y+(b.h-th)/2;
        const options=[];
        for(const y of [b.y-th-7,b.y+b.h+7]){
          for(const x of [midX,b.x,b.x+b.w-tw])options.push(tag(Math.max(6,Math.min(x,w-tw-6)),y));
        }
        for(const x of [b.x-tw-7,b.x+b.w+7])
          for(const y of [midY,b.y,b.y+b.h-th])options.push(tag(x,y));
        let best=options.find(valid);
        if(!best){
          let cost=Infinity;
          for(let y=6;y+th<=h-5;y+=8)for(let x=6;x+tw<=w-5;x+=8){
            const dist=(x-midX)**2+(y-midY)**2;
            if(dist>=cost)continue;
            const t=tag(x,y);
            if(valid(t)){cost=dist;best=t;best.far=true;}
          }
        }
        if(!best)break;
        tags.push(best);
      }
      if(tags.length===boxes.length)return {boxes,tags,frame};
    }
    return null;
  }
  function scene(host,r,phase,interactive=false){
    const w=host.clientWidth,h=host.clientHeight,truth=phase>=2;
    const route=[[],['A','C'],['A','C'],['D'],['E_fixed','E']][phase];
    const records=r.candidates.map(c=>{
      const keys=route.filter(k=>!r.predictions[k].error&&r.predictions[k].label===c.label);
      const state=keys.length||(interactive&&vote===c.label)?'picked':'';
      return {...c,state,text:[c.label,...keys].join(' · ')};
    });
    if(truth&&r.gt_bbox) records.push({bbox:r.gt_bbox,text:'GT',state:'truth'});
    const plan=layout(records,w,h,r.img_width,r.img_height);
    if(!plan){host.innerHTML='<div class="missing">画面过密，无法安全放置全部标签。请放大查看。</div>';return;}
    const {boxes,tags,frame}=plan;
    const style=o=>`left:${o.x}px;top:${o.y}px;width:${o.w}px;height:${o.h}px`;
    const picture=photo(r.thumb_rel_path,'样本 '+r.id);
    if(!picture.startsWith('<img')){host.innerHTML=picture;return;}
    const mark=(b,cls,rect,text='')=>{
      const action=interactive&&b.label?`data-do="vote:${esc(b.label)}"`:'';
      const edge=b.state==='truth'&&Math.min(b.x,b.y,w-b.x-b.w,h-b.y-b.h)<5?' edge':'';
      return `<div class="${cls} ${b.state}${edge}" style="${style(rect)}" ${action}>${esc(text)}</div>`;
    };
    const lines=tags.filter(t=>t.far).map(t=>{
      const x=t.x+t.w/2,y=t.y+t.h/2,b=t.b;
      return `<line x1="${x}" y1="${y}" x2="${Math.max(b.x,Math.min(b.x+b.w,x))}" y2="${Math.max(b.y,Math.min(b.y+b.h,y))}"/>`;
    });
    host.innerHTML=`<div class="photo" style="${style(frame)}">${picture}</div>
       <svg width="${w}" height="${h}" class="lines">${lines.join('')}</svg>`+
      boxes.map(b=>mark(b,'box',b)).join('')+tags.map(t=>mark(t.b,'tag',t,t.b.text)).join('');
  }
  function nav(){
    $('nav').innerHTML=['互动演示','评测统计','口径与反例'].map((name,i)=>
      btn('page:'+i,icon(['focus','chart','layers'][i])+name,page===i?'active':'',
        i&&!revealed?'aria-disabled="true" title="揭晓标注后开放"':'')).join('');
  }
  function stage(){
    const r=current;
    const phasesUI=phases.map((t,i)=>`<span class="${i===step?'now':i<step?'past':''}"><b>${i<step?icon('tick',17):i+1}</b>${t}</span>`).join('<i></i>');
    $('screen').innerHTML=`<div class="headline"><h1>只多看一眼，你会看哪里？</h1><div class="steps">${phasesUI}</div></div>
      <div class="stage">
        <article class="viewer">
          <div class="scene" id="map"></div>
          <div class="caption">
            <div class="sample">${icon('photo')}<strong>${esc(r.id)}</strong><span>${r.img_width} × ${r.img_height} px</span></div>
            <div class="legend"><i></i>候选框${step||vote!=null?'<i class="cyan"></i>当前选择':''}${step>=2&&r.gt_bbox?'<i class="gold"></i>数据标注':''}</div>
            ${btn('zoom',icon('zoom',22)+'放大','subtle')}
          </div>
        </article>
        <article class="panel">
          <div class="panelBody" id="panel">
            <div class="row"><b class="eyebrow">${icon(['target','list','focus','chart','layers'][step],23)}${['目标描述','逐项核验','标注揭晓','动态加权','局部复查'][step]}</b>
            <span class="timing">${step<=2?icon('time',18)+['0–10 秒','10–20 秒','20–30 秒'][step]:'开场后 · '+(step-2)+' / 2'}</span></div>
            <h2 class="query ${step?'compact':''}">${esc(r.query_zh||r.query_en)}</h2>
            ${[poll,verify,reveal,weight,review][step](r)}
          </div>
          <div class="actions">${step===0?btn('reset',icon('reset',20)+'重投','secondary',vote===undefined?'disabled':''):btn('back',icon('left',19)+'上一步','secondary')}
            ${btn('next',[vote===undefined?'跳过投票':'确认投票','揭晓标注','查看动态加权','对比局部复查','查看完整统计'][step]+icon('right'),'primary')}</div>
        </article>
      </div>`;
    scene($('map'),r,step,!step);
    if(step) $('mode').innerHTML=btn('reset',icon('reset',18)+'重新投票','subtle');
  }
  function poll(r){
    return `<p class="english" lang="en">${esc(r.query_en)}</p>
      <div class="voteHead row"><b>你的选择</b><span>${vote===undefined?'点击图中编号或下方选项':vote===null?'已选无匹配':'已选 '+esc(vote)+' 号'}</span></div>
      <div class="choices">${r.candidates.map(c=>btn('vote:'+c.label,esc(c.label),vote===c.label?'selected':'','aria-pressed="'+(vote===c.label)+'"')).join('')}</div>
      ${btn('none',icon('none',21)+'无匹配','none '+(vote===null?'selected':''),'aria-pressed="'+(vote===null)+'"')}`;
  }
  function card(r,k){
    const p=r.predictions[k];
    return `<div class="methodCard"><span><b>${k}</b> ${names[k]}</span><strong>${choice(p)}</strong>${p.error?'<small>'+esc(p.error)+'</small>':''}</div>`;
  }
  function unavailable(r){
    return '<p class="notice">'+(r.candidates.length?'核验记录不可用 · '+esc(r.predictions.C.error||'未提供三值证据'):'未检出候选，无可复查区域。')+'</p>';
  }
  function table(headers,rows,cls=''){
    return `<div class="scrollTable"><table class="${cls}"><thead><tr>${headers.map(c=>'<th>'+c+'</th>').join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(c=>'<td>'+c+'</td>').join('')}</tr>`).join('')}</tbody></table></div>`;
  }
  function verify(r){
    const header='<div class="pair">'+card(r,'A')+card(r,'C')+'</div>';
    if(!r.checks.length)return header+unavailable(r);
    const rows=r.conditions.map((cond,j)=>[esc(cond),...r.checks.map((row,i)=>{
      const cell=row[j];
      return btn('cell:'+i+'-'+j,statuses[cell[0]],'cell '+(i===detail&&j===column?'on':''));
    })]);
    return header+table(['条件',...r.candidates.map(c=>esc(c.label)+' 号')],rows,'matrix')+
      '<p class="note" id="evidence">'+evidence(r)+'</p>';
  }
  let column=0;
  function evidence(r){
    const cell=r.checks[detail][column], text=r.evidence?.[detail]?.[column];
    return esc(r.candidates[detail].label)+' 号 · '+esc(r.conditions[column])+' · 可靠度 '+cell[1]+
      (text?'　'+esc(text):'')+'<small>点击判断项可查看对应证据</small>';
  }
  function reveal(r){
    const rows=[['投票',vote===undefined?'已跳过':choice({label:vote}),vote===undefined?'—':result(r,{label:vote})],
      ...['A','C'].map(k=>[k+' '+names[k],choice(r.predictions[k]),result(r,r.predictions[k])])];
    const msg=!r.gt_bbox?'无目标，本题不绘制真值框。':!covered(r)?'没有候选达到标注框的覆盖要求。':'金色虚线为数据标注，IoU ≥ 0.5 计命中。';
    const idx=r.checks.findIndex(row=>row.some(([state])=>state==='unknown'));
    const clue=idx<0?'如果只能多看一块区域，你会选哪里？':esc(r.candidates[idx].label)+' 号的「'+esc(r.conditions[r.checks[idx].findIndex(c=>c[0]==='unknown')])+'」仍未知。应该再看哪里？';
    return `<p class="note">${msg}</p>${table(['方式','选择','结果'],rows,'results')}<p class="notice">${clue}</p>`;
  }
  function weight(r){
    if(!r.checks.length)return unavailable(r);
    const w=r.conditions.map((_,j)=>{
      const count=s=>r.checks.filter(row=>row[j][0]===s).length;
      const a=count('match'),b=count('mismatch');
      return 1+4*a*b/Math.max(1,a+b)**2;
    });
    const order=r.checks.map((row,i)=>({label:r.candidates[i].label,
      veto:row.some(([t,v])=>t==='mismatch'&&v===1),
      score:row.reduce((sum,[t,v],j)=>sum+w[j]*v*({match:1,mismatch:-1,unknown:0})[t],0)/w.reduce((x,y)=>x+y,0)
    })).sort((a,b)=>Number(a.veto)-Number(b.veto)||b.score-a.score);
    return `<div class="pair">${card(r,'C')}${card(r,'D')}</div>
      <div class="weights">${r.conditions.map((cond,j)=>`<div><span>${esc(cond)}</span>${bar(w[j]/2)}<b>× ${num(w[j])}</b></div>`).join('')}</div>
      <p class="note">程序按区分度与可靠度加权，明确冲突优先否决。权重不代表概率。</p>
      <div class="rank">${order.map(o=>`<span>${esc(o.label)} 号　${o.veto?'否决':num(o.score)}</span>`).join('')}</div>`;
  }
  function review(r){
    const p=r.predictions;
    const same=p.E.review&&p.E.review.label===p.E_fixed.review?.label;
    const crop=k=>{
      const pr=p[k],v=pr.review;
      const changes=(pr.error?[]:(v?.before||[])).map(([a,b],j)=>{
        const [c,d]=v.after[j];
        return a===c&&b===d?'':`<small>${esc(r.conditions[j])}<br>${statuses[a]} ${b} → ${statuses[c]} ${d}</small>`;
      }).join('');
      return `<div class="crop"><b>${k} · ${k==='E'?'选择性':'固定'}</b>
        ${v?`<div class="cropPic" data-do="crop:${k}">${photo(v.crop_rel_path,k+' 复查裁剪')}</div>
          <span>复查 ${esc(v.label)} 号</span>`:''}
        <strong>选择 ${choice(pr)}　${result(r,pr)}</strong>
        <small>${esc(pr.error||v?.reason||'无候选，跳过复查')}</small>
        ${v&&!pr.error?changes||'<small>证据未变</small>':''}</div>`;
    };
    return '<div class="pair crops">'+crop('E_fixed')+crop('E')+'</div>'+
      (same&&!p.E.error&&!p.E_fixed.error?'<p class="note reuse">选区相同，复用同一次观察。</p>':'');
  }

  function bar(x){
    return Number.isFinite(x)?`<svg class="bar" viewBox="0 0 100 9" preserveAspectRatio="none" aria-hidden="true"><rect width="100" height="9" rx="4.5"/><rect width="${Math.max(0,Math.min(100,x*100))}" height="9" rx="4.5"/></svg>`:'';
  }
  const label=k=>`<b class="method">${k}</b>${names[k]}`;
  function summaryView(){
    const f=s.full_eval,nt=s.no_target;
    if(section===1){
      const categories=Object.entries(s.by_category||{});
      return categories.length?table(['主层','描述数',...methods],categories.map(([c,g])=>
        [esc(cats[c]||c),display(g.E?.n),...methods.map(k=>pct(g[k]?.acc))]),'categories')+
        '<p class="note">每条单目标描述按一个主层展示。各列为 Acc@0.5。</p>':'<p class="notice">分层表现未测</p>';
    }
    if(section===2){
      return nt?.E?table(['方法','描述数','误报率','正确拒答','错误率'],methods.map(k=>[label(k),display(nt[k]?.n),pct(nt[k]?.false_alarm),pct(nt[k]?.reject),pct(nt[k]?.error_rate)]),'metrics')+
        '<p class="note">无目标题单独计算。运行错误不计为正确拒答，不计算 IoU。</p>':'<p class="notice">无目标误报率、正确拒答率与错误率均未测。</p>';
    }
    return table(['方法','命中率','mIoU','秒 / 题','token / 题','复查 / 题','错误率'], methods.map(k=>{
      const g=f[k];
      return [label(k),`<div class="meter">${bar(g?.acc)}<b>${pct(g?.acc)}</b></div>`,num(g?.miou,3),num(g?.seconds),num(g?.tokens,1),num(g?.reviews),pct(g?.error_rate)];
    }),'metrics')+'<p class="note">命中按 IoU ≥ 0.5 统计。耗时、token 与复查次数为每题均值，W、R 使用同一核验记录。</p>';
  }
  function stats(){
    const p=s.paired,f=s.full_eval;
    const ci=p?.ci95_pp;
    const metric=(name,value,unit='')=>`<div><span>${name}</span><strong>${value}<small>${unit}</small></strong></div>`;
    const match=data.items.map((r,i)=>({r,i})).filter(({r})=>filter==='all'||kind(r)===filter);
    $('screen').innerHTML=`<div class="headline"><h1>评测统计</h1><span class="muted">单目标 ${display(f.E?.n)} 条描述　/　${display(p?.images)} 张源图　 ·　候选覆盖率 ${pct(s.coverage)}</span></div>
      <div class="analysis">
        <article class="report">
          <div class="row"><h2>配对比较 <span>E − E_fixed</span></h2><span class="muted">同对 ${display(p?.both)}　同错 ${display(p?.neither)}</span></div>
          <div class="metricsHead">${metric('改对',display(p?.gain),'题')}${metric('改错',display(p?.loss),'题')}${metric('净变化',signed(p?.delta_pp),'百分点')}${metric('配对 95% 区间 · 百分点',ci?'['+signed(ci[0])+', '+signed(ci[1])+']':'未测')}</div>
          <div class="tabs">${['方法对比','分类表现','无目标'].map((n,i)=>btn('section:'+i,n,i===section?'active':'')).join('')}</div>
          ${summaryView()}
        </article>
        <article class="browser">
          <div class="row"><h2>样本浏览</h2><span class="muted">${match.length} 条</span></div>
          <div class="filters">${Object.entries(filters).map(([k,v])=>btn('filter:'+k,v,k===filter?'active':'')).join('')}</div>
          <div id="cases">${match.map(({r,i})=>btn('open:'+i,`<div class="thumb" data-item="${i}"></div>
            <div class="caseText"><div class="row"><b>${esc(r.id)}</b><span class="category">${outcome(r)}</span></div>
              <p>${esc(r.query_zh||r.query_en)}</p><small>E_fixed → E　${choice(r.predictions.E_fixed)} → ${choice(r.predictions.E)}</small></div>`,'case')).join('')||'<p class="notice">此筛选下没有样本。</p>'}</div>
        </article>
      </div>`;
    const list=$('cases');
    list.scrollTop=savedScroll;
    list.onscroll=()=>{savedScroll=list.scrollTop;};
    const observer=new IntersectionObserver(entries=>{
      entries.forEach(e=>{
        if(!e.isIntersecting)return;
        const el=e.target,r=data.items[Number(el.dataset.item)];
        el.innerHTML=photo(r.thumb_rel_path,r.id);
        observer.unobserve(el);
      });
    },{root:list,rootMargin:'160px'});
    list.querySelectorAll('.thumb').forEach(el=>observer.observe(el));
    listObserver=observer;
  }
  let listObserver;
  function protocol(){
    const cfg=data.config||{};
    const diff=data.items.filter(r=>r.split==='full_eval'&&r.predictions.E.review&&r.predictions.E_fixed.review&&
      r.predictions.E.review.label!==r.predictions.E_fixed.review.label).length;
    const fields=[['运行 ID',data.run_id],['数据集',data.dataset_name],['来源',data.source_url],['许可',data.license],
      ['模型',data.model_id],['候选生成器',cfg.generator],['初始输入',cfg.resolution],['复查尺寸',cfg.crop_size],
      ['预算',cfg.budget],['版本',cfg.code_version],['提示版本',cfg.prompts_version],['种子',cfg.seed],['重试上限',cfg.retry_limit]];
    const r=failures[counter];
    $('screen').innerHTML=`<div class="headline"><h1>口径与反例</h1>${btn('opening',icon('reset',19)+'返回开场投票','secondary')}</div>
      <div class="protocol">
        <article class="info"><h2>数据与运行设置</h2>
        <dl>${fields.map(([key,v])=>`<dt>${key}</dt><dd>${display(v)}</dd>`).join('')}</dl>
        <p class="notice">${data.is_mock?'当前使用合成图和演示数值，未调用模型。':'离线重放同一批已保存记录，不发起实时推理。'}仅比较静态原图裁剪，不代表实际飞行效果。</p>
        <p class="note">E 与 E_fixed 共用 D 的初始证据，各最多复查一次。单目标中两法选区不同的有 ${diff} 题。区间按源图分组重采样，含零时方向不确定。</p>
        </article>
        <article class="counter">${r?`
          <div class="row"><h2>反例复盘 <span>${counter+1} / ${failures.length}</span></h2>
            <div class="switch">${btn('prevCase',icon('left'),'secondary','aria-label="上一例"')}${btn('nextCase',icon('right'),'secondary','aria-label="下一例"')}</div></div>
          <div class="scene" id="counterMap"></div>
          <div class="row"><b>${esc(r.id)}　·　${outcome(r)}</b>${btn('open:'+data.items.indexOf(r),'查看该题 '+icon('right',19),'subtle')}</div>
          <p>${esc(r.query_zh||r.query_en)}</p>
          <p class="note">E_fixed　${choice(r.predictions.E_fixed)}　→　E　${choice(r.predictions.E)}　·　${esc(r.predictions.E.error||r.predictions.E_fixed.error||
          (!r.gt_bbox?'无目标，不绘制标注框。':!covered(r)?'候选未覆盖标注。':'金色虚线为标注，暂不推断错误原因。'))}</p>`:
          '<h2>反例复盘</h2><p class="notice">本次记录没有退化、同错、漏检或无目标失败样本。</p>'}</article>
      </div>`;
    if(r)scene($('counterMap'),r,4);
  }
  function render(){
    listObserver?.disconnect();
    $('toast').hidden=true;
    $('mode').innerHTML=icon('offline',19)+' 离线回放';
    nav();
    [stage,stats,protocol][page]();
  }
  function go(p){
    if(p>0&&!revealed){notify('先完成投票或跳过，再逐项核验并揭晓标注。');return;}
    page=Math.max(0,Math.min(2,p));
    render();
  }
  function reset(r=current){
    current=r;vote=undefined;step=0;page=0;detail=column=0;revealed=false;
    render();
  }
  function forward(){
    if(page){if(page===1)go(2);else cycle(1);return;}
    if(step===4){go(1);return;}
    step++;
    if(step===2)revealed=true;
    if(step===1&&current.checks.length){
      detail=Math.max(0,current.candidates.findIndex(c=>c.label===current.predictions.C.label));
      column=Math.max(0,current.checks[detail].findIndex(c=>c[1]<1));
    }
    render();
  }
  function cycle(dir){
    if(failures.length){counter=(counter+dir+failures.length)%failures.length;render();}
  }
  function enlarge(method){
    $('zoom').hidden=false;
    $('zoom').innerHTML='<strong class="zoomBadge '+$('badge').className+'">'+esc($('badge').textContent)+'</strong>'+btn('close',icon('close')+'关闭','secondary')+
      (method?photo(current.predictions[method].review.crop_rel_path,method+' 复查裁剪'):'<div class="scene" id="large"></div>');
    if(!method)scene($('large'),current,step,!step);
    $('zoom').querySelector('button').focus();
  }
  function close(){ $('zoom').hidden=true;$('zoom').replaceChildren(); }
  async function fullscreen(){
    try{
      if(document.fullscreenElement)await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    }catch{notify('全屏未获允许，可使用浏览器 F11。');}
  }
  function act(action){
    const [type,val]=action.split(':');
    if(type==='close'){close();return;}
    if(type==='zoom'||type==='crop'){enlarge(val);return;}
    if(type==='page'){go(+val);return;}
    if(type==='next'){forward();return;}
    if(type==='reset'||type==='opening'){reset(type==='opening'?opening:current);return;}
    if(type==='prevCase'||type==='nextCase'){cycle(type==='prevCase'?-1:1);return;}
    if(type==='vote'||type==='none'){
      close();vote=type==='none'?null:val;
    }else if(type==='cell'){
      [detail,column]=val.split('-').map(Number);
      $('evidence').innerHTML=evidence(current);
      document.querySelectorAll('.cell').forEach(el=>el.classList.toggle('on',el.dataset.do===action));
      return;
    }else if(type==='back'){
      step=Math.max(0,step-1);revealed=step>=2;
    }else if(type==='section')section=+val;
    else if(type==='filter'){filter=val;savedScroll=0;}
    else if(type==='open'){
      current=data.items[+val];page=0;step=2;vote=undefined;detail=column=0;
    }
    render();
  }
  try{
    if(data?.schema_version!==2||typeof data.is_mock!=='boolean'||!s?.full_eval||!data.run_id)
      throw Error('data_bundle.js 未加载或不符合 v2 契约。');
    $('badge').textContent=data.is_mock?'MOCK 骨架预览，非真实实验结果':'离线真实推理记录';
    $('badge').className=data.is_mock?'mock':'real';
    $('run').textContent='RUN  /  '+data.run_id;
    $('full').innerHTML=icon('full',23);
    $('full').onclick=fullscreen;
    opening=data.items.find(r=>r.showcase_tag==='opening_candidate'&&r.split==='full_eval'&&r.candidates.length>=2);
    if(!opening)throw Error('缺少至少两个候选的 opening_candidate。');
    failures=data.items.filter(r=>['loss','neither'].includes(kind(r))||
      (r.gt_bbox?!covered(r):!hit(r,r.predictions.E)||!hit(r,r.predictions.E_fixed)))
      .sort((a,b)=>Number(kind(b)==='loss')-Number(kind(a)==='loss'));
    reset(opening);
    document.addEventListener('click',e=>{
      const el=e.target.closest('[data-do]');
      if(el&&!el.disabled)act(el.dataset.do);
    });
    document.addEventListener('keydown',e=>{
      if(e.ctrlKey||e.altKey||e.metaKey||e.repeat)return;
      if(e.key.toLowerCase()==='f'){fullscreen();return;}
      if(!$('zoom').hidden){
        if(e.key==='Escape')close();
        if(e.key==='Tab'||e.code==='Space')e.preventDefault();
        return;
      }
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();go(page+(e.key==='ArrowLeft'?-1:1));}
      if(e.code==='Space'){e.preventDefault();forward();}
      if(page===0&&!step&&current.candidates.some(c=>c.label===e.key))act('vote:'+e.key);
    });
  }catch(err){
    $('screen').innerHTML='<p class="fatal">数据加载失败 · '+esc(err.message)+'</p>';
  }
})();
