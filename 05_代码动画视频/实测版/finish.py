"""Cut the short master, export a listening copy and audit both encoded files."""
from pathlib import Path
import subprocess,json,sys,os
from itertools import groupby
import numpy as np
from scipy.signal import correlate
from scipy.io import wavfile
from cut import A,R,HERE,MOVIE,write,wav
os.chdir(HERE)
def run(args):subprocess.run(['ffmpeg','-v','error','-y',*args],check=True)
def probe(file):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,duration,r_frame_rate,sample_rate,channels,pix_fmt,color_space','-of','json',str(file)]))['streams']
def short_stems():
    # Land the original final chord at 54 seconds.
    short=wav('bgm.wav')[:55*R].copy()
    x=wav('bgm.wav')[86*R:87*R]
    short[54*R:]=x
    short[54*R-1000:54*R]*=np.linspace(1,0,1000)[:,None]
    short[-14400:]*=np.linspace(1,0,14400)[:,None]
    fx=wav('sfx.wav')[:55*R].copy()
    for n,d in [('class_mix.wav',short+fx),('class_bgm.wav',short),('class_sfx.wav',fx)]:write(n,d)
def ensure_stems(short):
    from cut import sound,timing
    if not all((A/name).is_file() for name in ('bgm.wav','sfx.wav')):
        sound(timing())
    if short and not all((A/name).is_file() for name in ('class_mix.wav','class_bgm.wav','class_sfx.wav')):
        short_stems()
def outputs():
    short_stems()
    run(['-i',MOVIE,'-i','audio/class_mix.wav','-map','0:v','-map','1:a','-t','55','-c:v','libx264','-crf','15','-preset','veryfast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart','只多看一眼_55s.mp4'])
    run(['-i','audio/mix.wav','-codec:a','libmp3lame','-q:a','2','audio/mix.mp3'])
    run(['-i','audio/mix.mp3','-f','null','-'])
def verify(d):
    name=f'只多看一眼_{d}s.mp4'
    streams=probe(name)
    v,a=streams
    fps=round(float(v['r_frame_rate'].split('/')[0])/float(v['r_frame_rate'].split('/')[1]))
    assert float(v['duration'])==float(a['duration'])==d and int(v['nb_frames'])==d*fps and (v['width'],v['height'])==(1920,1080)
    assert v['pix_fmt']=='yuv420p' and v['codec_name']=='h264' and a['codec_name']=='aac' and a['sample_rate']=='48000' and a['channels']==2
    if d==55 and not (A/'class_mix.wav').is_file():
        ensure_stems(True)
    ref=wav(('class_' if d==55 else '')+'mix.wav')
    audio=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',name,'-map','0:a','-ac','2','-ar','48000','-f','f32le','pipe:1']),dtype='<f4').reshape(-1,2)
    lags={}
    for time in [0,2,8,12,20,24,34,40,42,46.5,50.5,53,54,56,60,66,69,73,78,80,86]:
        if time>=d:continue
        j=round(time*R); N=36000
        lag=int(correlate(audio[j:j+N,0],ref[j:j+N,0],method='fft').argmax()-N+1)
        assert abs(lag)<R/fps
        lags[str(time)]=lag
    p=subprocess.Popen(['ffmpeg','-v','error','-i',name,'-an','-vf','crop=1728:756:96:186,scale=320x140:flags=area,format=gray','-f','rawvideo','pipe:1'],stdout=subprocess.PIPE)
    diff=[];last=None
    while True:
        b=p.stdout.read(320*140)
        if not b:break
        x=np.frombuffer(b,'uint8').astype('float32')
        if last is not None:diff.append(float(abs(x-last).mean()))
        last=x
    assert p.wait()==0 and len(diff)==d*fps-1
    still=[(len(v),v[0][0]) for k,g in groupby(enumerate(diff),lambda a:a[1]<.015) if k and (v:=list(g))]
    longest=max(still,default=(0,0))
    assert longest[0] < fps*1.5, ('near-static interval requires inspection',longest)
    print(name,streams, 'Low change',[(round(n/fps,3),round(i/fps,3)) for n,i in sorted(still,reverse=True)[:4]],'audio lags',lags)
    return dict(streams=streams,frames_compared=len(diff)+1,near_static_max_s=round(longest[0]/fps,3),near_static_start_s=round(longest[1]/fps,3),audio_lag_samples=lags)
if __name__=='__main__':
    if '--verify-only' not in sys.argv:outputs()
    tl=json.loads((HERE/'timeline.json').read_text('utf8'))
    assert all(v['at']*60==v['frame60'] and v['at']*R==v['sample48k'] and int(v['at']*2)==v['at']*2 for v in tl['events'])
    report={str(n):verify(n) for n in [88,55]}
    report['shots']=len(tl['shots']);report['events']=len(tl['events']);report['beats']=len(tl['beats'])
    report['motion_method']='1728x756 at (96,186) scaled to 320x140. Mean absolute gray difference < 0.015 per frame.'
    (HERE/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
