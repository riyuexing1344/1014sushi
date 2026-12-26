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
supp={}; existing={p['Label']:i for i,p in people.items()}
with (folder/'树状图人物补录.csv').open(encoding='utf-8-sig',newline='') as f:
    for row in csv.DictReader(f):
        name=row['人物']; key=row['标题编号']; i=existing.get(name,'title-'+key)
        assert i not in supp and row['分支'] in sections
        supp[i]=row
        if i not in people:
            people[i]={'Label':name,'Description':row['史料出处']}
            e=dict(Id='extra-'+key,Source=root,Target=i,Label=row['关系说明'],Weight=row['权重'],Relation_Code='SUPPLEMENT')
            edges.append(e); by[i].append(e)
groups=defaultdict(list); scores={i:sum(map(weight,rs)) for i,rs in by.items()}
for i,rs in by.items():
    groups[sections.index(supp[i]['分支']) if i in supp else section(max(rs,key=weight))].append(i)
for ids in groups.values():ids.sort(key=lambda i:(-scores[i],i))
family = {'苏洵':('父辈长辈','父亲'), '程夫人':('父辈长辈','母亲'), '苏涣':('父辈长辈','伯父'),
          '苏辙':('同辈 · 手足','弟弟'), '王弗':('同辈 · 妻妾','妻'), '王闰之':('同辈 · 妻妾','继妻'),
          '王朝云':('同辈 · 妻妾','侍妾'), '苏迈':('后辈 · 子女','长子'), '苏迨':('后辈 · 子女','次子'), '苏过':('后辈 · 子女','三子')}
rules = [[], [('师门传授','师友'),('知遇荐引','荐引|提携'),('政坛赏识与任用','政治保护|朝廷前辈')],
         [('同乡往来','同乡'),('患难与关怀','患难|馈赠|信任'),('雅集与文士','六客|文人|士大夫'),('地方友人','黄州|杭州|惠州'),('其他交友','')],
         [('苏门及后学','苏门|晚辈|儋州'),('书画与音乐','书画|书艺|琴师'),('诗词唱和','词友|诗酒|论诗|唱和|诗友'),('文坛与文史','')],
         [('政策分歧与对立','分歧|政敌|对立'),('元祐政坛','元祐'),('杭州任职','杭州'),('其他官场往来','')],
         [('僧侣交游','僧|诗僧'),('道士交游','道士')], [('史料提及','史料')]]
def subtype(j,i):
    if i in supp:return supp[i]['二级分类']
    if j==0:return family.get(people[i]['Label'],('其他亲属',''))[0]
    details=max(by[i],key=weight)['Label']+' '+people[i]['Description']
    return next((k for k,terms in rules[j] if any(t in details for t in terms.split('|'))),'其他往来')
columns={}
for j,ids in groups.items():
    bins=defaultdict(list)
    for i in ids:bins[subtype(j,i)].append(i)
    order=list(dict.fromkeys(v[0] for v in family.values())) if j==0 else [k for k,_ in rules[j]]
    if j==4:
        order=['历朝君臣','太后与朝政']+order
        for label in order[:2]:bins[label].sort(key=lambda i:supp[i]['标题编号'])
    if j==0:
        order=['父辈长辈','同辈 · 手足','同辈 · 妻妾','同辈 · 姻亲','后辈 · 子女','后辈 · 孙辈','后辈 · 曾孙']
        for seq in bins.values():seq.sort(key=lambda i:list(family).index(people[i]['Label']) if people[i]['Label'] in family else len(family))
    columns[j]=[(k,bins[k]) for k in dict.fromkeys(order+list(bins)) if k in bins]
