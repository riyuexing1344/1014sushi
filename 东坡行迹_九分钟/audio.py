from pathlib import Path
import re, wave, json, subprocess as sp, numpy as np, win32com.client as com
F=r'D:\CJDUBS\0920videomaker\ffmpeg\bin\ffmpeg.exe'
rows=[l.split('｜') for l in Path('scenes.txt').read_text(encoding='utf-8-sig').splitlines()]; cache=Path('voice');cache.mkdir(exist_ok=True)
v=com.Dispatch('SAPI.SpVoice');v.Voice=next(x for x in v.GetVoices() if 'Huihui' in x.GetDescription());v.Rate=-2
allc=[]
for i,row in enumerate(rows):
 for sentence in re.findall(r'[^。！？]+[。！？]?',row[-1]):
  f=cache/f'{len(allc):03}.wav';s=com.Dispatch('SAPI.SpFileStream');s.Open(str(f.resolve()),3,False);v.AudioOutputStream=s;v.Speak(sentence.replace('一〇','一零'));s.Close()
  with wave.open(str(f)) as w: sr=w.getframerate(); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').copy()
  allc.append((i,sentence,a))
pauses={0:0,1:2,4:2,5:2,6:3,7:4,9:2,10:3,14:2,16:3,17:3,18:3,19:5,20:5};gaps=[pauses.get(i,0.5) if j==len(allc)-1 or allc[j+1][0]!=i else 0.14 for j,(i,t,a) in enumerate(allc)]
factor=sum(len(a)/sr for i,t,a in allc)/(537-sum(gaps));print('tempo',factor,flush=True)
mix=np.zeros(540*sr,np.float32);cursor=3.;timeline=[]
for j,(i,txt,a) in enumerate(allc):
 duration=len(a)/sr/factor; n=round(duration*sr); raw=sp.run([F,'-v','error','-f','s16le','-ar',str(sr),'-ac','1','-i','pipe:0','-af',f'atempo={factor}','-f','s16le','pipe:1'],input=a.tobytes(),stdout=sp.PIPE,check=True).stdout;b=np.frombuffer(raw,'<i2')[:n];k=round(cursor*sr);mix[k:k+len(b)]+=b*.82;timeline.append([i,txt,cursor,cursor+duration]);cursor+=duration+gaps[j]
json.dump(timeline,open('timeline.json','w',encoding='utf8'),ensure_ascii=False);rng=np.random.default_rng(71);scale=[196,220,261.63,293.66,329.63,392,440];
for j,start in enumerate(np.arange(.3,538,1.85)):
 freq=scale[[0,2,3,5,4,2,1,3,2,0,3,4,5,3,1,0][j%16]]*(.5 if j%4==0 else 1);t=np.arange(int(sr*3.7))/sr;note=sum(np.sin(2*np.pi*freq*h*t)*np.exp(-t*(1.3+h*.34))/h**1.6 for h in range(1,6))*np.minimum(1,t*38)*660;k=int(start*sr);n=min(len(note),len(mix)-k);mix[k:k+n]+=note[:n];
mix[-5*sr:]*=np.linspace(1,0,5*sr); 
with wave.open('mix.wav','wb') as w:w.setparams((1,2,sr,0,'NONE',''));w.writeframes(np.clip(mix,-32000,32000).astype('<i2').tobytes())
