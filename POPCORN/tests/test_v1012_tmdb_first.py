import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
import test_v108_youtube as fixtures

class TMDBFirstTests(unittest.TestCase):
    setUp=fixtures.YouTubeTests.setUp
    video=fixtures.YouTubeTests.video
    respond=fixtures.YouTubeTests.respond
    get=fixtures.YouTubeTests.get
    def metadata(self,items):
        return {'tmdb_id':123,'title':'테스트 영화','original_title':'Test Film','release_date':'2014-01-01','trailers':items}
    def item(self,vid='abcdefghijk',**kw):
        return dict({'youtube_id':vid,'source':'TMDB','type':'Trailer','language':'en','title':'Main Trailer','official':False},**kw)
    def test_generic_label_without_official_flag(self):
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata([self.item()]))):
            d=self.get().json()
        self.assertEqual(d['trailers'][0]['youtube_id'],'abcdefghijk');self.assertEqual(d['trailer_source'],'TMDB');self.mock.assert_not_called()
    def test_korean_first_but_foreign_preserved(self):
        items=[self.item(),self.item('abcdefghijl',language='ko',title='메인 예고편'),self.item('abcdefghijm',language='ko',official=True)]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata(items))):
            d=self.get().json()
        self.assertEqual([x['youtube_id'] for x in d['trailers']],['abcdefghijm','abcdefghijl','abcdefghijk']);self.mock.assert_not_called()
    def test_failed_tmdb_automatic_endpoint_fallback(self):
        self.search_results=['abcdefghijl'];self.videos=[self.video('abcdefghijl')]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata([self.item()]))):
            d=self.c.get('/api/catalog/trailers',params={'movie_id':'m1','failed':'abcdefghijk'}).json()
        self.assertEqual(d['trailers'][0]['youtube_id'],'abcdefghijl');self.assertEqual([p for p,_ in self.calls],['/search','/videos'])
    def test_wrong_tmdb_id_not_used(self):
        self.search_results=[]
        m=self.metadata([self.item()]);m['tmdb_id']=456
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=m)):
            self.assertEqual(self.get().json()['trailers'],[])
    def test_no_retry_button_and_automatic_handler(self):
        js=(Path(__file__).resolve().parents[1]/'frontend/kmrd-ui.js').read_text()
        self.assertNotIn('data-trailer-next',js);self.assertNotIn('예고편 다시 확인',js);self.assertIn('nextTrailer(s)',js);self.assertIn("message(s,'예고편 준비중')",js)
