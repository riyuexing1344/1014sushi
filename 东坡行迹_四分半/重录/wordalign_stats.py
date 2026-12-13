# 对比两种切分末端的变速幅度：取下一块起音 vs 取本块末字收音
from pathlib import Path
import json, re, statistics
lines = Path('旁白.txt').read_text('utf-8-sig').splitlines()
PUNCT = set('，。？！；：、“”《》')
def norm(s): return s.replace('〇', '零')
def sec(t):
    h,m,r=t.split(':'); s,ms=r.split(','); return int(h)*3600+int(m)*60+int(s)+int(ms)/1000
orig=[]
for blk in re.split(r'\n\s*\n', Path('narration.srt').read_text('utf-8-sig').strip()):
    ls=blk.strip().splitlines(); a,b=ls[1].split(' --> '); orig.append((sec(a),sec(b),''.join(ls[2:])))
bounds,acc=[],0
for s in lines: acc+=len(s); bounds.append(acc)
groups,gi,used=[[] for _ in lines],0,0
for a,b,t in orig:
    while gi<20 and used>=bounds[gi]: gi+=1
    groups[gi].append((a,b,t)); used+=len(t)
res_next, res_end = [], []
for i in range(21):
    script=norm(lines[i].replace('一一〇一年','一一零一年'))
    ents=[json.loads(x) for x in Path(f'v3w/{i:02}.jsonl').read_text('utf8').splitlines()]
    speech=''.join(c for c in script if c not in PUNCT)
    assert ''.join(q['text'] for q in ents)==speech, i
    starts,ends=[],[]
    for q in ents:
        t0,dur,L=q['offset']/1e7,q['duration']/1e7,len(q['text'])
        for j in range(L): starts.append(t0+dur*j/L); ends.append(t0+dur*(j+1)/L)
    pos=0
    for a,b,t in groups[i]:
        cnt=sum(1 for c in norm(t) if c not in PUNCT); c0,c1=pos,pos+cnt; pos=c1
        s0=starts[c0]; win=b-a
        res_next.append(((starts[c1] if c1<len(starts) else ends[-1])-s0)/win)
        res_end.append((ends[c1-1]-s0)/win)
for name,rs in [('取下一块起音',res_next),('取本块末字收音',res_end)]:
    print(name,'块数',len(rs),'需加速',sum(1 for r in rs if r>1.001),'最大',round(max(rs),3),'中位',round(statistics.median(rs),3),'>1.2',sum(1 for r in rs if r>1.2),'>1.3',sum(1 for r in rs if r>1.3))