pitch=376; width=215+pitch*max(map(len,columns.values()))
def el(parent,tag,**kw):return X.SubElement(parent,tag,{k.replace('_','-'):str(v) for k,v in kw.items()})
svg=X.Element('svg',xmlns='http://www.w3.org/2000/svg'); bg=el(svg,'rect',width='100%',height='100%',fill='#faf7ef'); ink='#243d36'
def text(x,y,s,size,**kw):el(svg,'text',x=x,y=y,font_size=size,font_family='Microsoft YaHei, sans-serif',fill=kw.pop('fill',ink),**kw).text=s
def line(x,y,x2,y2,c):el(svg,'line',x1=x,y1=y,x2=x2,y2=y2,stroke=c,stroke_width=2)
g=X.Element('gexf',xmlns='http://gexf.net/1.3',version='1.3',attrib={'xmlns:viz':'http://gexf.net/1.3/viz'}); graph=el(g,'graph',defaultedgetype='undirected'); attrs=el(graph,'attributes',**{'class':'node'})
for k in ['角色','原始关系','原始边ID','权重合计','关系说明','史料出处']:el(attrs,'attribute',id=k,title=k,type='string')
ns=el(graph,'nodes'); es=el(graph,'edges')
def node(i,label,x,y,r,c,role,rs=()):
    n=el(ns,'node',id=i,label=label); av=el(n,'attvalues')
    if i in supp:
        for k in ['关系说明','史料出处']:el(av,'attvalue',**{'for':k,'value':supp[i][k]})
    for k,v in [('角色',role),('原始关系','；'.join(e['Label'] for e in rs)),('原始边ID',','.join(e['Id'] for e in rs)),('权重合计',str(scores.get(i,'')))]:
        if v:el(av,'attvalue',**{'for':k,'value':v})
    el(n,'viz:position',x=x,y=-y,z=0);el(n,'viz:size',value=r);el(n,'viz:color',**dict(zip('rgb',bytes.fromhex(c[1:]))))
def edge(s,t):el(es,'edge',id='to-'+t,source=s,target=t)
text(65,62,'东 坡 人 物 志     /     关 系 图 谱',18,fill='#826442');text(62,129,'苏轼人物关系树',54,font_weight='bold');text(65,179,f'{len(people)} 位人物  ·  {len(edges)} 条关系记录     |     人物圆点越大，与苏轼关系的累计权重越高。',22)
text(65,218,'从上至下读关系分支，从左至右读各分支的分类列。每人只列一次；多重关系并列标注。',19,fill='#62685f')
node(root,'苏轼',100,320,45,'#8f4334','根人物');el(svg,'circle',cx=100,cy=320,r=45,fill='#8f4334');text(100,330,'苏轼',30,fill='white',text_anchor='middle');prev=365;y=438
for number,j in enumerate((0,1,2,4,3,5,6),start=1):
    title=sections[j]
    ids=groups[j]; c=colors[j]
    if not ids:continue
    groupid='section-'+str(j);node(groupid,title,187,y,17,c,'关系分组（非人物）');edge(root,groupid)
    line(100,prev,100,y,c);line(100,y,175,y,c);prev=y
    el(svg,'rect',x=175,y=y-15,width=24,height=30,rx=4,fill=c);text(215,y+9,f'{number:02}   {title}',29,font_weight='bold');text(width-55,y+8,f'{len(ids)} 人',20,text_anchor='end',fill=c)
    cols=columns[j]; first=y+135; bar=y+35;line(187,y+15,187,bar,c);line(187,bar,200+(len(cols)-1)*pitch,bar,c)
    for col,(label,seq) in enumerate(cols):
        x=200+pitch*col;line(x,bar,x,first+(len(seq)-1)*84,c);subid=f'{groupid}-{col}';node(subid,label,x,y+72,11,c,'二级分类（非人物）');edge(groupid,subid)
        el(svg,'rect',x=x-6,y=y+52,width=275,height=38,rx=7,fill='#eeeae0');text(x+10,y+79,label,22,font_weight='bold',fill=c);text(x+255,y+77,str(len(seq))+' 人',16,text_anchor='end',fill=c)
        for row,i in enumerate(seq):
            yy=first+84*row;xx=x+35;p=people[i];r=9*scores[i]**0.5;rs=by[i];node(i,p['Label'],xx,yy,r,c,'人物',rs);edge(subid,i);line(x,yy,xx,yy,c);dot=el(svg,'circle',cx=xx,cy=yy,r=r,fill=c)
            if i in supp:el(dot,'title').text=supp[i]['史料出处']
            caption=supp[i]['关系说明'] if i in supp else family[p['Label']][1] if j==0 and p['Label'] in family else ' · '.join(e['Label'] for e in rs)
            text(xx+28,yy+7,p['Label'],24,font_weight='bold');text(xx+28,yy+34,caption,17,fill='#56645c')
    y=first+(max(len(seq) for _,seq in cols)-1)*84+104
svg.set('viewBox',f'0 0 {width} {y}');svg.set('width',str(width));svg.set('height',str(y));assert len(es)==len(ns)-1
for tree,ext in [(svg,'svg'),(g,'gexf')]:
    path=folder/f'苏轼人物关系树状图.{ext}';X.ElementTree(tree).write(path,encoding='utf-8',xml_declaration=True);X.parse(path)
print(len(people),len(edges),len(groups),sorted(set(scores.values())))
