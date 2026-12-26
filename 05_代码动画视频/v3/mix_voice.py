"""Offline original-length VO, equal-power bar edits and location-specific foley."""
from pathlib import Path
import subprocess, re, argparse
import numpy as np, soundfile as sf
from scipy import signal, ndimage
from build_v3_timeline import here, build, default, write, sha
R=48000
N=308*R
def n(t):return round(t*R)
def amp(db):return 10**(db/20)
def loud(x):
    cmd=['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar','48000','-ac',str(x.shape[1]),'-i','pipe:0','-filter:a','ebur128=peak=true:framelog=verbose','-f','null','-']
    s=subprocess.run(cmd,input=x.astype('<f4',copy=False).tobytes(),capture_output=True,check=True).stderr.decode(errors='replace')
    return {'lufs':float(re.findall(r'I:\s+([-+.0-9]+) LUFS',s)[-1]),'peak_dbtp':float(re.findall(r'Peak:\s+([-+.0-9]+) dBFS',s)[-1])}
def save(key,x):
    sf.write(str(folder/(key+'.wav')),x,R,subtype='PCM_24')
def cut(src):
    assert src.shape==(n(211.648),2)
    # With joins exactly 96 seconds apart, the source tail remains intact.
    # The return begins at source 172.08, giving four bars of lead-in to 180.08.
    out=np.zeros((N,2),'f')
    out[:n(178.08)]=src[:n(178.08)]
    for start,old,end in [(176.08,24.08,118.08),(268.08,172.08,211.648)]:
        i=n(start);b=src[n(old):n(end)];k=n(2)
        angle=np.linspace(0,np.pi/2,k,dtype='f')[:,None]
        out[i:i+k]=out[i:i+k]*np.cos(angle)+b[:k]*np.sin(angle)
        out[i+k:i+len(b)]=b[k:]
    return out
def limit(x):
    # Stereo-linked look-ahead, retain ordinary transients unaltered.
    peaks=np.abs(x).max(axis=1).reshape(-1,48).max(1)
    gain=np.minimum(1,amp(-1.65)/(ndimage.maximum_filter1d(peaks,61)+1e-8))
    gain=ndimage.gaussian_filter1d(gain,7)
    x*=np.repeat(gain,48)[:,None]
    return x
