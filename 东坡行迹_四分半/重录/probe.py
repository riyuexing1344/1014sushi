import asyncio,os,ssl,importlib,edge_tts
m=importlib.import_module('edge_tts.communicate');m.SSL_CTX=ssl.create_default_context()
asyncio.run(edge_tts.Communicate('在眉山读书的时候。','zh-CN-YunxiNeural',proxy=os.environ['HTTPS_PROXY']).save('probe.mp3'))
