import asyncio,os,ssl,importlib,edge_tts,json
from pathlib import Path
m=importlib.import_module('edge_tts.communicate');m.SSL_CTX=ssl.create_default_context(); lines=Path('旁白.txt').read_text('utf-8-sig').splitlines();sem=asyncio.Semaphore(3)
async def one(i,s):
 async with sem:
  for trial in range(3):
   try:
    await edge_tts.Communicate(s.replace('一一〇一年','一一零一年'),'zh-CN-YunxiNeural',rate='-5%',pitch='-2Hz',boundary='SentenceBoundary',proxy=os.environ['HTTPS_PROXY']).save(f'x{i:02}.mp3',f'x{i:02}.jsonl');return
   except Exception:
    if trial==2:raise
    await asyncio.sleep(2)
async def main():await asyncio.gather(*(one(i,s) for i,s in enumerate(lines) if i==15))
asyncio.run(main())