def fx():
    rng=np.random.default_rng(623)
    events=[
    (.58,'scan',-15,-.7),(1.58,'click',-21,.45),(2.58,'lens',-14,.15),(5.58,'zoom',-16,.3),(8.08,'grid',-17,-.2),
    (11.08,'reverse',-13,-.4),(14.58,'lens',-16,-.7),(17.08,'click',-16,.7),(20.08,'slide',-14,.45),(23.08,'tap',-16,-.2),(25.08,'tap',-16,.35),
    (27.58,'fall',-11,-.12),(32.08,'slide',-15,.2),(34.08,'grid',-18,-.6),(38.08,'lock',-16,-.22),(40.58,'lens',-17,.65),
    (44.58,'scan',-14,-.4),(47.58,'grid',-17,.55),(51.58,'slide',-15,.4),(53.58,'lock',-13,.2),(56.08,'tap',-16,-.3),
    (61.58,'zoom',-11,-.15),(67.08,'reverse',-15,-.48),(70.58,'tap',-16,-.2),(71.58,'tap',-17,.1),(72.58,'tap',-16,.4),
    (74.08,'grid',-17,.35),(77.58,'click',-15,.1),(80.08,'low',-16,-.2),(84.08,'scan',-18,.4),(89.58,'tap',-17,-.2),(92.58,'reverse',-18,.1),
    (96.08,'grid',-18,-.2),(99.58,'swap',-11,-.7),(102.58,'fall',-13,.05),(106.58,'click',-17,.4),(111.58,'zoom',-12,-.7),(114.08,'zoom',-13,.75),
    (118.08,'lock',-15,.6),(121.58,'chime',-12,.15),(125.58,'slide',-11,.2),(130.08,'grid',-15,-.25),(135.58,'zoom',-16,.3),(139.08,'low',-13,-.1),
    (141.08,'grid',-17,.5),(146.58,'zoom',-11,-.6),(149.58,'check',-14,-.25),(150.08,'check',-13,.15),(150.58,'check',-13,.5),(152.58,'chime',-10,.4),
    (158.08,'slide',-12,-.2),(163.08,'scan',-16,-.3),(165.08,'lens',-14,.25),(167.58,'zoom',-13,.2),(170.08,'low',-12,.42),(172.58,'swap',-15,-.56),
    (173.58,'chime',-12,-.2),(179.58,'tap',-20,.2),(183.58,'lock',-19,.55),(187.58,'slice',-11,-.3),(190.08,'reverse',-21,-.1),(194.08,'low',-12,.3),
    (198.58,'fall',-10,-.1),(204.58,'slide',-15,.4),(207.08,'lock',-14,.48),(210.58,'tap',-15,-.2),(213.08,'grid',-14,.2),(219.58,'low',-17,.35),(222.08,'click',-16,.3),
    (225.08,'reverse',-13,-.5),(228.08,'grid',-17,.2),(231.58,'swap',-15,-.4),(233.58,'lock',-14,.5),(237.58,'slide',-16,.5),(243.08,'tap',-16,.2),
    (247.08,'slice',-13,.07),(250.58,'click',-18,-.1),(252.58,'slide',-16,.4),(255.58,'grid',-17,-.3),(260.08,'fall',-14,.4),(262.58,'chime',-13,-.2),
    (266.58,'reverse',-13,.25),(269.58,'lens',-14,-.6),(271.58,'click',-14,.15),(273.58,'lock',-14,.6),(276.08,'chime',-13,0),
    (280.58,'slide',-17,-.5),(284.08,'grid',-20,-.2),(287.08,'lens',-20,.4),(290.58,'reverse',-15,.45),(294.08,'lock',-16,.1),(305.58,'chime',-18,.15)]
    out=np.zeros((N,2),'f')
    for at,kind,db,pan in events:
        def add(y,a=1,offset=0,sweep=0):
            i=n(at+offset)
            r=np.linspace(0,1,len(y))
            p=np.clip(pan+sweep*(r-.5),-1,1)*.5+.5
            y=y/(np.max(np.abs(y))+1e-7)*amp(db)*a
            y*=np.minimum(1,r*160)*np.minimum(1,(1-r)*20)
            out[i:i+len(y)]+=y[:,None]*np.column_stack([np.cos(p*np.pi/2),np.sin(p*np.pi/2)])
        def body(hz,end,dur,g=1,shift=0):
            u=np.arange(n(dur))/R
            add(np.sin(np.pi*2*(end*u+(hz-end)*.022*(1-np.exp(-u/.022))))*np.exp(-5*u/dur),g,shift)
        def air(a,b,d,g,pow=1,shift=0):
            u=np.linspace(0,1,n(d))
            y=signal.sosfilt(signal.butter(2,[a,b],btype='band',fs=R,output='sos'),rng.normal(size=u.size))
            add(y*np.sin(np.pi*u**pow)**2,g,shift,1.1)
        if kind in ('reverse','zoom','slide','scan','swap','slice','fall'):
            length={'zoom':.59,'reverse':.9,'slide':.5,'scan':1.17,'swap':.42,'slice':.27,'fall':.65}[kind]
            air(130,1900 if kind!='slice' else 5100,length,.88,1.55,-length*.68 if kind!='scan' else -.34)
            air(1200,6800,length*.62,.2,1.05,-length*.38)
            if kind!='scan':body(144,44 if kind=='fall' else 73,.6 if kind=='fall' else .24,.7)
        elif kind=='grid':
            for j in range(7):
                body(1280+rng.uniform(0,300),830,.029,.43-j*.038,j*.047+rng.uniform(0,.014))
        elif kind in ('tap','check','chime','lock'):
            hz={'tap':860,'check':1130,'chime':1310,'lock':710}[kind]*rng.uniform(.975,1.025)
            body(hz*1.22,hz,.78 if kind=='chime' else .155,.37)
            body(360,180,.14,.67)
            if kind=='chime':
                body(2290,2251,1.08,.085,.014);air(1250,6850,.55,.23,.67,-.115)
        elif kind=='low':
            body(182,51,.47);air(150,720,.25,.5,.52,-.03)
        else:
            air(560,5400,.065,.83,.54,-.01);body(620,317,.063,.68)
            if kind=='lens':air(340,1870,.142,.68,.81,.047)
    write(here/'sound_cues.json',events)
    return out*amp(-6)
