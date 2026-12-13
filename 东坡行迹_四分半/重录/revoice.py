# 用云扬(Yunyang)重录全部 21 段旁白，按情绪微调语速，保留句级时间戳
import asyncio, ssl, importlib, urllib.request, os
from pathlib import Path

urllib.request.getproxies = lambda: {'http': 'http://proxyca.huawei.com:8080', 'https': 'http://proxyca.huawei.com:8080'}
import edge_tts
m = importlib.import_module('edge_tts.communicate'); m.SSL_CTX = ssl.create_default_context()

PROXY = 'http://proxyca.huawei.com:8080'
VOICE = 'zh-CN-YunyangNeural'
OUT = Path('v2'); OUT.mkdir(exist_ok=True)

# 每段语速：默认 -6%；悲痛沉重的段落放慢到 -8%；抒情段落 -7%
SLOW8 = {2, 5, 9, 16, 17, 20}
SLOW7 = {7, 11, 18, 19}
def rate_of(i):
    if i in SLOW8: return '-8%'
    if i in SLOW7: return '-7%'
    return '-6%'

lines = Path('旁白.txt').read_text('utf-8-sig').splitlines()
assert len(lines) == 21, len(lines)
sem = asyncio.Semaphore(3)

async def one(i, s):
    out = OUT / f'{i:02}.mp3'
    meta = OUT / f'{i:02}.jsonl'
    if out.exists() and meta.exists() and out.stat().st_size > 1000:
        print(i, 'skip', flush=True); return
    async with sem:
        err = ''
        for trial in range(4):
            try:
                await edge_tts.Communicate(
                    s.replace('一一〇一年', '一一零一年'), VOICE,
                    rate=rate_of(i), boundary='SentenceBoundary', proxy=PROXY
                ).save(str(out), str(meta))
                print(i, 'OK', rate_of(i), flush=True); return
            except Exception as e:
                err = str(e)[:100]
                await asyncio.sleep(2 + trial)
        print(i, 'FAIL', err, flush=True)

async def main():
    await asyncio.gather(*(one(i, s) for i, s in enumerate(lines)))

asyncio.run(main())
print('done', flush=True)
