from pathlib import Path
from collections import defaultdict
import csv, math, xml.etree.ElementTree as E

root = Path(__file__).resolve().parents[1]
stem = root / '苏轼人物关系网络图'
with next(root.glob('*Gephi_Nodes.csv')).open(encoding='utf-8-sig') as f:
    nodes = list(csv.reader(f))[3:]
with next(root.glob('*Gephi_Edges.csv')).open(encoding='utf-8-sig', newline='') as f:
    edges = list(csv.reader(f))[3:]
ids = {v[0] for v in nodes}
assert len(ids) == len(nodes) and all(v[1] in ids and v[2] in ids for v in edges)
rel = defaultdict(list)
for v in edges:
    rel[v[2]].append(v[3])
svg = E.Element('svg', xmlns='http://www.w3.org/2000/svg', viewBox='0 0 3200 3350', width='3200', height='3350')
def elem(parent, tag, **kw):
    return E.SubElement(parent, tag, {k.replace('_','-'):str(v) for k,v in kw.items()})
def text(x,y,s,size,**kw):
    elem(svg,'text',x=x,y=y,font_family='Microsoft YaHei, sans-serif',font_size=size,**kw).text=s
elem(svg,'rect',width=3200,height=3350,fill='#faf7ed')
text(100,125,'苏轼人物关系网络图',75,fill='#293f3b'); text(105,195,f'东坡人物志   /   {len(nodes)} 位人物 · {len(edges)} 条关系记录',32,fill='#805644')
g=E.Element('gexf',xmlns='http://gexf.net/1.3',version='1.3',attrib={'xmlns:viz':'http://gexf.net/1.3/viz'})
graph=elem(g,'graph',mode='static',defaultedgetype='undirected'); attrs=E.SubElement(graph,'attributes',{'class':'node'})
for k in ['Category','Description']: elem(attrs,'attribute',id=k,title=k,type='string')
ns=elem(graph,'nodes'); es=elem(graph,'edges'); cx,cy=1600,1700
palette=['#a3493e','#446789','#33796d','#966f37','#775b80']; keys=['亲属|家族','政坛|同僚|仕宦','文|艺','宗教']; names=['亲属与家族','仕宦与政坛','文艺交往','宗教交往','其他交游']
def group(s):return next((i for i,row in enumerate(keys) if any(k in s for k in row.split('|'))),4)
ordered=[nodes[0]]+sorted(nodes[1:],key=lambda v:(group(v[2]),v[0]))
for j,(id,name,cat,desc,size) in enumerate(ordered):
    a=-90+(j-.5)*360/(len(nodes)-1); x=1080*math.cos(math.radians(a)) if j else 0; y=1080*math.sin(math.radians(a)) if j else 0; c=palette[group(cat)] if j else '#9b4135'
    node=elem(ns,'node',id=id,label=name); av=elem(node,'attvalues')
    for k,v in [('Category',cat),('Description',desc)]: E.SubElement(av,'attvalue',{'for':k,'value':v})
    elem(node,'viz:position',x=x,y=-y,z=0); elem(node,'viz:size',value=15 if j else 65);elem(node,'viz:color',**dict(zip('rgb',[int(c[i:i+2],16) for i in [1,3,5]])))
    if not j:continue
    elem(svg,'line',x1=cx,y1=cy,x2=cx+x,y2=cy+y,stroke=c,stroke_opacity=.48,stroke_width=2);elem(svg,'circle',cx=cx+x,cy=cy+y,r=9,fill=c)
    text(15 if x>=0 else -15,8,name+' · '+'／'.join(rel[id]),23,text_anchor='start' if x>=0 else 'end',transform=f'translate({cx+x} {cy+y}) rotate({a if x>=0 else a+180})',fill='#283c39')
edge_attrs=E.Element('attributes',{'class':'edge'}); graph.insert(1,edge_attrs)
for k in ['Relation_Code','Start_Date','End_Date']:elem(edge_attrs,'attribute',id=k,title=k,type='string')
for id,s,t,l,ty,w,code,b,end in edges:
    edge=elem(es,'edge',id=id,source=s,target=t,label=l,type=ty.lower(),weight=w,kind=code)
    av=elem(edge,'attvalues')
    for k,v in zip(['Relation_Code','Start_Date','End_Date'],[code,b,end]):
        if v:E.SubElement(av,'attvalue',{'for':k,'value':v})
elem(svg,'circle',cx=cx,cy=cy,r=86,fill='#9b4135'); text(cx,cy+20,'苏轼',56,text_anchor='middle',fill='white')
for i,c in enumerate(palette):
    x=110+610*i;elem(svg,'circle',cx=x,cy=3170,r=13,fill=c);text(x+28,3180,names[i],34,fill='#293f3b')
text(100,3270,'每条辐线连接一位人物；多种关系并列标注。颜色按人物类别归组，不表示亲疏。',30,fill='#586964')
for tree,ext in [(svg,'.svg'),(g,'.gexf')]:E.ElementTree(tree).write(stem.with_suffix(ext),encoding='utf-8',xml_declaration=True)
