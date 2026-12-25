"""Rebuild the approved 88-second cut from the locally verified run and Sound recordings."""
from pathlib import Path
import argparse,base64,json,hashlib,subprocess,sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly,butter,sosfilt
HERE=Path(__file__).resolve().parent
A=HERE/'audio'
R=48000
MOVIE='只多看一眼_88s.mp4'
# start time, shot and kinetic direction, projected subtitle
cuts=[
(0,'航拍 · 沿弯道扫过七个候选',''),
(2,'疑问 · 大字和取景环分拍展开',''),
(4.5,'题面 · 用光带描出弯道','在这条弯道上，找一辆正在行驶的白色汽车。'),
(8,'双锁 · 收紧左右画面','先把目光放在 1 号和 2 号上。'),
(12,'近看 · 垂直移向 1 号','1 号的车顶是白的。车身呢？'),
(16,'近看 · 横移到 2 号','再看 2 号。模型对它的颜色更有把握。'),
(20,'对齐 · 两列证据分别落位','两辆车的三项判断都是“符合”，可靠度却不同。'),
(24,'同分 · 逐行计数','等权计分时，前五个候选并列，按原顺序选了 1 号。'),
(28,'分布 · 逐列读取每项判断','七个候选都符合“在弯道上”，这条线索区分不了它们。'),
(32,'权重 · 三条标尺抽出','颜色和行驶状态都有分歧，所以权重更高。'),
(34,'排序 · 两个名次沿弧线交换','再把每项的可靠度算进去，2 号升到第一。'),
(37.5,'分数 · 两条轨道停止交叉','如果只能放大一处，你会看哪里？'),
(40,'回到全图 · 定位两个选区','固定策略看第一名，选择性策略去查 1 号的颜色。'),
(42,'定位 · 36 帧同步拉出裁剪','每种策略都只多看一张同样大小的局部图。'),
(45,'复核 · 1 号的变化落在行驶状态','1 号的颜色判断没变，模型更确定它在行驶。'),
(48,'复核 · 重算并对齐两边决定','1 号的分数提高了，仍然落后于 2 号。'),
(50.5,'回收 · 镜头沿公路追到 2 号','看的地方不同，两个方法却都选了 2 号。'),
(53,'揭晓 · 叠加金色原始标注','对照原图标注，2 号命中。'),
(56,'换题 · 斜向切到校门道路','换一张图。你能找到正在路上行驶的黄色公交车吗？'),
(60,'错位 · 先对焦直接选择','直接选择给出了 13 号。框里是一个人。'),
(62.5,'悬念 · 视线从人移到公交车','逐项核验时，1 号的三项判断全是未知，暂时没有匹配。'),
(66,'同区 · 从原图拉出一份裁剪','这次，两种策略都放大了 1 号，共用同一次观察。'),
(69,'确认 · 三行判断逐拍更新','车型、颜色、行驶状态，三项都从未知变成了符合。'),
(72,'回填 · 回到公交车并揭晓','两种策略都从无匹配改选 1 号，命中了。'),
(75,'问题 · 镜头从一辆车退到样本墙','这一次放大有用。挑疑点查，整体会更准吗？'),
(78,'样本墙 · 每张原图变成一个格子','看完全部 200 道单目标题。'),
(80,'计数 · 逐个点亮命中题','两种复查都命中 72 题，命中率都是 36%。'),
(83,'对照 · 两种方法的命中集合重合','而且，它们命中的是同一批题。'),
(86,'收束 · 两条对照线归一','这组实验里，选择性复查没有提高命中率。')]
# editorial event, foley sample, playback ratio, peak, pan
cues=[
(0,'扫过画面','silk',1.47,.115,-.52),(.5,'候选落点','tap',1.22,.091,-.3),(1,'候选落点','wood',.84,.056,.14),(1.5,'末组候选','lens',1.19,.095,.45),
(2,'定格疑问','heavy',.77,.135,0),(2.5,'标题回应','glass',.93,.049,.25),(4.5,'道路展开','air',1.18,.085,-.27),(6,'题面','snap',1.53,.073,.1),(8,'分开画面','silk',.86,.09,0),
(9,'1号','wood',1.25,.10,-.55),(10,'2号','tap',1.08,.088,.57),(12,'镜头靠近','lens',.95,.12,-.2),(14,'颜色','glass',1.12,.043,.38),(16,'横移','air',1.57,.11,.42),(18,'置信度','tap',1.43,.07,-.15),
(20,'证据归位','stamp',1.2,.11,0),(21,'行驶状态','wood',.94,.057,.3),(22,'弯道','wood',1.1,.045,.43),(24,'同分','heavy',1.25,.085,-.1),(26,'排序','lens',1.67,.072,.15),
(28,'分布','silk',1.44,.082,.24),(30,'七项相同','wood',.77,.063,-.3),(32,'权重刻度','glass',1.33,.069,.1),(34,'排名换位','silk',.68,.132,-.13),(35,'名次锁定','stamp',.87,.108,.2),
(37.5,'追问','air',1.13,.081,.49),(40,'重回路面','heavy',.92,.12,-.05),(40.5,'固定策略','wood',1.38,.079,.58),(41,'选择性策略','tap',1.13,.083,-.62),(42,'两份裁剪','silk',.57,.155,0),(43,'落位','snap',1.53,.078,.06),
(45,'局部核实','glass',.76,.085,-.49),(46.5,'新可靠度','wood',1.49,.095,-.45),(48,'重新计分','stamp',1.34,.088,-.28),(50.5,'返回','air',.75,.094,.27),(53,'揭晓标注','lens',.97,.141,.12),
(56,'第二题','silk',1.04,.114,.39),(58,'观察空间','glass',.79,.042,-.37),(60,'直选','snap',.92,.107,-.4),(62.5,'无匹配','heavy',.72,.089,-.25),(64,'未知','glass',.56,.046,.38),(65.5,'拉近','air',1.4,.089,-.46),(66,'锁定公交车','lens',1.08,.138,0),
(69,'车型','tap',.95,.077,.34),(69.5,'颜色','wood',1.31,.086,.4),(70,'行驶','glass',1.16,.06,.47),(72,'回填标注','silk',.85,.111,-.51),(73,'命中','stamp',1.15,.129,.06),(75,'退出个案','air',.92,.11,-.11),(78,'样本墙','snap',.81,.122,.04),(80,'汇总','heavy',1.21,.077,-.13),(83,'配对','glass',.89,.06,.43),(86,'收尾','stamp',.82,.11,.03)]
def timing():
    shots=[dict(id='S%02d'%(i+1),start=t,end=cuts[i+1][0] if i+1<len(cuts) else 88,title=title,line=line,frameIn=int(t*60),frameOut=int((cuts[i+1][0] if i+1<len(cuts) else 88)*60)-1) for i,(t,title,line) in enumerate(cuts)]
    events=[dict(at=t,action=a,source=k,rate=s,peak=v,pan=p,frame60=int(t*60),sample48k=int(t*R)) for t,a,k,s,v,p in cues]
    return dict(duration=88,frameRate=60,bpm=120,shots=shots,events=events,beats=[dict(at=i/2,frame60=i*30,sample48k=i*24000) for i in range(176)])
