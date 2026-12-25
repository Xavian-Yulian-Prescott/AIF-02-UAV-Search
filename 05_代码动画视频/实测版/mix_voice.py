"""Mix a local narration with the 88 s or 55 s video. No speech generation."""
from pathlib import Path
from argparse import ArgumentParser
import subprocess,sys,json
import numpy as np
import wave
P=ArgumentParser()
P.add_argument('narration',type=Path)
P.add_argument('--folder',type=Path,default=Path(__file__).resolve().parent)
P.add_argument('--duck',type=float,default=13,choices=[12,13,14])
P.add_argument('--offset',type=float,default=0.0)
P.add_argument('--short',action='store_true')
a=P.parse_args()
length=55 if a.short else 88
root=a.folder.resolve()
file=a.narration.resolve(strict=True)
if not (0<=a.offset<length):P.error('Offset outside film.')
voice=subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-map','0:a:0','-t',str(length+1),'-ac','1','-ar','48000','-af','highpass=f=80','-f','f32le','pipe:1'])
n=length*48000
x=np.frombuffer(voice,dtype='<f4').astype(float)
start=round(a.offset*48000)
if start+len(x)>n+2400: P.error('Narration extends beyond movie duration. Trim pauses before mixing.')
x=np.pad(x,(start,max(0,n-start-len(x))))[:n]
def rms(v):return np.sqrt(np.mean(v.reshape(-1,480)**2,axis=1))
r=rms(x)
if r.max()<.0001:P.error('Narration is silent.')
x=x*(.134/np.sqrt(np.mean(r[r>=r.max()*.095]**2)))
x=.86*np.tanh(x/.86)
gate=(r>max(r.max()*.024,.0002)).astype(float)
gate=np.convolve(gate,np.ones(31),'full')[9:9+len(r)].clip(0,1)
env=np.convolve(gate,np.hanning(17)/8,'same')
gain=10**(-a.duck/20)
g=1+(gain-1)*np.interp(np.arange(n)/480,np.arange(len(env)),env)
if root==Path(__file__).resolve().parent:
    from finish import ensure_stems
    ensure_stems(a.short)
def stem(name):
    with wave.open(str(root/'audio'/(('class_' if a.short else '')+name)),'rb') as f:
        assert f.getframerate()==48000 and f.getnchannels()==2 and f.getsampwidth()==2
        return np.frombuffer(f.readframes(n),dtype='<i2').reshape(n,2).astype(float)/32768
mix=stem('bgm.wav')*g[:,None]+.68*stem('sfx.wav')+x[:,None]
mix*=min(.87/np.max(abs(mix)),1)
out=root/('只多看一眼_旁白版_%ds.mp4'%length)
if out.resolve()==file:raise ValueError('Select another source file.')
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(root/('只多看一眼_%ds.mp4'%length)),
    '-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-map','0:v:0','-map','1:a:0',
    '-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart','-t',str(length),str(out)],
    input=mix.astype('<f4').tobytes(),check=True)
print(out)
