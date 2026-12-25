"""Build offline assets and export a 30 fps silent film. Python 3.10+."""
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import re

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
parser = argparse.ArgumentParser()
parser.add_argument('--results', type=Path)
parser.add_argument('--images', type=Path)
parser.add_argument('--id')
parser.add_argument('--backend', choices=['canvas', 'playwright'], default='playwright')
parser.add_argument('--qc-only', action='store_true')
args = parser.parse_args()
timeline = json.loads(Path('timeline.json').read_text('utf8'))
html = Path('animation.html').read_text('utf8')
out = Path('output')
out.mkdir(exist_ok=True)
qc = Path('qc_frames')
qc.mkdir(exist_ok=True)
frames = round(30*timeline[-1]['end'])
for i, shot in enumerate(timeline):
    if shot['start'] != (timeline[i-1]['end'] if i else 0) or shot['end'] <= shot['start']:
        raise ValueError('invalid timeline')
    nodes = [b['at'] for b in shot['beats']] + [shot['end']]
    if nodes[0] != shot['start'] or any(not 0 < b-a <= 1.5 for a,b in zip(nodes,nodes[1:])):
        raise ValueError('check beat timing')

def data_url(parent, name):
    from PIL import Image
    path = (parent/name).resolve()
    if not path.is_relative_to(parent.resolve()):
        raise ValueError('outside asset root')
    with Image.open(path) as im:
        if im.format not in ('JPEG','PNG'):
            raise ValueError('JPEG or PNG required')
        im.load()
        return 'data:'+Image.MIME[im.format]+';base64,'+base64.b64encode(path.read_bytes()).decode(), im.size

def pack():
    if not args.images:
        parser.error('--images required with --results')
    root = args.results.resolve().parent
    sys.path.insert(0,str(ROOT.parent/'02_实验代码与结果'))
    data = json.loads(args.results.read_text('utf8'))
    if data['schema_version'] != 2 or data['is_mock'] is not False or not all(data[k] for k in ('model_id','run_id','config')):
        raise ValueError('frozen v2 results required')
    import policy
    if policy.summarize(data['items']) != data['summary']:
        raise ValueError('summary mismatch')
    rows = [x for x in data['items'] if x.get('showcase_tag')=='opening_candidate'
            and x['split']=='full_eval' and (not args.id or args.id==x['id'])]
    if len(rows)!=1:
        raise ValueError('choose one opening_candidate with --id')
    x=rows[0]
    labels=[c['label'] for c in x['candidates']]
    checks=x['checks']
    conditions=x['conditions']
    if len(labels)<2 or len(conditions)<2 or len(conditions)!=len(checks[0]):
        raise ValueError('need two candidates and at least two conditions')
    p=x['predictions']
    ranks={m:policy.rank(labels,checks,m) for m in ('C','D')}
    for m in ranks:
        if p[m]['error'] or ranks[m]['label']!=p[m]['label']:
            raise ValueError('rank mismatch')
    image,size=data_url(args.images,x['thumb_rel_path'])
    if abs(size[0]/size[1]-x['img_width']/x['img_height'])>.01:
        raise ValueError('preview aspect ratio')
    images=[image]
    reviews=[]
    sizes=[]
    for m in ('E_fixed','E'):
        pred=p[m]
        v=pred['review']
        chosen,j=policy.choose_review(labels,checks,fixed=m=='E_fixed')
        if pred['error'] or pred['reviews']!=1 or not v or chosen!=v['label']:
            raise ValueError('no valid review')
        idx=labels.index(chosen)
        if v['before']!=checks[idx]:
            raise ValueError('before mismatch')
        updated=checks.copy()
        updated[idx]=v['after']
        if policy.rank(labels,updated,'D')['label']!=pred['label']:
            raise ValueError('after mismatch')
        crop,sz=data_url(root,v['crop_rel_path'])
        images.append(crop)
        sizes.append(sz)
        if j is None:
            j=next((a for a,(b,c) in enumerate(zip(v['before'],v['after'])) if b!=c),0)
        reviews.append(dict(label=chosen,final=pred['label'],j=j,before=v['before'][j][0],
                            after=v['after'][j][0],note=v['reason']))
    if sizes[0]!=sizes[1] or sizes[0][0]!=sizes[0][1]:
        raise ValueError('unequal or non-square crops')
    if reviews[0]['label']==reviews[1]['label'] and (images[1]!=images[2] or p['E']['review']['after']!=p['E_fixed']['review']['after']):
        raise ValueError('same location must reuse observation')
    order=ranks['D']['order']
    focus=reviews[1]['j']
    cols=[focus,1 if focus==0 else 0]
    if len(conditions)>2:
        timeline[3]['line']='这里只展示两条条件，评分时保留全部条件。'
    for v in reviews:
        v['condition']=conditions[v['j']]
    timeline[1]['line']=f'先看排名靠前的 {order[0]} 号和 {order[1]} 号。'
    timeline[2].update(title='先读清每一项要求',line='先看描述里有哪些需要核实的条件。')
    timeline[4]['line']='先看第一位候选，两条条件分别核验。'
    timeline[5].update(title='第二位候选的证据',line='再看另一位候选，看不清时才记作未知。')
    timeline[6]['line']='根据已知判断的正反分布，确定这一列的权重。'
    timeline[7]['line']='比较等权和动态加权，看看前两名的顺序。'
    timeline[9]['line']='选择性复查也只看一次。两种方法可能看同一处。'
    return dict(is_mock=False,model=data['model_id'],run=data['run_id'],id=x['id'],images=images,
                query=x['query_zh'],width=x['img_width'],height=x['img_height'],
                candidates=[dict(label=c['label'],bbox=c['bbox']) for c in x['candidates']],
                conditions=[conditions[j] for j in cols],checks=[[row[j] for j in cols] for row in checks],
                weights=[ranks['D']['weights'][j] for j in cols],j=0,C=ranks['C']['order'],D=order,reviews=reviews)

