import asyncio, ssl, importlib, urllib.request
urllib.request.getproxies = lambda: {'http': 'http://proxyca.huawei.com:8080', 'https': 'http://proxyca.huawei.com:8080'}
import edge_tts
m = importlib.import_module('edge_tts.communicate'); m.SSL_CTX = ssl.create_default_context()
PROXY = 'http://proxyca.huawei.com:8080'
TEXT = '再回京时，王安石正在变法。苏轼有不同的看法，请求外任。到了杭州，他第一次见到西湖烟雨里的模样。到了密州，中秋夜，他想起多年不见的弟弟。那句“但愿人长久，千里共婵娟”，原来是哥哥写给弟弟的。'

async def one(name, out, rate, pitch='+0Hz'):
    err = ''
    for t in range(3):
        try:
            await edge_tts.Communicate(TEXT, name, rate=rate, pitch=pitch, proxy=PROXY).save(out)
            print(name, rate, pitch, 'OK', flush=True); return
        except Exception as e:
            err = str(e)[:80]; await asyncio.sleep(2)
    print(name, 'FAIL', err, flush=True)

async def main():
    await asyncio.gather(*[
        one('zh-CN-YunyangNeural', '试音_云扬.mp3', '-6%'),
        one('zh-CN-YunjianNeural', '试音_云健.mp3', '-6%'),
        one('zh-CN-XiaoxiaoNeural', '试音_晓晓.mp3', '-6%'),
    ])

asyncio.run(main())
