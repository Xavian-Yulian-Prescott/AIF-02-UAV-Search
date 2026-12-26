"""Concatenate the five frame ranges, reuse one H.264 stream and verify the two soundtracks."""
import argparse, subprocess as sp, shutil, os, json, hashlib
from pathlib import Path
from build_v3_timeline import read, write, here, sha
import numpy as np, soundfile as sf
from scipy import signal
os.chdir(here)
fps=60;rate=48000
ranges=[0,61.5,125.5,198.5,280.5,308]
outnames=['只多看一眼_308s_全AI完整版.mp4','只多看一眼_308s_纯配乐备用版.mp4']
def run(args,capture=False):
    return sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-y',*map(str,args)],check=True,stdout=sp.PIPE if capture else None).stdout
def probe(movie):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,r_frame_rate,nb_frames,pix_fmt,width,height,sample_rate,channels,color_space,start_time,duration,bit_rate:format=duration,size','-of','json',str(movie)]))
def combined(out):
    filelist=[]
    for a,b in zip(ranges,ranges[1:]):
        f=Path(f'parts/clip_{a}.mp4')
        check=read(Path(f'qc/master_{a}.json'))
        assert check['b']==b and not check['warnings'],check
        v=probe(f)['streams'][0]
        assert int(v['nb_frames'])==round((b-a)*60) and v['r_frame_rate']=='60/1'
        filelist.append(f"file '{f.name}'\nduration {b-a:.6f}\n")
    Path('parts/ranges.txt').write_text(''.join(filelist),encoding='ascii')
    run(['-f','concat','-safe','1','-i','parts/ranges.txt','-map','0:v:0','-c:v','copy','-video_track_timescale','60000','parts/film.mp4'])
    for i,stem in enumerate(['mix_v3','music_v3']):
        movie=out/outnames[i]
        run(['-i','parts/film.mp4','-i','audio/'+stem+'.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-video_track_timescale','60000','-c:a','aac','-ar','48000','-ac','2','-b:a','256k','-movflags','+faststart','-metadata','title='+movie.stem,movie])
        print(movie,probe(movie),flush=True)
def audit(out):
    timeline=read(Path('timeline_v3.json'));data=read(Path('record.json'))
    report=dict(run_id=data['run'],source_sha256=data['results_sha256'],vision=data['stats'],shots=17,subtitles=len(timeline['subtitles']),mix=read(Path('mix_report.json')),encoded=[],bounds=[read(Path(f'qc/master_{a}.json')) for a in ranges[:-1]])
    for i,name in enumerate(outnames):
        file=out/name;meta=probe(file);v,a=meta['streams']
        assert (v['width'],v['height'],v['r_frame_rate'],v['codec_name'],v['pix_fmt'],int(v['nb_frames']))==(1920,1080,'60/1','h264','yuv420p',18480)
        assert (a['codec_name'],int(a['channels']),int(a['sample_rate']))==('aac',2,48000)
        assert all(abs(float(x['duration'])-308)<.001 for x in [v,a,meta['format']]) and float(a['start_time'])==float(v['start_time'])==0
        bits=run(['-i',file,'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-'],True).decode().strip()
        # For identical video streams it is sufficient to decode video once; decode both AAC streams.
        if i==0: run(['-i',file,'-map','0:v:0','-an','-f','null','-'])
        else:assert bits==report['encoded'][0]['h264']
        t=np.frombuffer(run(['-i',file,'-map','0:a:0','-ac','1','-ar','48000','-f','f32le','pipe:1'],True),'<f4')
        ref,sr=sf.read('audio/'+['mix_v3','music_v3'][i]+'.wav',dtype='float32');ref=ref.mean(axis=1)
        assert sr==rate and len(ref)==rate*308 and len(t)>=len(ref)
        t=t[:len(ref)]
        assert float(np.abs(t[round(175.25*rate):round(175.95*rate)]).max())<.0001
        assert np.isfinite(t).all()
        corr=float(np.dot(t,ref)/(np.linalg.norm(t)*np.linalg.norm(ref)))
        assert corr>.995
        marks=[]
        if i==0:
            voice,sr=sf.read('audio/voice_v3.wav',dtype='float32')
            for row in timeline['shots'][:-1]:
                start=round(row['cue']*sr);end=start+round(row['duration']*sr)
                x=t[start-2400:end+2400];y=voice[start:end,0]
                q=signal.correlate(x,y,mode='valid',method='fft')
                lag=int(q.argmax())-2400
                r=float(q.max()/np.linalg.norm(y)/np.linalg.norm(x))
                marks.append(dict(id=row['id'],cue=row['cue'],offset_samples=lag,corr=round(r,4)))
                assert abs(lag)<80 and r>.84,(row['id'],lag,r)
            report['speech_sync']=marks
        report['encoded'].append(dict(name=name,sha256=sha(file),h264=bits,metadata=meta,pcm_correlation=corr))
        print('OK',name,bits,corr,flush=True)
    write(out/'verification_v3.json',report)
def deliver(out):
    aux=out/'无损音频';aux.mkdir(exist_ok=True)
    for src,key in [('audio/mix_v3.wav','全AI混音_308s_48k24.wav'),('audio/music_v3.wav','纯配乐_308s_48k24.wav'),('../v3_audio/bgm/flow_bgm_210s.wav','Precision Matrix_发布原件.wav')]:
        shutil.copyfile(src,aux/key);assert sha(Path(src))==sha(aux/key)
    for file in ['timeline_v3.json','subtitles_v3.srt']:
        shutil.copyfile(file,out/file)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--only',choices=['mux','verify','deliver','all'],default='all')
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    if a.only in ('mux','all'):combined(a.out)
    if a.only in ('deliver','all'):deliver(a.out)
    if a.only in ('verify','all'):audit(a.out)
