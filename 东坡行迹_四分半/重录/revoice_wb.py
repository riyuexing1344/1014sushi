# 重新合成 21 段云扬旁白，输出词级(WordBoundary)时间戳，用于逐字切分
import asyncio, ssl, importlib, urllib.request
from pathlib import Path
urllib.request.getproxies = lambda: {'http': 'http://proxyca.huawei.com:8080', 'https': 'http://proxyca.huawei.com:8080'}
import edge_tts
m = importlib.import_module('edge_tts.communicate'); m.SSL_CTX = ssl.create_default_context()
PROXY = 'http://proxyca.huawei.com:8080'
VOICE = 'zh-CN-YunyangNeural'
OUT = Path('v3w'); OUT.mkdir(exist_ok=True)
SLOW8 = {2, 5, 9, 16, 17, 20}
SLOW7 = {7, 11, 18, 19}
def rate_of(i):
    if i in SLOW8: return '-8%'
    if i in SLOW7: return '-7%'
    return '-6%'
lines = Path('旁白.txt').read_text('utf-8-sig').splitlines()
assert len(lines) == 21
sem = asyncio.Semaphore(3)

async def one(i, s):
    out, meta = OUT / f'{i:02}.mp3', OUT / f'{i:02}.jsonl'
    if out.exists() and meta.exists() and out.stat().st_size > 1000:
        print(i, 'skip', flush=True); return
    async with sem:
        err = ''
        for trial in range(4):
            try:
                await edge_tts.Communicate(s.replace('一一〇一年','一一零一年'), VOICE,
                    rate=rate_of(i), boundary='WordBoundary', proxy=PROXY).save(str(out), str(meta))
                print(i, 'OK', rate_of(i), flush=True); return
            except Exception as e:
                err = str(e)[:100]; await asyncio.sleep(2 + trial)
        print(i, 'FAIL', err, flush=True)

async def main():
    await asyncio.gather(*(one(i, s) for i, s in enumerate(lines)))
asyncio.run(main())
print('done', flush=True)
