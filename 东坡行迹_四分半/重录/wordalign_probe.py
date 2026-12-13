# 校验词级时间戳与文稿逐字对应，并统计每块所需变速
from pathlib import Path
import json, re, statistics

lines = Path('旁白.txt').read_text('utf-8-sig').splitlines()
PUNCT = set('，。？！；：、“”')
def norm(s): return s.replace('〇', '零')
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

all_ratios = []
for i in range(21):
    script = norm(lines[i].replace('一一〇一年','一一零一年'))
    speech = ''.join(c for c in script if c not in PUNCT)
    ents = [json.loads(x) for x in Path(f'v3w/{i:02}.jsonl').read_text('utf8').splitlines()]
    joined = ''.join(q['text'] for q in ents)
    if joined != speech:
        print(f'{i:02} 词串不一致 | 词时间戳:{joined} | 文稿:{speech}')
        continue
    # 每个"发声字"的起止时间
    starts, ends = [], []
    for q in ents:
        t0, dur, L = q['offset']/1e7, q['duration']/1e7, len(q['text'])
        for j in range(L):
            starts.append(t0 + dur*j/L)
            ends.append(t0 + dur*(j+1)/L)
    # 每块字幕对应的发声字区间
    pos = 0
    for (a, b, t) in groups[i]:
        cnt = sum(1 for c in norm(t) if c not in PUNCT)
        c0, c1 = pos, pos + cnt
        pos = c1
        s0 = starts[c0] if c0 < len(starts) else ends[-1]
        s1 = starts[c1] if c1 < len(starts) else ends[-1]
        d, win = s1 - s0, b - a
        all_ratios.append((d/win, i, d, win))
    print(f'{i:02} 字数{len(speech)} 词条{len(ents)} 块{len(groups[i])} OK', flush=True)
rs = [x[0] for x in all_ratios]
print('块数', len(rs), '需加速', sum(1 for r in rs if r>1.001), '最大', round(max(rs),3), '中位', round(statistics.median(rs),3))
print('>1.2', sum(1 for r in rs if r>1.2), '>1.3', sum(1 for r in rs if r>1.3))
for x in sorted(all_ratios, key=lambda y:-y[0])[:6]:
    print('  段', x[1], '新', round(x[2],2), '原', round(x[3],2), '倍率', round(x[0],2))