def main(args):
    path=args.vo_manifest
    T=build(path)
    bgm=args.bgm;src,sr=sf.read(bgm,dtype='float32')
    assert sr==R and sha(bgm)=='b53ff4e1fa53ae4c1ae862eced0cfc22ec3e0d4482ea55b8d6099e2437e9209e'
    music=cut(src);del src
    spec={'source':sha(bgm),'music_input':loud(music),'nominal_bpm':120,'crossfades_sec':[[176.08,178.08],[268.08,270.08]],'duck_db':-13,'silence':[175.2,176.0],'vo':[]}
    music*=amp(-16.6-spec['music_input']['lufs'])
    env_t=[0,174.7,175.2,176,176.32,177.98,185.2,187.5,197.6,199.4,305.5,307.648,308]
    env_v=[1,1,0,0,.41,.66,.7,.44,.55,1,1,0,0]
    env=np.interp(np.arange(N)/R,env_t,env_v).astype('f')
    music*=env[:,None]
    vo=np.zeros((N,2),'f')
    for r in T['shots'][:-1]:
        y,s=sf.read(path.parent/r['file'],dtype='float32')
        assert y.ndim==1 and s==44100
        y=signal.resample_poly(y,160,147,window=('kaiser',10.5))
        y=signal.sosfilt(signal.butter(2,80,btype='highpass',fs=R,output='sos'),y).astype('f')
        y=np.column_stack([y,y]);l=loud(y)
        y*=amp(-16-l['lufs'])
        i=n(r['cue'])
        assert i+len(y)<n(r['end'])
        vo[i:i+len(y)]=y
        spec['vo'].append(dict(id=r['id'],gain_db=-16-l['lufs'],start_sample=i,samples=len(y)))
    limit(vo);vo*=amp(-16-loud(vo)['lufs']);save('voice_v3',vo)
    spec['speech']=loud(vo)
    write(here/'voice_peaks.json',np.round(np.abs(vo[n(280.5):n(294),0]).reshape(-1,200).max(axis=1),5).tolist())
    db=np.abs(vo[:,0].reshape(-1,480)).max(1)
    gate=ndimage.maximum_filter1d((db>amp(-47)).astype('f'),size=64,origin=9)
    gate=ndimage.gaussian_filter1d(gate,10)
    side=10**(-13*gate/20)
    side=np.interp(np.arange(N)/480,np.arange(len(side)),side).astype('f')
    foley=fx()
    foley*=env[:,None]
    save('foley_v3',foley)
    score=limit(music.copy())
    mix=limit(vo+music*side[:,None]+foley)
    assert not np.any(mix[n(175.2):n(176.)])
    save('music_v3',score);save('mix_v3',mix)
    spec.update(full=loud(mix),score=loud(score),sfx=loud(foley))
    write(here/'mix_report.json',spec)
    print({k:v for k,v in spec.items() if k!='vo'})
if __name__=='__main__':
    folder=here/'audio';folder.mkdir(exist_ok=True)
    p=argparse.ArgumentParser()
    p.add_argument('--vo-manifest',type=Path,default=default)
    p.add_argument('--bgm',type=Path,default=here.parent/'v3_audio/bgm/flow_bgm_210s.wav')
    main(p.parse_args())
