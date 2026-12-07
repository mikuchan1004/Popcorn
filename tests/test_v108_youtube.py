import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock
import httpx
from fastapi.testclient import TestClient
from main import app
from youtube_trailers import match

class YouTubeTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'YOUTUBE_API_KEY':'test-secret','TMDB_READ_ACCESS_TOKEN':'','TMDB_API_KEY':'','OMDB_API_KEY':''})
        self.env.start(); self.addCleanup(self.env.stop)
        self.c=TestClient(app);self.c.__enter__();self.addCleanup(self.c.__exit__,None,None,None)
        self.addCleanup(setattr,app.state,'kmrd_reader',None)
        self.record={'kmrd_movie_id':'m1','title':'테스트 영화','original_title':'Test Film','year':'2014','tmdb_id':123}
        app.state.kmrd_reader=SimpleNamespace(movie=lambda mid:self.record if mid=='m1' else None)
        self.calls=[]; self.search_results=['abcdefghijk'];self.videos=[self.video()]
        self.mock=AsyncMock(side_effect=self.respond);app.state.youtube_client.get=self.mock
    def video(self,vid='abcdefghijk',title='테스트 영화 (2014) 공식 예고편',**kwargs):
        return {'id':vid,'snippet':{'title':title,'description':'2014년 개봉'},'status':{'privacyStatus':'public','embeddable':True,'uploadStatus':'processed'},'contentDetails':{},**kwargs}
    async def respond(self,path,params):
        self.calls.append((path,params));self.assertEqual(params['key'],'test-secret')
        if path=='/search':return httpx.Response(200,json={'items':[{'id':{'videoId':v}} for v in self.search_results]})
        return httpx.Response(200,json={'items':self.videos})
    def get(self,**kwargs):return self.c.get('/api/catalog/movie',params={'movie_id':'m1',**kwargs})
    def test_fallback_and_cache(self):
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[]})):
            a=self.get().json();b=self.get().json()
        self.assertEqual(a['trailers'],b['trailers']);self.assertEqual(a['trailer_source'],'YouTube');self.assertEqual(a['trailers'][0]['youtube_id'],'abcdefghijk');self.assertEqual(len(self.calls),2);self.assertNotIn('test-secret',str(a));self.assertEqual(self.calls[0][1]['videoEmbeddable'],'true')
    def test_tmdb_first(self):
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'title':'테스트 영화','original_title':'Test Film','release_date':'2014-01-01','trailers':[{'youtube_id':'abcdefghijk','url':'https://www.youtube.com/watch?v=abcdefghijk','source':'TMDB','official':True,'type':'Trailer','language':'ko','title':'테스트 영화 공식 예고편'}]})):
            self.assertEqual(self.get().json()['trailer_source'],'TMDB')
        self.assertEqual([p for p,_ in self.calls],[])
    def test_missing_tmdb_mapping(self):
        self.record['tmdb_id']=None
        self.assertEqual(self.get().json()['trailer_source'],'YouTube')
    def test_invalid_catalog_and_non_detail(self):
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[]})):
            self.assertEqual(self.get(include_trailer='false').json()['trailers'],[])
            self.assertEqual(self.c.get('/api/catalog/movie?movie_id=missing').status_code,404)
        self.mock.assert_not_called()
    def test_no_key_unknown_year(self):
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[]})):
            with patch.dict(os.environ,{'YOUTUBE_API_KEY':''}):self.assertEqual(self.get().json()['trailers'],[])
            self.record['year']='-1';self.assertEqual(self.get().json()['trailers'],[])
        self.mock.assert_not_called()
    def test_rejected_candidates(self):
        self.search_results=['abcdefghijk','abcdefghijl','abcdefghijm','abcdefghijn','abcdefghijo']
        self.videos=[self.video(title='테스트 영화 (2014) 공식 예고편 리뷰'),self.video('abcdefghijl','테스트 영화 2 (2014) 공식 예고편'),self.video('abcdefghijm','테스트 영화 (2018) 공식 예고편'),self.video('abcdefghijn',status={'privacyStatus':'private','embeddable':True,'uploadStatus':'processed'}),self.video('abcdefghijo',contentDetails={'regionRestriction':{'blocked':['KR']}})]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[]})):self.assertEqual(self.get().json()['trailers'],[])
        self.assertEqual(len(self.calls),4)
    def test_english_second(self):
        async def respond(path,params):
            if path=='/search' and params['relevanceLanguage']=='ko':return httpx.Response(200,json={'items':[]})
            return await self.respond(path,params)
        self.videos=[self.video(title='Test Film - Official Trailer (2014)')];self.mock.side_effect=respond
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[]})):self.assertEqual(self.get().json()['trailers'][0]['title'],'Test Film - Official Trailer (2014)')
        self.assertEqual(self.mock.call_count,3)
    def test_quota_failure_safe(self):
        self.mock.side_effect=None;self.mock.return_value=httpx.Response(403,json={'error':{'message':'test-secret'}})
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[]})):
            for _ in range(2):
                r=self.get();self.assertEqual(r.status_code,200);self.assertEqual(r.json()['trailers'],[]);self.assertNotIn('test-secret',r.text)
        self.assertEqual(self.mock.call_count,1)
    def test_diagnostics(self):
        self.assertTrue(self.c.get('/api/health').json()['providers']['YouTube']['configured'])
        r=self.c.get('/api/providers/check');self.assertEqual(r.json()['providers'][-1]['status'],'ok');self.assertEqual(self.calls[0][0],'/videos')
