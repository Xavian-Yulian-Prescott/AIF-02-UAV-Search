from pathlib import Path
import sys, math
from PIL import Image, ImageDraw
q=Path('qc')
a,b,cols,w=map(float,sys.argv[1:5]);cols=int(cols);w=int(w);h=round(w*9/16)
files=[p for p in sorted(q.glob('f?????.jpg')) if a<=int(p.stem[1:])/60<b]
page=Image.new('RGB',(cols*w,(h+18)*math.ceil(len(files)/cols)),(27,30,34))
for i,p in enumerate(files):
    x,y=i%cols*w,i//cols*(h+18)
    with Image.open(p) as im: page.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    ImageDraw.Draw(page).text((x+6,y+h+1),str(round(int(p.stem[1:])/60,2))+' s',fill='#aff2dd')
page.save(q/('sheet'+str(int(a))+'.jpg'),quality=93)
