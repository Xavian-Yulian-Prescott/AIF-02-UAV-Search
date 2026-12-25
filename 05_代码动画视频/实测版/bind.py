"""Extract and independently recompute the two filmed examples from the archived run."""
import hashlib,json,sys,argparse,shutil
from pathlib import Path
from PIL import Image
import numpy as np
import policy
here=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("project",type=Path);ap.add_argument("--images",type=Path)
    a=ap.parse_args()
    m=a.project/'01_数据与协议'
    r=a.project/'02_实验代码与结果'
    rows=read(m/'dataset_manifest.json')['samples']
    d=read(r/'eval_results.json')
    assert d['schema_version']==2 and d['is_mock'] is False and d['run_id']=='sf_qwen3vl32b_v2_20261225'
    assert d['manifest_sha256']==hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    policy.validate_splits(d["items"])
    assert d['summary']==policy.summarize(d['items']) and len(d['items'])==233
    assert len([x for x in d['items'] if x['split']=='full_eval'])==200
    assert d['summary']['paired']['gain']==d['summary']['paired']['loss']==0
    bundle=dict(run=d['run_id'],model=d['model_id'],is_mock=False,images=[],examples=[],summary=d['summary'],hashes={},manifest_sha256=d['manifest_sha256'],results_sha256=digest(r/'eval_results.json'))
    out=here/'assets'
    def store(path):
        if path.name not in bundle['images']:
            shutil.copyfile(path,out/path.name)
            bundle['images'].append(path.name)
            bundle['hashes'][path.name]=digest(path)
        return bundle['images'].index(path.name)
    for i,(key,tag) in enumerate([('s0030','opening_candidate'),('s0255','positive_case')]):
        x=next(x for x in d['items'] if x['id']==key)
        assert all(x[k]==v for k,v in next(s for s in rows if s['id']==key).items())
        assert x['showcase_tag']==tag and x['split']=='full_eval'
        f=(a.images or m)/x['image_rel_path']
        frame=Image.open(f).convert('RGB')
        w,h=frame.size
        assert (w,h)==(x['img_width'],x['img_height'])
        boxes={v['label']:v['bbox'] for v in x['candidates']}
        labels=list(boxes)
        data=dict(id=key,im=store(f),query=x['query_zh'],gt=x['gt_bbox'],conditions=x['conditions'],checks=x['checks'],boxes=boxes,reviews={})
        pred=x['predictions']
        for method in ['C','D','R','W']:
            data[method]=policy.rank(labels,x['checks'],method)
            assert pred[method]['error'] is None and data[method]['label']==pred[method]['label']
        for method in ['E','E_fixed']:
            p=pred[method]
            assert p['error'] is None and p['reviews']==1
            v=p['review']; chosen,j=policy.choose_review(labels,x['checks'],fixed=method=='E_fixed')
            assert v['label']==chosen and v['before']==x['checks'][labels.index(chosen)] and v['reason']
            checks=list(x['checks']);checks[labels.index(chosen)]=v['after']
            rank=policy.rank(labels,checks,'D')
            assert rank['label']==p['label']
            crop=r/v['crop_rel_path'];assert crop.resolve().is_relative_to(r.resolve())
            im=Image.open(crop).convert('RGB')
            assert im.size==(512,512)
            u,b,z,t=boxes[chosen]
            side=min(w,h,max(512,int(2.5*max(z-u,t-b))))
            x0,y0=[min(mx-side,max(0,round(q-side/2))) for q,mx in [((u+z)/2,w),((b+t)/2,h)]]
            def error(rect):
                ref=frame.crop(rect).resize((512,512),Image.Resampling.LANCZOS)
                return abs(np.asarray(ref,dtype=float)-np.asarray(im)).mean()
            rect=min(([u0,v0,u0+side,v0+side] for u0 in range(max(0,x0-1),min(w-side,x0+1)+1) for v0 in range(max(0,y0-1),min(h-side,y0+1)+1)),key=error)
            assert error(rect)<10
            print(key,method,rect,round(error(rect),2),rank['label'],rank['scores']['1'])
            data["reviews"][method]=dict(chosen=chosen,focus=j,before=v["before"],after=v["after"],im=store(crop),rect=rect,rank=rank)
        e,f=data['reviews'].values()
        if e['chosen']==f['chosen']:assert e['after']==f['after'] and e['im']==f['im']
        data['ious']={l:policy.iou(box,x['gt_bbox']) for l,box in boxes.items()}
        data['direct']=pred['A']['label']
        print(key, data['C']['label'],data['D']['label'],data['D']['weights'],data['D']['scores']['1'],data['ious'][e['rank']['label']])
        assert data['ious'][e['rank']['label']]>=.5
        bundle['examples'].append(data)
    bundle['dots']=[dict(id=x['id'],a=policy.score(x,'A')[0],e=policy.score(x,'E')[0],fixed=policy.score(x,'E_fixed')[0],covered=any(policy.iou(y['bbox'],x['gt_bbox'])>=.5 for y in x['candidates'])) for x in d['items'] if x['split']=='full_eval']
    assert sum(q['covered'] for q in bundle['dots'])==133
    assert all(q['e']==q['fixed'] for q in bundle['dots']) and sum(q['e'] for q in bundle['dots'])==72
    wall=Image.new('RGB',(2000,1000))
    from PIL import ImageOps
    for i,row in enumerate(x for x in d['items'] if x['split']=='full_eval'):
        with Image.open((a.images or m)/row['image_rel_path']) as orig:
            wall.paste(ImageOps.fit(orig.convert('RGB'),(100,100),Image.Resampling.LANCZOS),(i%20*100,i//20*100))
    wall.save(out/'wall.jpg',quality=92)
    bundle['hashes']['wall.jpg']=digest(out/'wall.jpg')
    (here/'record.json').write_text(json.dumps(bundle,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main()
