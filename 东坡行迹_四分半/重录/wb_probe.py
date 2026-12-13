# 试一段 WordBoundary，查看词级时间戳粒度
import asyncio, ssl, importlib, urllib.request
urllib.request.getproxies = lambda: {'http': 'http://proxyca.huawei.com:8080', 'https': 'http://proxyca.huawei.com:8080'}
import edge_tts
m = importlib.import_module('edge_tts.communicate'); m.SSL_CTX = ssl.create_default_context()
PROXY = 'http://proxyca.huawei.com:8080'
from pathlib import Path
s = Path('旁白.txt').read_text('utf-8-sig').splitlines()[0]
asyncio.run(edge_tts.Communicate(s.replace('一一〇一年','一一零一年'), 'zh-CN-YunyangNeural',
    rate='-6%', boundary='WordBoundary', proxy=PROXY).save('wb_probe.mp3','wb_probe.jsonl'))
import json
ents = [json.loads(x) for x in Path('wb_probe.jsonl').read_text('utf8').splitlines()]
print('条目数', len(ents))
for q in ents:
    print(round(q['offset']/1e7,3), round(q['duration']/1e7,3), repr(q['text']))
print('拼接:', ''.join(q['text'] for q in ents))
print('原文:', s.replace('一一〇一年','一一零一年'))
