# 以 东坡行迹_重录版.mp4 为底，只把旁白换成云扬音，并逐块贴合原视频字幕节奏
# 画面（含烧录字幕）与配乐完全不变，旁白文字与每句起止时间不变
from pathlib import Path
import json, re, subprocess as sp, wave, numpy as np

F = r'D:/CJDUBS/0920videomaker/ffmpeg/bin/ffmpeg.exe'
R = 24000
N = 270 * R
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

def load_wav(p):
    with wave.open(p, 'rb') as w:
        assert w.getframerate() == R and w.getnchannels() == 1 and w.getsampwidth() == 2
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float64)

def save_wav(p, a):
    with wave.open(p, 'wb') as w:
        w.setparams((1, 2, R, 0, 'NONE', ''))
        w.writeframes(np.clip(a, -32766, 32766).astype('<i2').tobytes())

# 原视频字幕节奏网格
orig = parse_srt('narration.srt')
bounds, acc = [], 0
for s in lines: acc += len(s); bounds.append(acc)
groups, gi, used = [[] for _ in lines], 0, 0
for a, b, t in orig:
    while gi < 20 and used >= bounds[gi]: gi += 1
    groups[gi].append((a, b, t)); used += len(t)
assert sum(len(g) for g in groups) == len(orig) == 130

CHUNK = re.compile(r'[^，。？！；：]{1,24}[，。？！；：]?')
narration = np.zeros(N)
speeds = []
for i in range(21):
    ents = [json.loads(x) for x in Path(f'v2/{i:02}.jsonl').read_text('utf8').splitlines()]
    nc = []
    for q in ents:
        ss = q['text']; a0, b0 = q['offset']/1e7, (q['offset']+q['duration'])/1e7
        pos = 0
        for c in CHUNK.findall(ss):
            x = a0 + (b0-a0)*pos/len(ss); pos += len(c); y = a0 + (b0-a0)*pos/len(ss)
            nc.append((x, y))
    assert len(nc) == len(groups[i]), (i, len(nc), len(groups[i]))
    for (x, y), (a, b, _) in zip(nc, groups[i]):
        d, win = y - x, b - a
        ratio = d / win
        af = f'atrim=start={x:.4f}:end={y:.4f},asetpts=PTS-STARTPTS'
        if ratio > 1.001:
            af += f',atempo={min(ratio, 2.0):.5f}'
            speeds.append(ratio)
        cmd = [F, '-v', 'error', '-i', f'v2/{i:02}.mp3', '-af', af,
               '-f', 's16le', '-ar', str(R), '-ac', '1', 'pipe:1']
        pcm = np.frombuffer(sp.check_output(cmd), '<i2').astype(np.float64)
        # 裁掉合成时句首的微小静音，使起音严格落在字幕窗口起点
        lim = min(int(0.12 * R), len(pcm))
        loud = np.flatnonzero(np.abs(pcm[:lim]) > 60)
        if len(loud):
            pcm = pcm[loud[0]:]
        k = round(a * R)
        end = min(k + len(pcm), round(b * R), N)
        narration[k:end] = pcm[:end - k]
    print(f'段 {i:02} 完成', flush=True)

# 原配乐 = 配乐混音.wav - 独立旁白.wav，逐样本相减，保持完全一致
notes = load_wav('配乐混音.wav') - load_wav('独立旁白.wav')
save_wav('独立旁白_v3.wav', narration)
mix = notes + narration
save_wav('配乐混音_v3.wav', mix)

print('需加速块数', len(speeds), '最大倍率', round(max(speeds), 3) if speeds else 1.0, flush=True)

sp.run([F, '-v', 'error', '-y',
        '-i', '东坡行迹_重录版.mp4', '-i', '配乐混音_v3.wav',
        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
        '-af', 'loudnorm=I=-20.6:LRA=4.3:TP=-1.5,aresample=48000',
        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart',
        '东坡行迹_重录版v3_云扬贴原节奏.mp4'], check=True)
print('mux done', flush=True)
