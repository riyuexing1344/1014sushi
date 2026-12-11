from pathlib import Path
import re,os,math,wave,subprocess as sp,json,random
import numpy as np,win32com.client as com
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]; os.chdir(R)
ff=r'D:\CJDUBS\0920videomaker\ffmpeg\bin\ffmpeg.exe'; font=lambda n:ImageFont.truetype('assets/simkai.ttf',n)
text=next(Path('sources').glob('*口播*')).read_text('utf8').split('### 第一幕')[1].split('## 三')[0]; paras=re.findall(r'^\d+\. (.+)$',text,re.M);assert len(paras)==24
paras[0]='关于唤鱼池，青神流传着这样一个民间故事。'+paras[0];paras[2]+='这个故事是民间传说，并非出自苏轼的《亡妻王氏墓志铭》。'
t=com.Dispatch('SAPI.SpObjectToken');t.SetId(r'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_zhCN_KangkangM');v=com.Dispatch('SAPI.SpVoice');v.Voice=t
scenes=['中岩鱼池','灯下读书','屏后听客','同行凤翔','归葬眉山','密州记梦','自难忘']; dates=['至和元年前　·　青神','1054　·　至和元年成婚','眉山　·　苏家庭堂','1059 生子　／　1061 赴凤翔','1065　·　治平二年五月','1075　·　熙宁八年正月','苏轼与王弗　·　尾声']; words='一汪清潭 两纸同题 韵成双璧 相伴书斋 接续遗文 敏而静 赤诚待客 屏后之言 识人于微 长子苏迈 举家远行 初入仕途 雪下旧藏 五月别离 归于故土 为妻作铭 十年之后 夜记梦 两茫茫 十一年 朝夕相伴 亦是知己 一场梦 自难忘'.split(); acts=[0]*3+[1]*3+[2]*3+[3]*4+[4]*3+[5]*3+[6]*5
# An original, front-facing cel narrator; mouth animation is driven by the recorded voice.
for a in range(7):
 rng=random.Random(72+a); im=Image.new('RGB',(1280,720),(239-a,231-a,208-a));d=ImageDraw.Draw(im); ink='#263c39';d.ellipse((890,75,1044,229),fill=['#dbab80','#dcb697','#d8baa0','#d9ac74','#c4c3b6','#ece7ce','#dfc3a0'][a]);
 for j,c in enumerate(['#c9cdb7','#a7b7a4','#839e91','#5a8076']):
  pts=[(x,round(350+50*j+50*math.sin(x/160+a+j)+28*math.cos(x/73+j)+rng.uniform(-3,3))) for x in range(-10,1301,8)];d.polygon(pts+[(1300,720),(0,720)],fill=c)
 for k in range(140):
  x=rng.randrange(1280);y=rng.randrange(535,718);d.line((x,y,x+rng.randrange(4,63),y),fill='#759587')
 # scholar in blue robes, a wrapped cap, ivory collar, ochre skin
 d.polygon([(705,646),(745,491),(812,448),(876,425),(958,425),(1054,476),(1100,504),(1158,646)],fill='#355452',outline=ink,width=4);d.polygon([(857,428),(908,483),(968,425),(993,444),(921,535),(834,448)],fill='#e2d8bd',outline=ink,width=3);d.polygon([(882,392),(944,391),(951,437),(910,474),(872,435)],fill='#ba916f');d.ellipse((844,288,866,344),fill='#cba783');d.ellipse((958,288,979,344),fill='#cba783');d.rounded_rectangle((857,231,967,409),radius=48,fill='#ddbb94',outline=ink,width=3);d.pieslice((851,195,972,315),180,360,fill=ink);d.rounded_rectangle((854,202,968,265),15,fill=ink);d.polygon([(852,233),(786,214),(800,235),(857,251),(966,252),(1024,227),(1037,207),(966,232)],fill=ink);d.line([(866,294),(879,291),(894,294)],fill=ink,width=4);d.line([(928,294),(941,291),(956,294)],fill=ink,width=4);d.arc((867,303,894,317),185,354,fill=ink,width=3);d.arc((928,303,954,317),185,354,fill=ink,width=3);d.line([(911,311),(906,339),(916,341)],fill='#a87b62',width=2);d.arc((889,367,937,398),27,154,fill='#795f4e',width=3);d.line([(786,503),(802,583),(792,640)],fill='#648177',width=3);d.line([(1082,506),(1053,582),(1069,637)],fill='#648177',width=3)
 d.rectangle((0,626,1280,720),fill='#203835');d.text((59,43),'北 宋 人 物 志     /     苏 轼 与 王 弗',font=font(23),fill=ink);d.line((60,88,1216,88),fill='#9d9f89');d.text((59,120),f'卷 {"一二三四五六七"[a]}   /   {scenes[a]}',font=font(32),fill='#8b4937');d.text((61,301),dates[a],font=font(28),fill=ink);im.save(f'assets/scene{a}.png')