def embed(name,obj):
    global html
    left,right='/*'+name+'*/','/*END'+name+'*/'
    html=html.split(left)[0]+left+json.dumps(obj,ensure_ascii=False).replace('<',r'\u003c')+right+html.split(right)[1]

if args.results:
    embed('DATA',pack())
    html=html.replace('D.conditions[v.j]','v.condition').replace("['主体',D.conditions[0]]","['线索一',D.conditions[0]]").replace("['检查','位置关系']","['检查','描述要求']").replace("['线索',D.conditions[1]]","['线索二',D.conditions[1]]")
embed('TIME',timeline)
pagefile=out/('review.html' if args.results else 'mock.html')
pagefile.write_text(html,encoding='utf8')
def stamp(t):
    ms=round(t*1000)
    return f'00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}'
srt='\n\n'.join(f"{i+1}\n{stamp(r['start'])} --> {stamp(r['end'])}\n{r['line']}" for i,r in enumerate(timeline))+'\n'
pagefile.with_suffix('.srt').write_text(srt,encoding='utf8')
if not args.results:
    Path('subtitles.srt').write_text(srt,encoding='utf8')
mp4=out/('aif02_topic3_principle_silent.mp4' if args.results else 'aif02_MOCK_55s.mp4')
ff=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r','30','-i','pipe:0','-an','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(mp4)]
if args.backend=='canvas':
    cmd=['node','canvas_render.cjs',str(pagefile)]
    if args.qc_only:
        subprocess.run(cmd+['qc'],check=True)
    else:
        with subprocess.Popen(cmd+['frames'],stdout=subprocess.PIPE) as src:
            subprocess.run(ff,stdin=src.stdout,check=True)
            if src.wait():
                raise RuntimeError('incomplete render')
else:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={'width':1920,'height':1080})
        page.goto(pagefile.resolve().as_uri())
        page.evaluate('window.ready')
        def draw(t):
            bad=page.evaluate('t=>window.seekTo(t)',t)
            if bad:
                raise ValueError(bad)
        if args.qc_only:
            for shot in timeline:
                for b in shot['beats']:
                    draw(b['at']+.4)
                draw(shot['end']-.08)
                page.locator('canvas').screenshot(path=str(qc/(shot['id']+'.png')))
        else:
            with subprocess.Popen(ff,stdin=subprocess.PIPE) as proc:
                for i in range(frames):
                    draw(i/30)
                    encoded=page.evaluate('screenCanvas.toDataURL("image/png").split(",")[1]')
                    from PIL import Image
                    import io
                    proc.stdin.write(Image.open(io.BytesIO(base64.b64decode(encoded))).convert('RGBA').tobytes())
                proc.stdin.close()
                if proc.wait():
                    raise RuntimeError('encoder failed')
        browser.close()
