"""Inspect final encoded images, including the frames on both sides of each handoff."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import cv2,numpy as np, json, sys
out=Path(sys.argv[1]);f=out/'只多看一眼_308s_全AI完整版.mp4'
times=[1.9,8.2,25.58,41.6,60.3,80.24,95.6,101.4,119.51,124.3,139.2,155.8,174.2,185.8,197.5,211.32,223.61,234.97,245.82,264.35,278.4,288.4,299.4,306.8]
titles=['01  俯瞰弯道','02  只有几十像素','03  只看一次','04  233 道留出题','05  检测覆盖率','06  五车并列','07  按区分度加权','08  排名换位','09  两张局部图','10  回看标注','11  错指行人','12  找回公交车','13  排除误判','14  在整图上判断方位','15  截掉画面边界','16  直接选号与等权初判','17  初判错因','18  命中集合重叠','19  两种策略的选区','20  无目标误报率','21  哪些信息要保留','22  画面与原声','23  制作委员会','24  片名与互动入口']
cap=cv2.VideoCapture(str(f));assert cap.isOpened()
def frame(t):
    cap.set(cv2.CAP_PROP_POS_FRAMES,round(t*60));ok,im=cap.read();assert ok
    return Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
def font(z):return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',z)
c=Image.new('RGB',(2112,2180),'#071620');dr=ImageDraw.Draw(c)
dr.text((48,24),'只多看一眼，应该看哪里？',font=font(45),fill='#fffaf0')
dr.text((2060,50),'AIF–02     /     M6     •     05:08     /     1080p60',font=font(24),fill='#84f7d8',anchor='rm')
for i,t in enumerate(times):
    x,y=47+(i%4)*508,115+(i//4)*340
    snap=frame(t).resize((494,278),Image.Resampling.LANCZOS);c.paste(snap,(x,y))
    dr.text((x+4,y+289),titles[i],font=font(22),fill='#edf4f4')
    dr.text((x+486,y+289),f'{int(t//60):02}:{int(t%60):02}',font=font(22),fill='#84f7d8',anchor='ra')
c.save(out/'qc_v3_sheet.jpg',quality=94,subsampling=0)
c.resize((1440,1486),Image.Resampling.LANCZOS).save('qc/review.jpg',quality=92)
cuts=[19.57,61.5,99.3,125.5,153.55,171.7,175.72,198.5,213.1,231.52,268.08,280.5,294.1,305.52]
sheet=Image.new('RGB',(5*280,len(cuts)*161),'#101c28')
for i,t in enumerate(cuts):
    for k,s in enumerate([-.43,-.18,0,.18,.43]):
        sheet.paste(frame(t+s).resize((278,156),Image.Resampling.LANCZOS),(k*280,i*161))
sheet.save('qc/edits.jpg',quality=90)
cap.release()