clips=[];raw=[];offset=0
for i,p in enumerate(paras):
 parts=[]
 for q in re.findall(r'.+?[。；，、：！？][」》]?|.+$',p):
  if parts and len(parts[-1])+len(q)<=26 and parts[-1][-1] not in '。；':parts[-1]+=q
  else:parts.append(q)
 for j,q in enumerate(parts):
  path=Path(f'audio/{i+1:02}_{j+1:02}.wav'); s=com.Dispatch('SAPI.SpFileStream');s.Open(str(path.resolve()),3);v.AudioOutputStream=s;v.Rate=0 if i<13 else -1;v.Speak(q);s.Close()
  with wave.open(str(path)) as w: sr=w.getframerate(); assert w.getsampwidth()==2 and w.getnchannels()==1; arr=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
  nz=np.flatnonzero(abs(arr.astype(float))>64); assert len(nz);arr=arr[max(0,nz[0]-int(sr*.04)):min(len(arr),nz[-1]+int(sr*.12))];arr=np.pad(arr,(0,int(sr*(.22 if q[-1] in '。；」' else .06)))); clips.append((i,q,offset/sr,(offset+len(arr))/sr));raw.append(arr);offset+=len(arr)
A=np.concatenate(raw);wav='audio/narration.wav'
with wave.open(wav,'wb') as w:w.setparams((1,2,sr,0,'NONE',''));w.writeframes(A.tobytes())
Path('edit/timeline.json').write_text(json.dumps(clips,ensure_ascii=False,indent=2),'utf8');
def stamp(s):
 m=round(s*1000);return f'{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}'
Path('edit/旁白.srt').write_text('\n\n'.join(f'{k+1}\n{stamp(b)} --> {stamp(e)}\n{q}' for k,(i,q,b,e) in enumerate(clips)),'utf-8-sig');fps=15
proc=sp.Popen([ff,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(fps),'-i','pipe:0','-i',wav,'-c:v','libx264','-threads','5','-preset','ultrafast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','苏轼与王弗_插画口播.mp4'],stdin=sp.PIPE);n=0
for k,(i,q,b,e) in enumerate(clips):
 im=Image.open(f'assets/scene{acts[i]}.png');d=ImageDraw.Draw(im);d.text((54,183),words[i],font=font(93),fill='#253b36');d.text((640,671),q,font=font(min(39,1160//len(q))),anchor='mm',fill='#faf2de');note='民间传说｜唤鱼池故事并非苏轼亲笔《亡妻王氏墓志铭》记载。' if i<=2 else '词作意境｜梦中重逢并非真实发生的历史事件。' if i in (16,17,18) else ''
 if note:d.rounded_rectangle((50,553,50+len(note)*21+22,596),6,fill='#eee5d0');d.text((60,562),note,font=font(21),fill='#703d31')
 frames=[]
 for h in (1,3,6,10):
  f=im.copy();z=ImageDraw.Draw(f);z.ellipse((896,358,927,358+h),fill='#744941');frames.append(f.tobytes())
 while n<math.ceil(e*fps):
  seg=A[int(n*sr/fps):int((n+1)*sr/fps)].astype(float);level=np.sqrt(np.mean(seg**2)) if len(seg) else 0;proc.stdin.write(frames[int(np.searchsorted([130,850,3000],level))]);n+=1
proc.stdin.close();assert proc.wait()==0;print(len(A)/sr,'seconds')
