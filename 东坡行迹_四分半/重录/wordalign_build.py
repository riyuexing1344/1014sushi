# 逐字对齐版：每块字幕窗口里放的正是那块文字对应的云扬录音
# 用 WordBoundary 词级时间戳 + 实测 MP3 引导静音偏移做样本级切分，起音落在字幕起点
# 画面与配乐完全沿用 东坡行迹_重录版.mp4
from pathlib import Path
import json, re, subprocess as sp, wave, numpy as np

F = r'D:/CJDUBS/0920videomaker/ffmpeg/bin/ffmpeg.exe'
R, N = 24000, 270 * 24000
lines = Path('旁白.txt').read_text('utf-8-sig').splitlines()
PUNCT = set('，。？！；：、“”《》')
def norm(s): return s.replace('〇', '零')
def sec(t):
    h, m, r = t.split(':'); s, ms = r.split(',')
    return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000

orig = []
for blk in re.split(r'\n\s*\n', Path('narration.srt').read_text('utf-8-sig').strip()):
    ls = blk.strip().splitlines(); a, b = ls[1].split(' --> ')
    orig.append((sec(a), sec(b), ''.join(ls[2:])))
bounds, acc = [], 0
for s in lines: acc += len(s); bounds.append(acc)
groups, gi, used = [[] for _ in lines], 0, 0
for a, b, t in orig:
    while gi < 20 and used >= bounds[gi]: gi += 1
    groups[gi].append((a, b, t)); used += len(t)
assert len(orig) == 130 and sum(len(g) for g in groups) == 130

def load_wav(p):
    with wave.open(p, 'rb') as w:
        assert w.getframerate() == R and w.getnchannels() == 1 and w.getsampwidth() == 2
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float64)
def save_wav(p, a):
    with wave.open(p, 'wb') as w:
        w.setparams((1, 2, R, 0, 'NONE', ''))
        w.writeframes(np.clip(a, -32766, 32766).astype('<i2').tobytes())
def fade(a, n=48):   # 2ms 淡入淡出，避免切点爆音
    a = a.copy()
    k = min(n, len(a)//4)
    if k > 0:
        a[:k] *= np.linspace(0, 1, k)
        a[-k:] *= np.linspace(1, 0, k)
    return a

narration = np.zeros(N)
placed = 0
for i in range(21):
    script = norm(lines[i].replace('一一〇一年', '一一零一年'))
    ents = [json.loads(x) for x in Path(f'v3w/{i:02}.jsonl').read_text('utf8').splitlines()]
    speech = ''.join(c for c in script if c not in PUNCT)
    assert ''.join(q['text'] for q in ents) == speech, i
    pcm = np.frombuffer(sp.check_output(
        [F, '-v', 'error', '-i', f'v3w/{i:02}.mp3', '-f', 's16le', '-ar', str(R), '-ac', '1', 'pipe:1']),
        '<i2').astype(np.float64)
    # 实测：解码后声音起点与 jsonl 时间轴的差值（每个文件略有不同）
    loud = np.flatnonzero(np.abs(pcm) > 100)
    delta = loud[0] / R - ents[0]['offset'] / 1e7
    starts, ends = [], []
    for q in ents:
        t0, dur, L = q['offset']/1e7, q['duration']/1e7, len(q['text'])
        for j in range(L):
            starts.append(t0 + dur*j/L); ends.append(t0 + dur*(j+1)/L)
    pos = 0
    for a, b, t in groups[i]:
        cnt = sum(1 for c in norm(t) if c not in PUNCT)
        c0, c1 = pos, pos + cnt; pos = c1
        s0, s1 = starts[c0] + delta, ends[c1-1] + delta   # 首字起音 -> 末字收音
        assert s1 - s0 <= b - a + 0.02, (i, s1-s0, b-a)
        x0, x1 = round(s0*R), min(round(s1*R), len(pcm))
        clip = fade(pcm[x0:x1])
        k = round(a*R)
        end = min(k + len(clip), round(b*R), N)
        narration[k:end] = clip[:end-k]
        placed += 1
    print(f'段 {i:02} 完成  偏移 {delta:.3f}s', flush=True)
print('已放置字幕块', placed, flush=True)

notes = load_wav('配乐混音.wav') - load_wav('独立旁白.wav')
save_wav('独立旁白_v4.wav', narration)
save_wav('配乐混音_v4.wav', notes + narration)

sp.run([F, '-v', 'error', '-y',
        '-i', '东坡行迹_重录版.mp4', '-i', '配乐混音_v4.wav',
        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
        '-af', 'loudnorm=I=-20.6:LRA=4.3:TP=-1.5,aresample=48000',
        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart',
        '东坡行迹_重录版v4_云扬逐字对齐.mp4'], check=True)
print('mux done', flush=True)