def wav(name):
    sr,raw=wavfile.read(A/name)
    assert sr==R and raw.dtype==np.int16 and raw.shape[1]==2
    return raw.astype(float)/32768
def write(file,signal):
    assert abs(signal).max()<1
    wavfile.write(A/file,R,(signal*32767).round().astype('<i2'))
def sound(timeline):
    src=wav("foley.wav")
    windows=dict(silk=(.13,.92),lens=(1.594,2.02),tap=(3.044,3.23),snap=(4.58,5.02),wood=(7.625,7.8),glass=(9.124,9.6),air=(10.65,11.44),heavy=(13.65,13.96),stamp=(16.55,16.99))
    bg=wav("score.wav")
    assert len(bg)==R*88
    fx=np.zeros_like(bg)
    for e in timeline['events']:
        a,b=windows[e['source']]
        raw=src[round(a*R):round(b*R)]
        y=resample_poly(raw,100,round(100*e['rate']),axis=0)
        y=sosfilt(butter(2,80,fs=R,btype='highpass',output='sos'),y,axis=0)
        y[:90]*=np.linspace(0,1,90)[:,None]; y[-960:]*=np.linspace(1,0,960)[:,None]
        pos=e['sample48k']; p=e['pan']
        y=y/abs(y).max()*e['peak']
        fx[pos:pos+len(y)]+=y*np.sqrt([1-p,1+p])
    # Ride the live kit down in the busiest phrases and keep space for spoken commentary.
    sec=np.arange(len(bg))/R
    gain=np.interp(sec,[0,5,6,8,20,22,24,32,39,40,54,56,65,66,76,78,80,86,87.9],[1,1,.83,.98,1,.84,1.05,1.03,1,.82,.82,1,1,.86,.86,.93,.83,.98,1])
    bg=bg*gain[:,None]
    write("bgm.wav",bg); write("sfx.wav",fx)
    write("mix.wav",bg+fx)
def build():
    timeline=timing()
    sound(timeline)
    d=json.loads((HERE/'record.json').read_text('utf8'))
    assert not d['is_mock']
    for name,digest in d['hashes'].items():
        assert hashlib.sha256((HERE/'assets'/name).read_bytes()).hexdigest()==digest
    d['images']=['data:image/jpeg;base64,'+base64.b64encode((HERE/'assets'/name).read_bytes()).decode() for name in d['images']+['wall.jpg']]
    html=(HERE/'player.html').read_text('utf8').replace('/*DRAW*/',(HERE/'film.js').read_text('utf8')).replace('/*CLIP*/',json.dumps([d,timeline],ensure_ascii=False).replace('<','\\u003c'))
    (HERE/'animation.html').write_text(html,encoding='utf8')
    (HERE/'timeline.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=2),encoding='utf8')
    def stamp(t):return f"00:{int(t//60):02d}:{int(t%60):02d},{round(t%1*1000):03d}"
    subs=[(2,4.5,'满屏相似目标，只多看一眼，你看哪里？')]+[(s['start'],s['end'],s['line']) for s in timeline['shots'] if s['line']]
    for n,name in [(88,'subtitles'),(55,'classroom')]:
        (HERE/(name+'.srt')).write_text('\n\n'.join(f'{i+1}\n{stamp(start)} --> {stamp(min(n,end))}\n{line}' for i,(start,end,line) in enumerate(subs) if start<n)+'\n',encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--mode',default='master',choices=['prepare','qc','check','master'])
    p.add_argument('--backend',default='canvas',choices=['canvas','playwright'])
    p.add_argument('--fps',type=int,default=60,choices=[30,60])
    a=p.parse_args()
    build()
    if a.mode!='prepare':
        subprocess.run(['node','render.cjs',str(HERE),a.backend,a.mode,str(a.fps),'88',MOVIE],check=True,cwd=HERE)
        if a.mode=='master':subprocess.run([sys.executable,'-X','utf8',str(HERE/'finish.py')],check=True,cwd=HERE)
