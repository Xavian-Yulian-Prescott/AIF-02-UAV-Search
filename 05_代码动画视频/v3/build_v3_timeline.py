"""Create 60 fps cue sheet and concise Chinese subtitles. Do not time-stretch speech."""
import json, argparse, hashlib
from pathlib import Path
import soundfile as sf
here=Path(__file__).resolve().parent
default=here.parent/'v3_audio/vo/vo_manifest.json'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Text changes follow the recorded phrases, not the obsolete 210-second storyboard.
direct=[
('俯冲 · 7 框扫过后推向车顶，读出原图像素',[(0,'从百米高空往下看'),(2,'一辆车在整张航拍图里'),(4.9,'只有几十个像素大')]),
('拉远 · 轮流追踪 1、2 号，再将二者并置',[(0,'让 AI 在相似目标里'),(2.9,'找出这样一辆车'),(5.3,'在弯道上行驶的白色汽车'),(8.65,'只允许放大一次'),(11.55,'看最像的，还是最拿不准的？')]),
('抽离 · 233 张航拍底片依次铺开并分成两组',[(0,'回答之前，先亮一张底牌'),(4.25,'233 张互不重复的真实航拍图'),(7.95,'组成独立测试集'),(10.4,'200 道单目标题'),(12.6,'再加 33 道没有目标的题')]),
('扫描 · 框选视野收成 200 格，按真实覆盖结果显影',[(0,'检测器先在不看答案时画框'),(4.5,'实际能框住多少目标？'),(7,'只有 66.5% 的题覆盖了目标'),(11,'其余约三分之一'),(12.55,'在模型选择之前就漏掉了')]),
('拆分 · 三条条件入列，五个同分候选并列',[(0,'回到弯道白车这道题'),(2.5,'单靠直觉容易撞大运'),(5.4,'把指令拆成三条证据'),(8.8,'白色、行驶中、在弯道上'),(12,'如果三项等权打分'),(14.2,'前五辆车全部同分'),(16.15,'按顺序误选了 1 号')]),
('重排 · 放大证据差异，排名沿弧线交叉',[(0,'仔细看这张证据矩阵'),(1.8,'几乎所有车都在弯道上'),(4.5,'这条线索拉不开差距'),(6.9,'颜色和状态才有区分度'),(10.35,'按区分度加权'),(12.15,'再计入每一项的把握度'),(14.95,'无需额外调用'),(16.4,'2 号反超，升到第一')]),
('分屏 · 各拉出一张实际裁剪，收回原图揭示标注',[(0,'两种复查策略，正面对比'),(3.95,'各看一张同样大的高清局部图'),(8.55,'左边固定查第一名 2 号'),(11.2,'右边查最没把握的 1 号'),(14.1,'1 号涨分，仍没追上'),(17.7,'揭晓原图标注，2 号命中')]),
('穿入街景 · 二十个检测框追到错误的 13 号',[(0,'多看一眼，能挽回失误吗？'),(3.55,'这里有 20 个候选框'),(6.65,'要找道路上行驶的黄色公交车'),(9.55,'直接选号和长提示'),(11.65,'都把 13 号行人当成了公交车'),(15.05,'结构化初判全部标为未知'),(17.55,'模型放弃选择')]),
('放大 · 三枚未知翻面，实拍轮廓与真值重合',[(0,'放大 1 号的高清局部'),(2.45,'三条未知全部转为符合'),(5.95,'交并比达到 0.96'),(7.55,'这次复查救回了正确答案')]),
('移焦 · 6 号被否决，镜头左移接住 7 号',[(0,'放大还能帮我们排除误判'),(4.55,'这次要找住宅区的红车'),(6.5,'初判锁定了 6 号'),(9,'局部显示，6 号并非红色'),(12.3,'否决 6 号'),(13.75,'顺位选中 7 号，命中')]),
('退潮 · 剥去全图边界，让孤立的公交车失去方向',[(0,'但复查也会把对的改错'),(2.9,'再看一道题'),(4.25,'找画面偏右上的公交车'),(6.95,'看整图时，四种方法全答对'),(10.4,'一旦只看局部特写'),(12.6,'周围边界消失，方位难辨'),(16.6,'模型否决了原本正确的答案')]),
('核算 · 频数落到同尺度横轴，再展开错误分布',[(0,'回到 200 道单目标留出题'),(3,'第一个反直觉的结果'),(5.5,'为什么直接选号的 A'),(7.25,'反而以 53% 的命中率领先？'),(9.95,'等权初判却降到 35.5%'),(13.9,'面对多达 20 个候选框'),(15.65,'模型要一次填完整张矩阵'),(17.45,'这可能带来额外负担'),(20.25,'11 题出现格式错误'),(22.25,'另有 7 题误否决了正确候选')]),
('叠合 · 两组命中照同一题号配准，复查区域分流',[(0,'第二个意外来自复查策略'),(2.45,'选择性复查和固定复查'),(5,'命中完全相同的 72 题'),(8.2,'改对 0 题，改错 0 题'),(10.6,'这就能说选区没有用吗？'),(12.2,'初判往往给出高把握度'),(15.35,'很少标为未知'),(16.95,'超过九成复查选了同一区域')]),
('撤框 · 无目标原图退场，33 个逐题结果落入双行',[(0,'转折藏在另外 33 道题里'),(2.4,'图中根本没有目标'),(5.1,'单目标表现最好的直接选号'),(7.45,'误报率却达到 72.7%'),(11.25,'引入结构化核验和固定复查'),(14.2,'误报率降低 21.2 个百分点')]),
('回看 · 三个场景按语义横向展开',[(0,'多看一眼并非万能'),(2.5,'何时放大看细节'),(4.8,'何时保住全局'),(6.45,'何时坦诚地说没有'),(8.55,'这是让无人机视觉可靠的第一步')]),
('转场 · 全片计时接入幕后分层与片名',[(0,'对了，刚刚看到的这段影片'),(3.1,'从数据、实验到动画渲染'),(6.1,'再到此刻的配乐和我的声音'),(8.6,'幕后有一个特别的制作委员会')]),
('谢幕 · 双列五行定版，落款及互动入口收束',[])]
def timecode(t):
    q=round(t*1000);return f'{q//3600000:02}:{q//60000%60:02}:{q//1000%60:02},{q%1000:03}'
