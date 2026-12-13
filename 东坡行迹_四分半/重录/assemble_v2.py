# 把 v2 新旁白按原时间轴对齐，混入同款古琴配乐，烧录字幕输出新视频
from pathlib import Path
import wave, json, subprocess as sp, numpy as np, re

F = r'D:/CJDUBS/0920videomaker/ffmpeg/bin/ffmpeg.exe'
R = 24000
lines = Path('旁白.txt').read_text('utf-8-sig').splitlines()
old = json.loads(Path('../timeline.json').read_text('utf8'))
st = [0] + [next(a / 2 for j, _, a, b in old if j == i) for i in range(1, 21)] + [270]
mix = np.zeros(270 * R)
subs = []

def stamp(t):
    k = round(t * 1000)
    return f'{k//3600000:02}:{k//60000%60:02}:{k//1000%60:02},{k%1000:03}'

for i, s in enumerate(lines):
    f = f'v2/{i:02}.mp3'
    cmd = [F, '-v', 'error', '-i', f]
    fmt = ['-f', 's16le', '-ar', str(R), '-ac', '1', 'pipe:1']
    pcm = lambda arg: np.frombuffer(sp.check_output(cmd + arg + fmt), '<i2')
    a = pcm([])
    dur = len(a) / R
    window = st[i + 1] - st[i]
    speed = max(1, dur / (window - .5))
    a = pcm(['-af', f'atempo={speed}']) if speed > 1 else a
    start = st[i] + min(1.0, max(.1, (window - len(a) / R) * .33))
    k = round(start * R)
    mix[k:k + len(a)] = a
    for l in Path(f'v2/{i:02}.jsonl').read_text('utf8').splitlines():
        q = json.loads(l)
        ss = q['text'].replace('一一零一年', '一一〇一年')
        a0 = start + q['offset'] / 1e7 / speed
        b0 = min(start + (q['offset'] + q['duration']) / 1e7 / speed, st[i + 1])
        chunks = re.findall(r'[^，。？！；：]{1,24}[，。？！；：]?', ss)
        pos = 0
        for c in chunks:
            x = a0 + (b0 - a0) * pos / len(ss); pos += len(c); y = a0 + (b0 - a0) * pos / len(ss)
            subs.append((x, y, c))
    print(i, round(speed, 2), flush=True)

for j in range(len(subs) - 1):
    a, b, s = subs[j]
    subs[j] = (a, min(b, subs[j + 1][0]), s)

Path('narration_v2.srt').write_text(
    '\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{s}' for i, (a, b, s) in enumerate(subs)),
    encoding='utf-8-sig')

def save(f):
    with wave.open(f, 'wb') as w:
        w.setparams((1, 2, R, 0, 'NONE', ''))
        w.writeframes(np.clip(mix, -32766, 32766).astype('<i2').tobytes())

save('独立旁白_v2.wav')
for j, start in enumerate(np.arange(.25, 267, 2.1)):
    freq = [196, 261.63, 293.66, 392, 329.63, 261.63, 220, 293.66][j % 8]
    t = np.arange(3 * R) / R
    note = sum(np.sin(2 * np.pi * freq * h * t) * np.exp(-t * (1.4 + h * .22)) / h ** 1.6 for h in range(1, 5)) * np.minimum(1, t * 36) * 330
    k = int(start * R)
    mix[k:k + len(t)] += note
save('配乐混音_v2.wav')

sp.run([F, '-v', 'error', '-y',
        '-i', '../东坡行迹_四分半.mp4', '-i', '配乐混音_v2.wav',
        '-map', '0:v:0', '-map', '1:a:0',
        '-vf', "drawbox=x=0:y=619:w=iw:h=101:color=0x273d38:t=fill,subtitles=narration_v2.srt:force_style='Fontname=Microsoft YaHei,Fontsize=16,PrimaryColour=&H00D8F0FA,Outline=0,Shadow=0,Alignment=2,MarginV=13'",
        '-af', 'loudnorm=I=-20.6:LRA=4.3:TP=-1.5,aresample=48000',
        '-c:v', 'libx264', '-threads', '6', '-preset', 'veryfast', '-crf', '18',
        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart',
        '东坡行迹_重录版v2_云扬.mp4'], check=True)
print('mux done', flush=True)
