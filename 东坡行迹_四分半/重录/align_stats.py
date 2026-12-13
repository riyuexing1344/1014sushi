# 统计：云扬新录音逐块贴回原视频节奏所需的变速幅度
from pathlib import Path
import json, re, statistics

lines = Path('旁白.txt').read_text('utf-8-sig').splitlines()
def stamp2sec(t):
    h, m, rest = t.split(':'); s, ms = rest.split(',')
    return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000
def parse_srt(p):
    out = []
    for block in re.split(r'\n\s*\n', Path(p).read_text('utf-8-sig').strip()):
        ls = block.strip().splitlines(); a, b = ls[1].split(' --> ')
        out.append((stamp2sec(a), stamp2sec(b), ''.join(ls[2:])))
    return out
orig = parse_srt('narration.srt')
bounds, acc = [], 0
for s in lines: acc += len(s); bounds.append(acc)
groups, gi, used = [[] for _ in lines], 0, 0
for a, b, t in orig:
    while gi < 20 and used >= bounds[gi]: gi += 1
    groups[gi].append((a, b, t)); used += len(t)
CHUNK = re.compile(r'[^，。？！；：]{1,24}[，。？！；：]?')
ratios = []
for i in range(21):
    ents = [json.loads(x) for x in Path(f'v2/{i:02}.jsonl').read_text('utf8').splitlines()]
    nc = []
    for q in ents:
        ss = q['text']; a0, b0 = q['offset']/1e7, (q['offset']+q['duration'])/1e7
        pos = 0
        for c in CHUNK.findall(ss):
            x = a0 + (b0-a0)*pos/len(ss); pos += len(c); y = a0 + (b0-a0)*pos/len(ss)
            nc.append((x, y, c))
    for (x, y, _), (a, b, _) in zip(nc, groups[i]):
        ratios.append((y-x, b-a, (y-x)/(b-a), i))
rs = [r[2] for r in ratios]
print('块数', len(rs))
print('需加速(>1)的块数', sum(1 for r in rs if r > 1.001), ' 最大', round(max(rs), 3))
print('无需加速的块数', sum(1 for r in rs if r <= 1.001), ' 最小', round(min(rs), 3))
print('中位数', round(statistics.median(rs), 3), ' 均值', round(statistics.mean(rs), 3))
print('>1.2 的块数', sum(1 for r in rs if r > 1.2), ' >1.5', sum(1 for r in rs if r > 1.5))
for r in sorted(ratios, key=lambda x: -x[2])[:8]:
    print('  段', r[3], '新', round(r[0],2), '原', round(r[1],2), '倍率', round(r[2],2))