def build(path=default):
    m=read(path); shots=[];subs=[]
    assert len(m['shots'])==16 and m['recommended_total_sec']==308 and m['credits_slot_sec']==14
    for i,r in enumerate(m['shots']):
        f=path.parent/r['file'];q=sf.info(str(f));duration=q.frames/q.samplerate;cue=r['vo_cue_ms']/1000
        start,end=r['slot_start_sec'],r['slot_end_sec']
        assert abs(duration-r['speech_sec'])<.0011 and abs(cue-start-r['pre_pad_sec'])<.001
        assert cue+duration<=end and start==(shots[-1]['end'] if i else 0)
        assert all(abs(x*2-round(x*2))<.001 for x in (start,end))
        line,parts=direct[i]
        shots.append(dict(id=r['id'],act=r['act'],start=start,end=end,f0=round(60*start),f1=round(60*end),cue=cue,vo_cue_ms=r['vo_cue_ms'],file=r['file'],sha256=sha(f),source_samples=q.frames,source_rate=q.samplerate,duration=duration,motion=line))
        for j,(offset,s) in enumerate(parts):
            assert len(s)<=18,s
            until=cue+parts[j+1][0] if j<len(parts)-1 else min(cue+duration+.48,end-.20)
            subs.append(dict(start=round(cue+offset,3),end=round(until,3),line=s))
    assert shots[-1]['end']==294 and all(a['end']<=b['start'] for a,b in zip(subs,subs[1:]))
    shots.append(dict(id='S17',act=6,start=294,end=308,f0=17640,f1=18480,motion=direct[-1][0]))
    data=dict(fps=60,total=308,shots=shots,subtitles=subs)
    write(here/'timeline_v3.json',data)
    (here/'subtitles_v3.srt').write_text(''.join(f"{i+1}\n{timecode(q['start'])} --> {timecode(q['end'])}\n{q['line']}\n\n" for i,q in enumerate(subs)).rstrip()+"\n",encoding='utf-8-sig')
    print(len(shots),len(subs),sum(x.get('duration',0) for x in shots),min(q['end']-q['start'] for q in subs))
    return data
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--vo-manifest',default=default,type=Path)
    build(p.parse_args().vo_manifest)
