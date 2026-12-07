import os,unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from main import app

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'TMDB_READ_ACCESS_TOKEN':'mock','TMDB_API_KEY':'','OMDB_API_KEY':''});self.env.start()
        self.c=TestClient(app);self.c.__enter__()
    def tearDown(self):
        self.c.__exit__(None,None,None);self.env.stop()
    def test_primary_and_cache(self):
        calls=[]
        async def get(path,**kw):
            calls.append(path);return httpx.Response(200,json={'id':525,'profile_path':'/n.jpg'})
        app.state.client.get=get
        for _ in range(2): self.assertEqual(self.c.get('/api/people/525/profile').json()['profile_url'],'https://image.tmdb.org/t/p/w185/n.jpg')
        self.assertEqual(calls,['/person/525'])
    def test_tmdb_alternate(self):
        async def get(path,**kw): return httpx.Response(200,json={'id':525,'images':{'profiles':[{'file_path':'/alternate.jpg'}]}})
        app.state.client.get=get
        self.assertTrue(self.c.get('/api/people/525/profile').json()['profile_url'].endswith('alternate.jpg'))
    def test_commons_fallback(self):
        calls=[]
        async def wiki(url,**kw):
            calls.append(url)
            if 'wikidata' in url: return httpx.Response(200,request=httpx.Request('GET',url),json={'results':{'bindings':[{'person':{'value':'http://www.wikidata.org/entity/Q1'},'image':{'value':'http://commons.wikimedia.org/wiki/Special:FilePath/Nolan.jpg'}}]}})
            return httpx.Response(200,request=httpx.Request('GET',url),json={'query':{'pages':[{'imageinfo':[{'thumburl':'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a1/Nolan.jpg/240px-Nolan.jpg','descriptionurl':'https://commons.wikimedia.org/wiki/File:Nolan.jpg','extmetadata':{'LicenseShortName':{'value':'CC BY-SA 4.0'}}}]}]}})
        app.state.wiki_client.get=wiki
        d=self.c.get('/api/people/525/profile?fallback=true').json();self.assertEqual(d['source'],'Wikimedia Commons');self.assertEqual(d['license'],'CC BY-SA 4.0');self.assertEqual(len(calls),2)
    def test_ambiguous_wikidata(self):
        async def wiki(url,**kw): return httpx.Response(200,request=httpx.Request('GET',url),json={'results':{'bindings':[{'person':{'value':'Q1'}},{'person':{'value':'Q2'}}]}})
        app.state.wiki_client.get=wiki
        self.assertIsNone(self.c.get('/api/people/525/profile?fallback=true').json()['profile_url'])
    def test_assets(self):
        for i in range(20):
            r=self.c.get(f'/assets/genres/{i}.webp'); self.assertEqual(r.status_code,200);self.assertTrue(r.content.startswith(b'RIFF'))
