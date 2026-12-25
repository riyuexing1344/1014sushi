from pathlib import Path
import csv
from collections import defaultdict
import xml.etree.ElementTree as X

folder = Path(__file__).resolve().parents[1]
def read(kind):
    with next(folder.glob(f'*Gephi_{kind}.csv')).open(encoding='utf-8-sig', newline='') as f:
        lines = list(f)
    return list(csv.DictReader(lines[next(i for i,s in enumerate(lines) if s.startswith('Id,')):]))

people = {p['Id']:p for p in read('Nodes')}; edges = read('Edges'); by = defaultdict(list)
root = next(i for i,p in people.items() if p['Label']=='苏轼')
for e in edges:
    assert e['Source']==root and e['Target'] in people
    by[e['Target']].append(e)
assert set(by)==set(people)-{root}
sections = ['家族亲缘','师承与提携','朋友与乡里','文学与艺术','仕宦与政坛','宗教交游','其他关联']
colors = ['#984739','#95692c','#437262','#316b84','#536083','#766144','#686761']
def section(e):
    c=e['Relation_Code']; s=e['Label']
    if c.startswith('KIN_'):return 0
    if c in ('PATRON','LITERARY_MENTORSHIP') or any(k in s for k in ('荐引','赏识')):return 1
    if c in ('FRIEND','FELLOW_TOWNSMAN','HOST_GUEST') or '士大夫交游' in s:return 2
    if c=='LITERARY_FRIEND' or any(k in s for k in ('文人','文学','艺术','琴师','书艺')):return 3
    if c=='COLLEAGUE' or c.startswith('POLITICAL') or any(k in s for k in ('官场','政坛','同僚')):return 4
    if c=='RELIGIOUS_FRIEND':return 5
    return 6
def weight(e):return float(e['Weight'])
groups=defaultdict(list); scores={i:sum(map(weight,rs)) for i,rs in by.items()}
for i,rs in by.items():
    groups[section(max(rs,key=weight))].append(i)
for ids in groups.values():ids.sort(key=lambda i:(-scores[i],i))
def el(parent,tag,**kw):return X.SubElement(parent,tag,{k.replace('_','-'):str(v) for k,v in kw.items()})
svg=X.Element('svg',xmlns='http://www.w3.org/2000/svg'); bg=el(svg,'rect',width='100%',height='100%',fill='#faf7ef'); ink='#243d36'
def text(x,y,s,size,**kw):el(svg,'text',x=x,y=y,font_size=size,font_family='Microsoft YaHei, sans-serif',fill=kw.pop('fill',ink),**kw).text=s
def line(x,y,x2,y2,c):el(svg,'line',x1=x,y1=y,x2=x2,y2=y2,stroke=c,stroke_width=2)
g=X.Element('gexf',xmlns='http://gexf.net/1.3',version='1.3',attrib={'xmlns:viz':'http://gexf.net/1.3/viz'}); graph=el(g,'graph',defaultedgetype='undirected'); attrs=el(graph,'attributes',**{'class':'node'})
for k in ['角色','原始关系','原始边ID','权重合计']:el(attrs,'attribute',id=k,title=k,type='string')
ns=el(graph,'nodes'); es=el(graph,'edges')
def node(i,label,x,y,r,c,role,rs=()):
    n=el(ns,'node',id=i,label=label); av=el(n,'attvalues')
    for k,v in [('角色',role),('原始关系','；'.join(e['Label'] for e in rs)),('原始边ID',','.join(e['Id'] for e in rs)),('权重合计',str(scores.get(i,'')))]:
        if v:el(av,'attvalue',**{'for':k,'value':v})
    el(n,'viz:position',x=x,y=-y,z=0);el(n,'viz:size',value=r);el(n,'viz:color',**dict(zip('rgb',bytes.fromhex(c[1:]))))
def edge(s,t):el(es,'edge',id='to-'+t,source=s,target=t)
text(65,62,'东 坡 人 物 志     /     关 系 图 谱',18,fill='#826442');text(62,129,'苏轼人物关系树',54,font_weight='bold');text(65,179,f'{len(people)} 位人物  ·  {len(edges)} 条关系记录     |     人物圆点越大，与苏轼关系的累计权重越高。',22)
text(65,218,'每人只列一次：以权重最高的关系归组，同权取原表首条；姓名下列出全部关系。',19,fill='#62685f')
node(root,'苏轼',100,320,45,'#8f4334','根人物');el(svg,'circle',cx=100,cy=320,r=45,fill='#8f4334');text(100,330,'苏轼',30,fill='white',text_anchor='middle');prev=365;y=438
for j,title in enumerate(sections):
    ids=groups[j]; c=colors[j]
    if not ids:continue
    groupid='section-'+str(j);node(groupid,title,187,y,17,c,'关系分组（非人物）');edge(root,groupid)
    line(100,prev,100,y,c);line(100,y,175,y,c);prev=y
    el(svg,'rect',x=175,y=y-15,width=24,height=30,rx=4,fill=c);text(215,y+9,f'{j+1:02}   {title}',29,font_weight='bold');text(1490,y+8,f'{len(ids)} 人',20,text_anchor='end',fill=c)
    cols=min(3,len(ids)); first=y+82; bar=y+35;line(187,y+15,187,bar,c);line(187,bar,200+(cols-1)*430,bar,c)
    for col in range(cols):
        seq=ids[col::3];x=200+430*col;line(x,bar,x,first+(len(seq)-1)*84,c)
        for row,i in enumerate(seq):
            yy=first+84*row;xx=x+35;p=people[i];r=9*scores[i]**0.5;rs=by[i];node(i,p['Label'],xx,yy,r,c,'人物',rs);edge(groupid,i);line(x,yy,xx,yy,c);el(svg,'circle',cx=xx,cy=yy,r=r,fill=c);text(xx+28,yy+7,p['Label'],24,font_weight='bold');text(xx+28,yy+34,' · '.join(e['Label'] for e in rs),17,fill='#56645c')
    y=first+((len(ids)-1)//3)*84+104
svg.set('viewBox',f'0 0 1560 {y}');svg.set('width','1560');svg.set('height',str(y));assert len(es)==len(ns)-1
for tree,ext in [(svg,'svg'),(g,'gexf')]:
    path=folder/f'苏轼人物关系树状图.{ext}';X.ElementTree(tree).write(path,encoding='utf-8',xml_declaration=True);X.parse(path)
print(len(people),len(edges),len(groups),sorted(set(scores.values())))
