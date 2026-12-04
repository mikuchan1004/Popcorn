from unittest.mock import AsyncMock, patch
import unittest
import test_v108_youtube as fixtures

class TrailerAlternativesTests(unittest.TestCase):
    setUp=fixtures.YouTubeTests.setUp
    video=fixtures.YouTubeTests.video
    respond=fixtures.YouTubeTests.respond
    def alternate(self, failed='', mid='m1'):
        return self.c.get('/api/catalog/trailers',params={'movie_id':mid,'failed':failed})
    def test_remaining_tmdb_first(self):
        candidates=[{'youtube_id':vid,'source':'TMDB','official':True,'type':'Trailer','language':'ko','title':'테스트 영화 (2014) 공식 예고편'} for vid in ('abcdefghijk','abcdefghijl')]
        self.videos=[self.video('abcdefghijl')]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':candidates})):
            r=self.alternate('abcdefghijk')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()['trailers'],candidates[1:]); self.assertEqual([p for p,_ in self.calls],[])
    def test_exhausted_tmdb_uses_youtube(self):
        self.search_results=['abcdefghijl'];self.videos=[self.video('abcdefghijl')]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[{'youtube_id':'abcdefghijk','source':'TMDB'}]})):
            r=self.alternate('abcdefghijk');again=self.alternate('abcdefghijk,abcdefghijl')
        self.assertEqual(r.json()['trailers'][0]['youtube_id'],'abcdefghijl');self.assertEqual(again.json()['trailers'],[]);self.assertEqual(len(self.calls),4)  # Korean cache exhausted, then English query
    def test_invalid_id_and_film(self):
        self.assertEqual(self.alternate('bad').status_code,422)
        self.assertEqual(self.alternate(mid='missing').status_code,404);self.mock.assert_not_called()
    def test_quota_status(self):
        import httpx
        self.mock.side_effect=None;self.mock.return_value=httpx.Response(403,json={})
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[]})):
            r=self.alternate()
        self.assertEqual(r.json()['status'],'unavailable');self.assertEqual(r.json()['trailers'],[])
