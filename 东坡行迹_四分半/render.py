from PIL import Image,ImageDraw,ImageFont
import numpy as np, cv2, json,re,subprocess as sp,math,bisect
from pathlib import Path
F=r'D:\CJDUBS\0920videomaker\ffmpeg\bin\ffmpeg.exe'; rows=[l.split('｜') for l in Path('scenes.txt').read_text(encoding='utf-8-sig').splitlines()];tl=json.loads(Path('timeline.json').read_text('utf8')); rng=np.random.default_rng(18)
coords='眉山103.85,30.08 成都104.06,30.66 广元105.84,32.44 长安108.94,34.26 开封114.31,34.80 宜宾104.62,28.77 重庆106.55,29.56 三峡109.5,31.0 江陵112.19,30.35 襄阳112.15,32.04 凤翔107.40,34.52 扬州119.42,32.39 杭州120.16,30.25 密州119.41,36.0 徐州117.18,34.26 湖州120.09,30.89 黄州114.88,30.45 筠州115.38,28.42 庐山115.98,29.55 石钟山116.21,29.75 金陵118.8,32.06 常州119.97,31.81 登州120.75,37.81 颍州115.81,32.89 定州114.99,38.52 虔州114.94,25.83 大庾岭114.32,25.31 惠州114.42,23.11 藤州110.91,23.37 雷州110.09,20.91 徐闻110.17,20.32 海口110.32,20.04 儋州109.36,19.74 廉州109.20,21.66 金山119.42,32.22'.split();geo={};
def xy(x,y):return (round(445+(x-99)*30),round(65+(40-y)*25))
for c in coords:
 n,x,y=re.fullmatch(r'(\D+)([\d.]+),([\d.]+)',c).groups();geo[n]=xy(float(x),float(y))
fonts={};
def txt(d,p,s,size,col,kind='simkai',anchor=None):
 key=(kind,size);fonts.setdefault(key,None);fonts[key]=fonts[key] or ImageFont.truetype('C:/Windows/Fonts/'+kind+('.ttc' if kind in ['msyh','simsun'] else '.ttf'),size);d.text(p,s,font=fonts[key],fill=col,anchor=anchor)
ink='#273d38';red='#983e2d';mut='#6c7261';gold='#b39359';paper='#eee4c9'; base=Image.new('RGB',(1280,720),'#c1d2c5');d=ImageDraw.Draw(base)
for f in json.load(open('coast.json'))['features']:
 g=f['geometry'];pol=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']];
 for ring in pol:
  d.polygon([xy(*a[:2]) for a in ring[0]],fill=paper,outline='#849b88')
for f in json.load(open('waterways.json'))['features']:
 g=f['geometry'];lines=g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']];
 for line in lines:d.line([xy(*a[:2]) for a in line],fill='#8da99a',width=2)
for x in range(445,1280,150):d.line((x,0,x,615),fill='#cecbb4')
for y in range(65,600,125):d.line((427,y,1280,y),fill='#cecbb4')
d.rectangle((0,0,425,720),fill='#f1e8d2');d.line((425,0,425,615),fill=gold,width=2);d.rectangle((0,615,1280,720),fill=ink);base=Image.fromarray(np.uint8(np.clip(np.array(base).astype(float)+rng.normal(0,1.8,(720,1280,1)),0,255)));d=ImageDraw.Draw(base)
txt(d,(52,48),'宋 人 行 旅   /   卷 一',20,red);txt(d,(48,89),'东坡行迹',73,ink);txt(d,(56,188),'苏轼一生的地理年谱',23,mut);d.line((55,242,373,242),fill=gold);txt(d,(54,561),'北宋   /   1037 — 1101',19,mut);txt(d,(451,25),'舆 图   /   行旅示意',19,mut);txt(d,(1228,25),'北 ↑',18,ink,anchor='rt');txt(d,(1200,450),'东 海',23,'#758f85');txt(d,(820,585),'南 海',22,'#758f85');
sub=[]
for i,s,a,b in tl:
 chunks=re.findall(r'.{1,26}(?:[，。；：！？]|$)|.{1,26}',s); pos=0
 for c in chunks:
  sub.append((a+(b-a)*pos/len(s),a+(b-a)*(pos+len(c))/len(s),c));pos+=len(c)
