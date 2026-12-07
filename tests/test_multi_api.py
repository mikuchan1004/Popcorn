import os,unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from main import app

class MultiTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'TMDB_READ_ACCESS_TOKEN':'mock','TMDB_API_KEY':'','OMDB_API_KEY':'mock-omdb'})
        self.env.start(); self.client=TestClient(app); self.client.__enter__()
        self.count=0
        async def omdb(path,*,params):
            self.count+=1
            self.assertEqual(params['i'],'tt0816692')
            return httpx.Response(200,json={'Response':'True','Type':'movie','imdbID':'tt0816692','Title':'Interstellar','Year':'2014','Runtime':'169 min','Plot':'Space exploration','Genre':'Sci-Fi','Director':'Christopher Nolan','Actors':'Matthew McConaughey','Writer':'Jonathan Nolan','Poster':'https://m.media-amazon.com/images/p.jpg','imdbRating':'8.7','Rated':'PG-13'})
        app.state.omdb_client.get=omdb
    def tearDown(self): self.client.__exit__(None,None,None); self.env.stop()
    def tmdb(self,body=None,status=200):
        async def get(path,*,params,headers): return httpx.Response(status,json=body or {})
        app.state.client.get=get
    def test_omdb_only(self):
        with patch.dict(os.environ,{'TMDB_READ_ACCESS_TOKEN':''}):
            self.assertTrue(self.client.get('/api/health').json()['credentials_configured'])
            r=self.client.get('/api/movies/157336'); self.assertEqual(r.status_code,200); d=r.json(); self.assertEqual(d['source'],'OMDb'); self.assertEqual(d['runtime_minutes'],169); self.assertEqual(d['field_sources']['poster_url'],'OMDb'); self.assertEqual(d['trailers'],[]); self.assertNotIn('imdbRating',d); self.assertNotIn('Rated',d)
    def test_missing_poster_cache(self):
        self.tmdb({'id':157336,'imdb_id':'tt0816692','title':'인터스텔라'})
        for _ in range(3):
            d=self.client.get('/api/movies/157336/artwork').json(); self.assertEqual(d['poster_source'],'OMDb')
        self.assertEqual(self.count,1)
    def test_tmdb_auth_failure(self):
        self.tmdb(status=401); d=self.client.get('/api/movies/157336/artwork').json(); self.assertEqual(d['source'],'OMDb'); self.assertIn('authentication',d['warnings'][0])
    def test_tmdb_poster_primary(self):
        self.tmdb({'id':157336,'poster_path':'/t.jpg'}); d=self.client.get('/api/movies/157336/artwork').json(); self.assertEqual(d['poster_source'],'TMDB'); self.assertEqual(self.count,0)
        d=self.client.get('/api/movies/157336/poster-fallback').json(); self.assertEqual(d['poster_source'],'OMDb'); self.assertEqual(self.count,1)
    def test_conflicting_id(self):
        self.tmdb({'id':157336,'imdb_id':'tt1234567'}); d=self.client.get('/api/movies/157336/artwork').json(); self.assertIsNone(d['poster_url']); self.assertEqual(self.count,0)
        d=self.client.get('/api/movies/157336/poster-fallback').json(); self.assertIsNone(d['poster_url']); self.assertEqual(self.count,0)
    def test_provider_check(self):
        self.tmdb(status=401); d=self.client.get('/api/providers/check').json()['providers']; self.assertEqual(d[0]['status'],'error'); self.assertEqual(d[1]['status'],'ok')
    def test_mixed_sources(self):
        self.tmdb({'id':157336,'title':'인터스텔라','overview':'한국어 줄거리'}); d=self.client.get('/api/movies/157336').json(); self.assertEqual(d['source'],'TMDB + OMDb'); self.assertEqual(d['overview'],'한국어 줄거리'); self.assertEqual(d['field_sources']['overview'],'TMDB'); self.assertEqual(d['field_sources']['cast'],'OMDb')
    def test_both_fail(self):
        self.tmdb(status=401)
        async def bad(*args,**kwargs): return httpx.Response(200,json={'Response':'False','Error':'Invalid API key!'})
        app.state.omdb_client.get=bad
        r=self.client.get('/api/movies/157336'); self.assertEqual(r.status_code,502); self.assertNotIn('mock-omdb',r.text)
    def test_invalid_poster(self):
        self.tmdb({'id':157336})
        async def bad(*args,**kwargs): return httpx.Response(200,json={'Response':'True','Type':'movie','imdbID':'tt0816692','Poster':'N/A'})
        app.state.omdb_client.get=bad
        self.assertIsNone(self.client.get('/api/movies/157336/artwork').json()['poster_url'])
    def test_unknown_no_guess(self):
        self.tmdb(status=401); self.assertEqual(self.client.get('/api/movies/999999').status_code,502); self.assertEqual(self.count,0)
