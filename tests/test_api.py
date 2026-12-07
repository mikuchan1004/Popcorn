import os
import unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from main import app

class APITests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'TMDB_READ_ACCESS_TOKEN':'fake-token', 'TMDB_API_KEY':''})
        self.env.start()
        self.client = TestClient(app)
        self.client.__enter__()
    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.env.stop()
    def mock(self, handler):
        async def get(path, *, params, headers):
            self.assertEqual(headers['Authorization'],'Bearer fake-token')
            return handler(path,params)
        app.state.client.get = get
    def test_health(self):
        self.assertTrue(self.client.get('/api/health').json()['credentials_configured'])
    def test_lookup(self):
        def handler(path,params):
            self.assertEqual(path,'/search/movie'); self.assertEqual(params['primary_release_year'],2014)
            return httpx.Response(200,json={'results':[{'id':157336,'title':'인터스텔라','poster_path':'/poster.jpg'}], 'total_results':1})
        self.mock(handler)
        data=self.client.get('/api/movies/lookup',params={'title':'Interstellar','year':2014}).json()
        self.assertTrue(data['requires_identity_verification']); self.assertEqual(data['candidates'][0]['tmdb_id'],157336)
    def test_details_fallback(self):
        def handler(path,params):
            self.assertEqual(path,'/movie/157336')
            if params['language']=='en-US':
                return httpx.Response(200,json={'overview':'English text','videos':{'results':[{'site':'YouTube','type':'Trailer','key':'abcdefghijk','official':True}]}})
            return httpx.Response(200,json={'id':157336,'title':'인터스텔라','images':{'posters':[{'file_path':'/p.jpg','iso_639_1':'en'}]},'credits':{'cast':[{'id':1,'name':'Actor'}],'crew':[{'id':2,'name':'Director','job':'Director'}]}})
        self.mock(handler)
        r=self.client.get('/api/movies/157336'); self.assertEqual(r.status_code,200)
        data=r.json(); self.assertEqual(data['overview_language'],'en-US'); self.assertEqual(data['directors'][0]['name'],'Director'); self.assertTrue(data['poster_url'].endswith('/p.jpg')); self.assertEqual(len(data['trailers']),1); self.assertNotIn('vote_average',data)
    def test_no_key(self):
        with patch.dict(os.environ,{'TMDB_READ_ACCESS_TOKEN':'','TMDB_API_KEY':''}):
            self.assertEqual(self.client.get('/api/movies/1').status_code,503)
    def test_rate_limit(self):
        self.mock(lambda p,q:httpx.Response(429,headers={'Retry-After':'3'}))
        r=self.client.get('/api/movies/1'); self.assertEqual(r.status_code,429); self.assertEqual(r.headers['Retry-After'],'3')
    def test_bad_id(self):
        self.assertEqual(self.client.get('/api/movies/0').status_code,422)
    def test_not_found(self):
        self.mock(lambda p,q:httpx.Response(404)); self.assertEqual(self.client.get('/api/movies/1').status_code,404)
if __name__=='__main__': unittest.main()
