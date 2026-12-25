/* 合成俯视图与交互样例。所有数值仅用于检验界面。 */
(() => {
  'use strict';
  const uri = s => 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(s);
  const fixed = 'E_fixed';
  const methods = ['A', 'B', 'C', 'D', 'E', fixed, 'W', 'R'];
  const svg = (body, viewBox) => uri(`<svg xmlns="http://www.w3.org/2000/svg" width="${viewBox.split(' ')[2]}" height="${viewBox.split(' ')[3]}" viewBox="${viewBox}">${body}</svg>`);
  function aerial(seed, layout, colors) {
    let state = 7137 + seed * 842;
    const rand = () => ((state = (1664525 * state + 1013904223) >>> 0) / 4294967296);
    const many = (n, draw) => Array.from({length:n}, (_, i) => draw(i)).join('');
    const defs = `<defs>
      <pattern id="concrete" width="32" height="32" patternUnits="userSpaceOnUse">
        <rect width="32" height="32" fill="#c9c4b3"/><path d="M0 0H32M0 0V32" stroke="#8e9289" stroke-width="1.5"/>
      </pattern>
      <pattern id="hatch" width="32" height="32" patternUnits="userSpaceOnUse">
        <path d="M0 32 32 0" stroke="#efc364" stroke-width="6"/>
      </pattern>
      <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".52" numOctaves="3" stitchTiles="stitch"/></filter>
      <pattern id="grit" width="236" height="236" patternUnits="userSpaceOnUse">
        <rect width="236" height="236" filter="url(#grain)" opacity=".52"/>
      </pattern>
      <radialGradient id="road"><stop stop-color="#858789"/><stop offset="1" stop-color="#62686b"/></radialGradient>
      <linearGradient id="glass" x2=".65" y2="1">
        <stop stop-color="#101e28"/><stop offset=".55" stop-color="#2a4254"/><stop offset=".63" stop-color="#53697a"/><stop offset="1" stop-color="#192633"/>
      </linearGradient>
      <linearGradient id="metal"><stop stop-color="#000" stop-opacity=".29"/><stop offset=".1" stop-color="#fff" stop-opacity=".24"/><stop offset=".24" stop-color="#fff" stop-opacity="0"/><stop offset=".82" stop-color="#000" stop-opacity=".06"/><stop offset=".94" stop-color="#000" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity=".14"/></linearGradient>
      <radialGradient id="leaf" cx=".28" cy=".22" r=".82"><stop stop-color="#c1ca62"/><stop offset=".5" stop-color="#71913c"/><stop offset="1" stop-color="#2c522a"/></radialGradient>
      <linearGradient id="hedge" x2="1" y2=".3"><stop stop-color="#96ab52"/><stop offset=".5" stop-color="#699343"/><stop offset="1" stop-color="#354d2a"/></linearGradient>
      <g id="tree">
        <circle cx="29" cy="28" r="59" fill="#172524" opacity=".45"/>
        <circle r="60" fill="#31592e"/>
        ${many(47,i => {
          const a=i*2.39996, r=51*Math.sqrt(1-i/47);
          return `<circle cx="${Math.round(Math.sin(a)*r)}" cy="${Math.round(Math.cos(a)*r)}" r="${13+Math.round(rand()*10)}" fill="url(#leaf)"/>`;
        })}
        ${many(140, () => {
          const a=rand()*6.28,r=Math.sqrt(rand())*63;
          return `<circle cx="${Math.round(Math.cos(a)*r)}" cy="${Math.round(Math.sin(a)*r)}" r="${1+Math.round(rand()*4)}" fill="${rand()>.5?'#c7d77b':'#284c31'}" opacity=".35"/>`;
        })}
      </g>
      <path id="arrow" d="M-59-6H12V-20L58 0 12 20V6H-59Z" fill="#f7f4e8" opacity=".9"/>
      <g id="drain"><rect width="42" height="17" fill="#303539" stroke="#969999" stroke-width="3"/>${many(7,i=>`<path d="M${4+i*5.5} 1v15" stroke="#666b69" stroke-width="2"/>`)}</g>
    </defs>`;
    function tree(x,y,s=1) {
      return `<use href="#tree" transform="translate(${x} ${y}) scale(${s}) rotate(${Math.round(25*rand()-12)})"/>`;
    }
    function car(x,y,color,flip) {
      const van = color==='V';
      const paint = ({b:'#1b355b',r:'#c5553f',w:'#f5f4ec',s:'#aeb7bf',o:'#dda552',V:'#faf9f3'})[color];
      return `<g transform="translate(${x} ${y}) rotate(${(rand()*3-1.5).toFixed(1)})">
        <rect x="-34" y="-76" width="88" height="185" rx="17" fill="#16212b" opacity=".55"/>
        <rect x="-37" y="-83" width="84" height="179" rx="15" fill="#121b1e" opacity=".75"/>
        <g transform="rotate(${flip?180:0})" fill="${paint}" stroke-linejoin="round">
          <rect x="-40" y="-90" width="80" height="180" rx="${van?10:19}" stroke="#28323a" stroke-width="2"/>
          <path d="M-38-72Q0-94 38-72L32-56Q0-62-32-56Z" fill="white" opacity=".18"/>
          <rect x="-48" y="-44" width="96" height="9" rx="4"/>
          <path d="M-35-52Q0-65 35-52L30-18Q0-25-30-18Z" fill="url(#glass)" stroke="#283039" stroke-width="2"/>
          <path d="M-33-49Q-3-60 24-53" stroke="#adc2c5" fill="none" stroke-width="2"/>
          ${van ? `<rect x="-35" y="-13" width="70" height="98" rx="6" stroke="#c6c6bc" stroke-width="2"/>
            ${many(6,i=>`<path d="M${-25+10*i}-5V78" stroke="#dedfdc" stroke-width="3"/>`)}` :
            `<path d="M-32 43Q0 49 32 43L35 67Q0 76-35 67Z" fill="url(#glass)"/>
             <rect x="-29" y="-17" width="58" height="59" rx="8" stroke="#eee" stroke-opacity=".34" stroke-width="1.5"/>
             <rect x="-24" y="-12" width="48" height="24" rx="4" fill="url(#glass)" opacity=".9"/>`}
          ${[-1,1].map(f=>`<g transform="scale(${f} 1)">
             <path d="M33-26L38-42V${van?14:55}L33 ${van?8:40}Z" fill="#151f2b"/>
             <path d="M20-84 34-81 38-73 24-77Z" fill="#fffae1" stroke="#b2bbbd"/>
             <path d="M19 83 38 79 34 86 19 87Z" fill="#da4735"/>
             <path d="M30-53 25-73M30 71 31 79" stroke="#141b24" stroke-opacity=".38"/>
          </g>`).join('')}
          <rect x="-40" y="-90" width="80" height="180" rx="16" fill="url(#metal)"/>
          <rect x="-20" y="-88" width="40" height="4" rx="2" fill="#24313a"/>
          <rect x="-10" y="84" width="20" height="4" rx="1" fill="#e8e6db"/>
        </g></g>`;
    }
    const lot = `<rect width="1600" height="864" fill="url(#road)"/>
      <path d="M16 0V864M1219 0V864" stroke="#f1f0e7" stroke-width="5" opacity=".85"/>
      <path d="M25 0h63v864H25z M1194 0h20v864h-20z" fill="url(#hatch)"/>
      ${many(28,()=>`<ellipse cx="${Math.round(rand()*1240)}" cy="${Math.round(rand()*864)}" rx="${Math.round(8+rand()*38)}" ry="${Math.round(5+rand()*20)}" opacity=".048" fill="#161719"/>`)}
      <rect x="1228" width="144" height="864" fill="url(#concrete)" stroke="#414a4d" stroke-width="6"/>
      <rect x="1375" width="225" height="864" fill="#545a5e"/>
      <path d="M1399 0V864" stroke="#e0be5f" stroke-width="5"/>
      <path d="M1559 0V864" stroke="#eee" stroke-width="6" stroke-dasharray="57 54"/>
      <use href="#arrow" transform="translate(1478 212) rotate(-90) scale(1.35)"/>
      ${many(7,i=>`<rect x="${1393+i*38}" y="370" width="22" height="130" fill="#e7e8e4"/>`)}
      <path d="M0 432H1220" stroke="#f3eccf" opacity=".6" stroke-width="3" stroke-dasharray="45 33"/>
      ${[165,627,1089].map(x=>`<use href="#arrow" transform="translate(${x} 389)"/><use href="#arrow" transform="translate(${x} 474) rotate(180)"/>`).join('')}
      ${[0,1].map(i=>`<g transform="translate(0 ${i*864}) scale(1 ${i?-1:1})">
        <path d="M0 13H1226" stroke="#d1cdbd" stroke-width="139"/>
        <path d="M0 0H1226" stroke="url(#hedge)" stroke-width="141"/>
        <path d="M95 337V100H1193V337" stroke="#ecebdd" stroke-width="5" fill="none"/>
        ${many(9,j=>`<path d="M${95+j*122} 100V337h16" stroke="#ecebdd" stroke-width="5" fill="none"/>
          <rect x="${110+j*122}" y="116" width="92" height="10" fill="#3d4245" rx="3"/>
          <path d="M${113+j*122} 119h87" stroke="#e2b555" stroke-width="5" stroke-dasharray="13 16"/>`)}
        ${many(3,j=>`<use href="#drain" x="${347+j*366}" y="88"/>`)}
      </g>`).join('')}`;
    const candidates=[];
    let vehicles='', trees='';
    layout.forEach((line,i) => [...line].forEach((symbol,j)=>{
      const x = 156+j*122, y = i ? 645 : 219;
      if(symbol==='T') {
        trees += `<rect x="${x-55}" y="${y-115}" width="110" height="230" rx="21" stroke="#d1cebf" stroke-width="10" fill="url(#hedge)"/>${tree(x,y-48,.82)}${tree(x,y+50,.93)}`;
      } else if(symbol!=='-') {
        if(/\d/.test(symbol)) candidates.push({label:symbol,bbox:[x-52,y-99,x+52,y+99]});
        vehicles += car(x,y,colors[symbol]||symbol,Boolean((i+j+seed)%2));
      }
    }));
    trees += many(8,i=>tree(1292,22+i*118,.98))+
      many(9,i=>tree(72+i*147,-10,.95)+tree(135+i*141,873,1.02));
    const body=defs+lot+vehicles+trees+'<rect width="1600" height="864" fill="url(#grit)" opacity=".4" style="mix-blend-mode:soft-light"/>';
    return {candidates,body};
  }

  const assets = {};
  const ok=['match',1], part=['match',.5], no=['mismatch',1], unsure=['unknown',0];
  const palette={1:'b',2:'b',3:'b',4:'b'};
  const query=['哪辆深蓝色轿车左侧是绿化带，右侧是白色厢式车？','Which dark blue sedan has greenery on its left and a white van on its right?'];
  const conditions=['深蓝色轿车','左侧是绿化带','右侧是白色厢式车'];
  const rows=[
    {tag:'opening_candidate',cat:'composite',layout:['T1wr-s2Vo','wsT3VrV4T'],gt:'3',a:'4',b:'3',
      matrix:[[ok,ok,no],[ok,part,ok],[ok,unsure,ok],[ok,no,no]],d:'2',e:'3',
      evidence:[['车顶深蓝','左边有树冠','右侧是轿车'],['车顶深蓝','左侧色块不清','右侧为长车顶'],['车顶深蓝','树冠边界模糊','右侧为长车顶'],['车顶深蓝','左侧为车顶','右侧是树冠']]},
    {tag:'regression',cat:'spatial_relation',layout:['rT1Vw2V-s','-3ToV4swr'],gt:'1',a:'2',b:'1',
      matrix:[[ok,part,ok],[ok,unsure,ok],[ok,no,no],[ok,no,no]],d:'1',e:'2'},
    {tag:'failure_boundary',cat:'multi_distractor',layout:['T1sV2rT3w','-oTbrs4Vw'],gt:[470,546,574,744],a:'1',b:'3',
      q:['下排哪辆深蓝色轿车右侧紧挨红车？','Which dark blue sedan is next to a red car on its right in the lower row?'],
      cond:['深蓝色轿车','位于下排','右侧是红车'],
      matrix:[[ok,no,no],[ok,no,ok],[ok,no,no],[ok,unsure,no]],d:null,e:null,focus:'4',same:true},
    {cat:'fine_attribute',layout:['w1T2s-V3s','ws-o4wVsT'],gt:'2',a:'2',b:'2',
      q:['哪辆车是红色轿车，车顶带天窗？','Which numbered car is red with a sunroof?'],
      cond:['轿车','红色','有天窗'],colors:{...palette,2:'r'},
      matrix:[[ok,no,ok],[ok,ok,ok],[ok,no,ok],[ok,no,ok]],d:'2',e:'2',same:true},
    {tag:'positive_case',cat:'composite',layout:['w1TrVs2Vs','s3ow-T4Vr'],gt:'4',a:'2',b:'2',
      matrix:[[ok,no,no],[ok,part,ok],[ok,no,no],[ok,unsure,ok]],d:'2',e:'4'},
    {cat:'spatial_relation',layout:['wT1Vr-2sw','V3To-r4Vs'],gt:'1',a:'1',b:'1',matrix:[],failed:true,d:null,e:null},
    {cat:'no_target',layout:['w1Vrs-2Vs','r3wowV4Ts'],gt:null,a:'1',b:null,
      matrix:[[ok,part,ok],[ok,unsure,ok],[ok,no,no],[ok,no,no]],d:'1',e:'2'},
    {cat:'no_target',layout:['w1T-oV2sw','r3wowT4rs'],gt:null,a:null,b:null,
      matrix:[[ok,no,no],[ok,no,no],[ok,no,no],[ok,ok,no]],d:null,e:null,focus:'4',same:true}
  ];
  const items=rows.map((r,i)=>{
    const id='S-'+String(i+1).padStart(3,'0');
    const {body,candidates}=aerial(i,r.layout,r.colors||palette);
    const find=k=>candidates.find(c=>c.label===k);
    const thumb='thumbs/'+id+'.svg';
    assets[thumb]=svg(body,'0 0 1600 864');
    const [query_zh,query_en]=r.q||query;
    const predictions={};
    methods.forEach((key,k)=>{
      const failed=r.failed && k>=2;
      const label=key==='A'?r.a:key==='B'?r.b:key==='E'?r.e:r.d;
      const p={label,error:failed?'合成示例 · 共享核验解析失败':null,seconds:0.6+k*.12+i*.03,
        tokens:key==='B'?null:480+k*88+i*4,reviews:0};
      if(key==='E'||key===fixed){
        p.review=null;
        if(!failed){
          const focus=i===2&&key===fixed?'2':r.focus||(key===fixed?r.d:r.e);
          const [x,y]=find(focus).bbox;
          const before=r.matrix[Number(focus)-1];
          const after=r.same||key===fixed?before:[ok,ok,ok];
          const path='crops/'+id+'-'+focus+'.svg';
          assets[path]=svg(body,[x+52-210,y+99-210,420,420].join(' '));
          p.reviews=1;
          p.review={label:focus,crop_rel_path:path,before,after,
            reason:key===fixed?'复查首位候选的中心邻域':i===2?'核实候选所在行':r.same?'复查与首位相同的区域':'复查左侧绿化带的边界'};
        }
      }
      predictions[key]=p;
    });
    return {id,source_image:id+'.svg',thumb_rel_path:thumb,img_width:1600,img_height:864,
      split:r.gt===null?'no_target':'full_eval',category:r.cat,query_zh,query_en,candidates,
      gt_bbox:typeof r.gt==='string'?find(r.gt).bbox:r.gt,showcase_tag:r.tag,
      conditions:r.cond||conditions,checks:r.matrix,evidence:r.evidence,predictions};
  });
  function aggregate(group){
    const stats={};
    for(const key of methods){
      const mean=fn=>group.reduce((s,r)=>s+Number(fn(r.predictions[key],r)),0)/group.length;
      const s={n:group.length,seconds:mean(p=>p.seconds),
        tokens:group.some(r=>r.predictions[key].tokens==null)?null:mean(p=>p.tokens),
        reviews:mean(p=>p.reviews),error_rate:mean(p=>!!p.error)};
      if(group[0].split==='no_target'){
        s.reject=mean(p=>!p.error&&p.label===null);
        s.false_alarm=mean(p=>!p.error&&p.label!==null);
      }else{
        s.acc=s.miou=mean((p,r)=>!p.error&&r.candidates.some(c=>c.label===p.label&&c.bbox===r.gt_bbox));
      }
      stats[key]=s;
    }
    return stats;
  }
  const pos=items.filter(r=>r.split==='full_eval');
  const summary={full_eval:aggregate(pos),no_target:aggregate(items.filter(r=>r.split==='no_target')),
    coverage:5/6,paired:{gain:2,loss:1,both:1,neither:2,delta_pp:100/6,images:6,ci95_pp:[-100/3,200/3]},
    by_category:Object.fromEntries([...new Set(pos.map(r=>r.category))].map(c=>[c,aggregate(pos.filter(r=>r.category===c))]))};
  window.AIF02_DATA={schema_version:2,is_mock: true,run_id:'MOCK-001',model_id:'未调用模型',
    dataset_name:'内置合成航拍示意图',source_url:'本地 SVG',license:'仅供界面排练',
    config:{resolution:'1600 × 864',crop_size:'420 × 420',budget:'每种策略至多复查 1 次',generator:'合成编号框',seed:2026},
    items,summary,assets};
})();