def stamp(t):
 k=round(t*1000);return f'{k//3600000:02}:{k//60000%60:02}:{k//1000%60:02},{k%1000:03}'
Path('东坡行迹.srt').write_text('\n\n'.join(f'{j+1}\n{stamp(a/2)} --> {stamp(b/2)}\n{s}' for j,(a,b,s) in enumerate(sub)),encoding='utf-8-sig'); starts=[s[0] for s in sub];st=[next(a for j,s,a,b in tl if j==i) for i in range(len(rows))]+[540];st[0]=0
p=sp.Popen([F,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','20','-i','pipe:0','-i',r'..\东坡行迹_九分钟\mix.wav','-af','atempo=2,highpass=f=65,alimiter=limit=0.94,apad','-t','270','-c:v','libx264','-threads','6','-preset','ultrafast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','东坡行迹_双倍速.mp4'],stdin=sp.PIPE);prev='眉山';history=[];last=-2
for i,(year,city,path,title,words) in enumerate(rows):
 im=base.copy();d=ImageDraw.Draw(im);names=[prev]+path.split(',');points=[geo[n] for n in names];prev=names[-1];txt(d,(55,277),f'第 {i+1:02} 记    /    {year}',21,red);txt(d,(50,329),title,54,ink);txt(d,(55,420),city+'  ·  行旅录',26,mut);d.line((55,485,373,485),fill='#c9b990');d.line((55,485,55+318*(i+1)/len(rows),485),fill=red,width=3)
 for hist in history:d.line(hist,fill='#997752',width=2)
 history.append(points);seen=set();boxes=[]
 for n in list(dict.fromkeys([city]+names+['眉山','开封','黄州','杭州','惠州','儋州','定州'])):
  x,y=geo[n];d.ellipse((x-3,y-3,x+3,y+3),fill=red if n==city else mut)
  for dx,dy in [(8,-23),(8,2),(-46,-21),(-46,3),(0,-40)]:
   l=x+dx;h=y+dy;box=(l,h,l+len(n)*17+3,h+20)
   if all(box[2]<u or box[0]>w or box[3]<v or box[1]>z for u,v,w,z in boxes):txt(d,(l,h),n,17,ink);boxes.append(box);break
 arr=np.array(im);dist=np.r_[0,np.cumsum([math.dist(x,y) for x,y in zip(points,points[1:])])];last=-2; print(i,title,flush=True)
 for fr in range(math.ceil(st[i]*10),math.ceil(st[i+1]*10)):
  t=fr/10;j=bisect.bisect_right(starts,t)-1;j=j if j>=0 and t<sub[j][1] else -1
  if j!=last:
   layer=im.copy();dd=ImageDraw.Draw(layer);txt(dd,(640,666),sub[j][2] if j>=0 else ('从眉山到常州' if t<3 else ''),31,'#faf0d8',anchor='mm');arr=np.array(layer);last=j
  a=arr.copy();u=min(1,(t-st[i])/max(1,(st[i+1]-st[i])*.52));length=dist[-1]*u;k=min(len(points)-2,max(0,bisect.bisect_right(dist,length)-1));ratio=(length-dist[k])/max(1e-6,dist[k+1]-dist[k]);pt=tuple(round(x+(y-x)*ratio) for x,y in zip(points[k],points[k+1]));line=[np.int32(points[:k+1]+[pt])];cv2.polylines(a,line,False,(52,44,40),9,cv2.LINE_AA);cv2.polylines(a,line,False,(255,138,15),5,cv2.LINE_AA);cv2.circle(a,pt,8+int(2*math.sin(t*2)),(151,64,43),1,cv2.LINE_AA);cv2.circle(a,pt,7,(48,43,40),-1,cv2.LINE_AA);cv2.circle(a,pt,4,(255,230,85),-1,cv2.LINE_AA);cv2.line(a,(0,615),(round(1280*t/540),615),(184,147,88),3);p.stdin.write(a.tobytes())
p.stdin.close();assert p.wait()==0

