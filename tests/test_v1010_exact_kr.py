import unittest
from unittest.mock import AsyncMock, patch
import httpx
import test_v108_youtube as fixtures
from youtube_trailers import match, norm, exact_names

class ExactTitleTests(unittest.TestCase):
    def setUp(self):
        self.movie={'title':'어벤져스: 엔드게임','original_title':'Avengers: Endgame','year':'2019'}
    def check(self,title,movie=None,description='2019년 개봉'):
        movie=movie or self.movie
        return match({'title':title,'description':description},{norm(t) for t in exact_names(movie)},movie['year'])
    def test_exact_and_formatting(self):
        for title in ['[어벤져스: 엔드게임] 메인 예고편','어벤져스: 엔드게임 (2019) 공식 예고편','Avengers: Endgame - Official Trailer (2019)','〈어벤져스: 엔드게임〉 공식 티저','어벤져스: 엔드게임 공식 예고편 한글자막']:
            with self.subTest(title=title):self.assertIsNotNone(self.check(title))
    def test_different_editions_never_match(self):
        for title in ['어벤져스: 엔드게임 앙코르 공식 예고편','어벤져스: 엔드게임 - 앙코르 공식 예고편','[어벤져스: 엔드게임] 앙코르 공식 예고편','어벤져스: 엔드게임 공식 예고편 앙코르','Avengers: Endgame - Encore Official Trailer (2019)','어벤져스: 엔드게임 리마스터 공식 예고편','어벤져스: 엔드게임 2 공식 예고편','어벤져스: 엔드게임 확장판 공식 예고편','어벤져스: 엔드게임 (2020) 공식 예고편','어벤져스: 엔드게임 공식 예고편 리뷰']:
            with self.subTest(title=title):self.assertIsNone(self.check(title))
    def test_encore_cannot_use_shared_alias(self):
        m=dict(self.movie,title='어벤져스: 엔드게임 앙코르')
        self.assertIsNone(self.check('Avengers: Endgame Official Trailer (2019)',m))
        self.assertIsNone(self.check('어벤져스: 엔드게임 공식 예고편',m))
        self.assertIsNotNone(self.check('어벤져스: 엔드게임 앙코르 공식 예고편',m))
    def test_year_in_movie_title_is_not_release_year(self):
        m={'title':'2001: 스페이스 오디세이','original_title':'2001: A Space Odyssey','year':'1968'}
        self.assertIsNotNone(self.check('2001: A Space Odyssey Official Trailer (1968)',m,'1968'))
    def test_missing_year_not_guessed(self):
        self.assertIsNone(self.check('어벤져스: 엔드게임 공식 예고편',description='공식 영상입니다'))

class KoreanPriorityTests(unittest.TestCase):
    setUp=fixtures.YouTubeTests.setUp
    video=fixtures.YouTubeTests.video
    respond=fixtures.YouTubeTests.respond
    get=fixtures.YouTubeTests.get
    def metadata(self,lang='en',vid='abcdefghijk',title='Test Film Official Trailer (2014)',**kw):
        return {'title':'테스트 영화','original_title':'Test Film','release_date':'2014-01-01','trailers':[dict(youtube_id=vid,source='TMDB',official=True,type='Trailer',language=lang,title=title)],**kw}
    def test_foreign_tmdb_precedes_korean_search(self):
        self.search_results=['abcdefghijl'];self.videos=[self.video('abcdefghijk','Test Film Official Trailer (2014)'),self.video('abcdefghijl')]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata())):
            d=self.get().json()
        self.assertEqual(d['trailers'][0]['youtube_id'],'abcdefghijk');self.assertEqual(d['trailers'][0]['language'],'en');self.assertEqual(self.calls,[])
    def test_korean_tmdb_does_not_spend_search_quota(self):
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata('ko',title='테스트 영화 공식 예고편'))):
            d=self.get().json()
        self.assertEqual(d['trailer_source'],'TMDB');self.assertEqual([p for p,_ in self.calls],[])
    def test_tmdb_does_not_recheck_youtube_title(self):
        self.videos=[self.video(title='테스트 영화 앙코르 (2014) 공식 예고편')];self.search_results=[]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata('ko',title='테스트 영화 공식 예고편'))):
            d=self.get().json()
        self.assertEqual(d['trailers'][0]['youtube_id'],'abcdefghijk');self.assertEqual(self.calls,[])
    def test_wrong_localized_edition_with_shared_original_rejected(self):
        self.search_results=[]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata('ko',**{'original_title':'Test Film'}) | {'title':'테스트 영화 앙코르'})):
            d=self.get().json()
        self.assertEqual(d['trailers'],[]);self.assertNotIn('/videos',[p for p,_ in self.calls])
    def test_foreign_fallback_after_korean_search_empty(self):
        self.videos=[self.video(title='Test Film Official Trailer (2014)')];self.search_results=[]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata())):
            d=self.get().json()
        self.assertEqual(d['trailer_source'],'TMDB');self.assertEqual(d['trailers'][0]['language'],'en');self.assertEqual([p for p,_ in self.calls],[])
    def test_failed_foreign_tmdb_then_youtube(self):
        self.search_results=['abcdefghijl'];self.videos=[self.video('abcdefghijk','Test Film Official Trailer (2014)'),self.video('abcdefghijl')]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=self.metadata())):
            first=self.get().json()
            r=self.c.get('/api/catalog/trailers',params={'movie_id':'m1','failed':'abcdefghijk'}).json()
        self.assertEqual(first['trailers'][0]['youtube_id'],'abcdefghijk');self.assertEqual(r['trailers'][0]['youtube_id'],'abcdefghijl')
