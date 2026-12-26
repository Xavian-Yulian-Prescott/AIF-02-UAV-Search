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
direct = [
    ('俯冲 · 7 框扫过后推向车顶，读出原图像素', [(0.0, '百米高空往下看'), (1.9, '一辆汽车在整张航拍图里'), (4.8, '其实只有几十个像素大')]),
    ('拉远 · 轮流追踪 1、2 号，再将二者并置', [(0.0, '现在，我们要让 AI 在满屏相似目标里'), (3.95, '精准找出：在弯曲道路上行驶的白色汽车'), (8.65, '如果算力只允许它放大多看一眼'), (11.75, '它该看最像的，还是最拿不准的？')]),
    ('抽离 · 233 张航拍底片依次铺开并分成两组', [(0.0, '回答之前，先亮一张很多人会藏起来的底牌'), (4.45, '我们用 233 张互不重复的真实航拍图'), (8.6, '搭了独立考场，200 道单目标题'), (12.1, '加上 33 道图里根本没有目标的陷阱题')]),
    ('扫描 · 框选视野收成 200 格，按真实覆盖结果显影', [(0.0, '前端检测器先在不看答案的前提下画候选框'), (4.6, '残酷的现实立刻出现了'), (7.15, '只有 66.5% 的题被框住了真值'), (11.1, '剩下三分之一，在大模型开口前就已经丢了')]),
    ('拆分 · 三条条件入列，五个同分候选并列', [(0.0, '回到第一道弯道白车'), (2.55, '直接靠直觉猜容易撞大运'), (5.45, '所以我们把指令拆成三条证据'), (8.8, '白色、行驶中、在弯道上'), (12.1, '可如果三项等权打分，前五辆车全平手'), (16.15, '系统只能按顺序误选了 1 号')]),
    ('重排 · 放大证据差异，排名沿弧线交叉', [(0.0, '仔细看证据矩阵'), (1.9, '几乎所有车都在弯道上'), (4.55, '这条线索拉不开差距'), (6.95, '真正分胜负的，是颜色和状态'), (10.45, '加上区分度权重'), (12.15, '再算进模型对每一项的把握度'), (14.95, '零额外调用，2 号直接反超升到第一！')]),
    ('分屏 · 各拉出一张实际裁剪，收回原图揭示标注', [(0.0, '现在进入核心对决：两种复查策略'), (4.2, '严格只准多看一张同样大小的高清局部图'), (8.6, '左边固定查第一名 2 号'), (11.2, '右边专查最没把握的 1 号'), (14.2, '放大后 1 号分涨了，仍没追上'), (17.7, '揭晓真值，2 号命中！')]),
    ('穿入街景 · 二十个检测框追到错误的 13 号', [(0.0, '只多看一眼，真能绝境改命吗？'), (3.6, '看这道 20 个候选框的密集考题'), (6.7, '找道路上行驶的黄色公交车'), (9.6, '直接选号和长提示'), (11.65, '竟然把 13 号行人当成了公交车'), (15.15, '结构化初判全标未知，干脆放弃')]),
    ('放大 · 三枚未知翻面，实拍轮廓与真值重合', [(0.0, '直到把 1 号局部拉到高清'), (2.45, '三条未知瞬间全转确认符合！'), (6.0, '0.96 交并比，硬生生把正确答案救了回来')]),
    ('移焦 · 6 号被否决，镜头左移接住 7 号', [(0.0, '放大不仅能救未知，还能给假冠军打假'), (4.6, '这道住宅区红车题，初判原本锁定了 6 号'), (9.05, '放大一眼拆穿它根本不是红车'), (12.35, '当场否决，顺位推举 7 号精准命中')]),
    ('退潮 · 剥去全图边界，让孤立的公交车失去方向', [(0.0, '但好研究从不只讲好消息'), (2.9, '看这道题：找画面偏右上的公交车'), (6.95, '看整图时，四种方法全都答对了'), (10.45, '可一裁剪成局部特写，周围边界消失'), (14.2, '全局方位感荡然无存'), (16.6, '模型竟亲手把正确答案否决了！')]),
    ('核算 · 频数落到同尺度横轴，再展开错误分布', [(0.0, '回到 200 道单目标留出题的总账'), (3.1, '第一个反直觉现象来了'), (5.5, '为什么直接猜的 A 反而拿到最高的 53%'), (9.95, '结构化初判却降到 35.5%？'), (13.85, '因为面对 20 个框，一次性填完整矩阵'), (17.55, '让 32B 模型明显过载'), (20.25, '11 题格式崩坏，还有 7 题真值被硬否决误杀')]),
    ('叠合 · 两组命中照同一题号配准，复查区域分流', [(0.0, '第二个反直觉更惊人'), (2.5, '选择性复查和固定复查'), (5.1, '竟然命中了完全相同的 72 题'), (8.25, '改对 0、改错 0'), (10.7, '不是挑着看没用，而是 32B 模型初判太自信'), (15.35, '极少承认未知'), (17.1, '超过九成样本退回了同一个区域')]),
    ('撤框 · 无目标原图退场，33 个逐题结果落入双行', [(0.0, '真正的转折，藏在那 33 道根本没有目标的图里'), (5.1, '单目标最高的直接选号'), (7.45, '竟有 72.7% 都在睁眼瞎编'), (11.2, '引入结构化核验与复查后'), (13.75, '误报率硬生生压低了 21.2 个百分点！')]),
    ('回看 · 三个场景按语义横向展开', [(0.0, '多看一眼从不是万能药'), (2.6, '知道何时放大看细节、何时保住全局'), (6.6, '何时坦诚说没有'), (8.55, '才是让无人机视觉真正可靠的第一步')]),
    ('转场 · 全片计时接入幕后分层与片名', [(0.0, '对了，你刚刚看完的这三分半钟'), (3.15, '从数据、实验、动画渲染'), (6.1, '到此刻的配乐和我的声音'), (8.65, '幕后站着一个特别的制作委员会')]),
    ('谢幕 · 双列五行定版，落款及互动入口收束', []),
]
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
