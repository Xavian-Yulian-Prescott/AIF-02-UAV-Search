"""Bind the new cut exclusively to the archived evaluation and its original image coordinates."""
import json, hashlib, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
import policy
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]) if len(sys.argv)>1 else here.parents[1]
data,results=root/'01_数据与协议',root/'02_实验代码与结果'
out=here/'assets'
out.mkdir(exist_ok=True)
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
rows=read(data/'dataset_manifest.json')['samples']
d=read(results/'eval_results.json')
assert d['schema_version']==2 and d['is_mock'] is False and d['run_id']=='sf_qwen3vl32b_v2_20261225'
assert d['manifest_sha256']==hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
items=d['items']
assert len(items)==len({x['source_image'] for x in items})==233
assert d['summary']==policy.summarize(items)
P=[x for x in items if x['split']=='full_eval']
N=[x for x in items if x['split']=='no_target']
assert (len(P),len(N))==(200,33)
records=P+N
bundle=dict(run=d['run_id'],model=d['model_id'],is_mock=False,images=[],examples=[],summary=d['summary'],hashes={},manifest_sha256=d['manifest_sha256'],results_sha256=digest(results/'eval_results.json'))
def store(path):
    if path.name not in bundle['images']:
        shutil.copyfile(path,out/path.name)
        bundle['images'].append(path.name)
        bundle['hashes'][path.name]=digest(path)
    return bundle['images'].index(path.name)
def coverage(x):
    return any(policy.iou(v['bbox'],x['gt_bbox'])>=.5 for v in x['candidates'])
def decision(x,key):
    p=x['predictions'][key]
    if p['error'] is not None:return 'error'
    if p['label'] is None:return 'none'
    return 'hit' if policy.score(x,key)[0] else 'miss'
for key in ['s0030','s0255','s0002','s0155','s0001']:
    x=next(r for r in records if r['id']==key)
    assert all(x[k]==v for k,v in next(s for s in rows if s['id']==key).items())
    f=data/x['image_rel_path']
    frame=Image.open(f).convert('RGB')
    w,h=frame.size
    assert (w,h)==(x['img_width'],x['img_height'])
    boxes={v['label']:v['bbox'] for v in x['candidates']}
    labels=list(boxes)
    pred=x['predictions']
    ex=dict(id=key,im=store(f),query=x['query_zh'],gt=x['gt_bbox'],conditions=x['conditions'],checks=x['checks'],boxes=boxes,classes={v['label']:v['det_class'] for v in x['candidates']},reviews={},pred={k:v['label'] for k,v in pred.items()},direct=pred['A']['label'])
    for m in ['C','D','R','W']:
        ex[m]=policy.rank(labels,x['checks'],m)
        assert pred[m]['error'] is None and ex[m]['label']==pred[m]['label']
    for m in ['E','E_fixed']:
        p=pred[m]
        assert p['error'] is None and p['reviews']==1
        v=p['review']; chosen,j=policy.choose_review(labels,x['checks'],fixed=m=='E_fixed')
        assert v['label']==chosen and v['before']==x['checks'][labels.index(chosen)] and v['reason']
        checks=list(x['checks']);checks[labels.index(chosen)]=v['after']
        rank=policy.rank(labels,checks,'D')
        assert rank['label']==p['label']
        crop=results/v['crop_rel_path']
        assert crop.resolve().is_relative_to(results.resolve())
        im=Image.open(crop).convert('RGB');assert im.size==(512,512)
        u,b,z,t=boxes[chosen]
        side=min(w,h,max(512,int(2.5*max(z-u,t-b))))
        x0,y0=[min(mx-side,max(0,round(q-side/2))) for q,mx in [((u+z)/2,w),((b+t)/2,h)]]
        def error(rect):
            ref=frame.crop(rect).resize((512,512),Image.Resampling.LANCZOS)
            return abs(np.asarray(ref,dtype=float)-np.asarray(im)).mean()
        rect=min(([x1,y1,x1+side,y1+side] for x1 in range(max(0,x0-2),min(w-side,x0+2)+1) for y1 in range(max(0,y0-2),min(h-side,y0+2)+1)),key=error)
        assert error(rect)<10
        ex['reviews'][m]=dict(chosen=chosen,focus=j,before=v['before'],after=v['after'],im=store(crop),rect=rect,rank=rank,mae=error(rect))
    ex['ious']={l:policy.iou(box,x['gt_bbox']) for l,box in boxes.items()} if x['gt_bbox'] else {}
    print(key, f.name,ex['pred'],[(m,v['rect'],round(v['mae'],2)) for m,v in ex['reviews'].items()],[(k,round(v,5)) for k,v in ex['ious'].items() if v>.5])
    bundle['examples'].append(ex)
R,B,T,F,Z=bundle['examples']
assert [R['pred']['C'],R['pred']['D'],B['classes']['13'],B['pred']['D'],T['pred']['D'],T['pred']['E'],F['pred']['C'],F['pred']['E'],Z['pred']['A'],Z['pred']['E_fixed']]==['1','2','pedestrian',None,'6','7','1',None,'11',None]
bundle['dots']=[dict(id=x['id'],covered=coverage(x) if x['gt_bbox'] else False,bucket=x['scale_bucket'],**{k:decision(x,k) for k in ['A','C','D','E','E_fixed']}) for x in records]
C=[x for x in P if coverage(x)]
V=[x for x in C if decision(x,'C')=='none']
L=[x for x in P if x['predictions']['E']['reviews']==1]
a=bundle['stats']={'scales':[[sum(x['scale_bucket']==k for x in C),sum(x['scale_bucket']==k for x in P)] for k in ('small','medium','large')],'covered':len(C),'wrong':[sum(decision(x,m)=='miss' for x in C) for m in ('A','C')],'none':len(V),'veto':sum(any(policy.iou(c['bbox'],r['gt_bbox'])>=.5 and ['mismatch',1] in row for c,row in zip(r['candidates'],r['checks'])) for r in V),'errors':sum(decision(x,'C')=='error' for x in P),'same':sum(x['predictions']['E']['review']['label']==x['predictions']['E_fixed']['review']['label'] for x in L),'reviews':len(L),'false':[sum(decision(x,m)=='miss' for x in N) for m in ('A','E_fixed')]}
print(a)
assert list(a.values())[1:]==[133,[25,46],8,7,11,169,184,[24,17]]
assert all(policy.score(x,'E')[0]==policy.score(x,'E_fixed')[0] for x in P)
assert d['summary']['paired']['both']==72 and Z['gt'] is None
wall=Image.new('RGB',(20*180,12*144))
for i,x in enumerate(records):
    with Image.open(data/x['image_rel_path']) as orig:
        wall.paste(ImageOps.fit(orig.convert('RGB'),(180,144),Image.Resampling.LANCZOS),(i%20*180,i//20*144))
wall.save(out/'wall.jpg',quality=94,subsampling=0)
bundle['images'].append('wall.jpg')
bundle['hashes']['wall.jpg']=digest(out/'wall.jpg')
(here/'record.json').write_text(json.dumps(bundle,ensure_ascii=False,indent=2),encoding='utf8')
