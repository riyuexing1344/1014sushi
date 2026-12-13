# 分析：原视频字幕节奏网格 与 云扬新录音句级时间戳能否逐句对齐
from pathlib import Path
import json, re

d = Path('.')
lines = Path('旁白.txt').read_text('utf-8-sig').splitlines()

def norm(s):
    return s.replace('〇', '零').replace('“', '').replace('”', '')

def stamp2sec(t):
    h, m, rest = t.split(':')
    s, ms = rest.split(',')
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

def parse_srt(p):
    txt = Path(p).read_text('utf-8-sig').strip()
    out = []
    for block in re.split(r'\n\s*\n', txt):
        ls = block.strip().splitlines()
        a, b = ls[1].split(' --> ')
        out.append((stamp2sec(a), stamp2sec(b), ''.join(ls[2:])))
    return out

orig = parse_srt('narration.srt')
print('原字幕块数', len(orig))
joined = ''.join(x[2] for x in orig)
script = ''.join(lines)
print('字幕文字合计', len(joined), '文稿合计', len(script), '规范化一致', norm(joined) == norm(script))

# 按字符累计把字幕块归属到 21 段
bounds, acc = [], 0
for s in lines:
    acc += len(s)
    bounds.append(acc)
groups, gi, used = [[] for _ in lines], 0, 0
for a, b, t in orig:
    while gi < 20 and used >= bounds[gi]:
        gi += 1
    groups[gi].append((a, b, t))
    used += len(t)
print('每段原字幕块数', [len(g) for g in groups])

CHUNK = re.compile(r'[^，。？！；：]{1,24}[，。？！；：]?')
for i in range(21):
    ents = [json.loads(x) for x in Path(f'v2/{i:02}.jsonl').read_text('utf8').splitlines()]
    newchunks = []
    for q in ents:
        ss = q['text']
        a0, b0 = q['offset'] / 1e7, (q['offset'] + q['duration']) / 1e7
        pos = 0
        for c in CHUNK.findall(ss):
            x = a0 + (b0 - a0) * pos / len(ss)
            pos += len(c)
            y = a0 + (b0 - a0) * pos / len(ss)
            newchunks.append((x, y, c))
    oc = groups[i]
    ok = len(newchunks) == len(oc) and all(norm(a[2]) == norm(b[2]) for a, b in zip(newchunks, oc))
    if not ok:
        print(f'{i:02} 块数 新{len(newchunks)} 原{len(oc)} 文本匹配={all(norm(a[2])==norm(b[2]) for a,b in zip(newchunks,oc))}')
        print('   新', [norm(x[2])[:8] for x in newchunks])
        print('   原', [norm(x[2])[:8] for x in oc])
print('检查完成')
