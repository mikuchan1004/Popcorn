import unittest
from unittest.mock import AsyncMock, patch
from youtube_trailers import match, norm, exact_names
import test_v108_youtube as fixtures

class RelaxedTitleTests(unittest.TestCase):
    def check(self,title,year='2013',published='2013-11-20T12:00:00Z',description='',movie=None):
        movie=movie or {'title':'변호인','original_title':'The Attorney'}
        return match({'title':title,'publishedAt':published,'description':description},{norm(t) for t in exact_names(movie)},year)
    def test_real_attorney_promo_title(self):
        self.assertIsNotNone(self.check('올 해 최고의 조회수! [변호인] 두번째 공식 예고편! 12월 19일 대개봉!'))
    def test_common_labels(self):
        for title in ['변호인 2차 예고편','[변호인] 첫 번째 예고편','영화 변호인 메인 예고편','변호인 공식 예고편 12월 19일 대개봉!','The Attorney Official Trailer #2','변호인 공식 티져 영상']:
            with self.subTest(title=title):self.assertIsNotNone(self.check(title))
    def test_different_films_still_rejected(self):
        for title in ['변호인 2 공식 예고편','[변호인] 앙코르 공식 예고편','[변호인] 확장판 2차 예고편','변호인 리마스터 공식 예고편','변호인 공식 예고편 (2014)','변호인 공식 예고편 리뷰','다른 영화 [변호인] 2차 예고편','변호인의 딸 공식 예고편','[변호인] 공식 예고편 - 다른 영화']:
            with self.subTest(title=title):self.assertIsNone(self.check(title))
    def test_release_evidence(self):
        self.assertIsNone(self.check('변호인 공식 예고편',published='2024-11-20'))
        self.assertIsNotNone(self.check('변호인 공식 예고편',published='2012-11-20'))
        self.assertIsNone(self.check('변호인 공식 예고편 (2014)',description='2013년 개봉'))
        self.assertIsNotNone(self.check('변호인 공식 예고편',published='2024-01-01',description='2013년 개봉'))
    def test_original_edition_still_rejected(self):
        movie={'title':'어벤져스: 엔드게임','original_title':'Avengers: Endgame'}
        self.assertIsNone(self.check('[어벤져스: 엔드게임] 앙코르 2차 예고편',year='2019',published='2019-03-01',movie=movie))
        self.assertIsNotNone(self.check('[어벤져스: 엔드게임] 2차 예고편',year='2019',published='2019-03-01',movie=movie))

class SearchTests(unittest.TestCase):
    setUp=fixtures.YouTubeTests.setUp
    video=fixtures.YouTubeTests.video
    respond=fixtures.YouTubeTests.respond
    get=fixtures.YouTubeTests.get
    def test_attorney_fallback_without_title_year(self):
        self.record.update(title='변호인',original_title='The Attorney',year='2013')
        title='올 해 최고의 조회수! [변호인] 두번째 공식 예고편! 12월 19일 대개봉!'
        self.videos=[self.video(snippet={'title':title,'description':'12월 19일 대개봉','publishedAt':'2013-11-20T12:00:00Z'})]
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'trailers':[]})):
            d=self.get().json()
        self.assertEqual(d['trailers'][0]['title'],title)
        self.assertEqual(self.calls[0][1]['q'],'"변호인" 예고편')
        self.assertEqual(self.calls[0][1]['maxResults'],25)
    def test_attorney_tmdb_label_recheck(self):
        self.record.update(title='변호인',original_title='The Attorney',year='2013')
        self.videos=[self.video(snippet={'title':'올 해 최고의 조회수! [변호인] 두번째 공식 예고편! 12월 19일 대개봉!'})]
        metadata={'title':'변호인','original_title':'The Attorney','release_date':'2013-12-19','trailers':[{'youtube_id':'abcdefghijk','source':'TMDB','official':True,'type':'Trailer','language':'ko','title':'변호인 공식 예고편'}]}
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value=metadata)):
            d=self.get().json()
        self.assertEqual(d['trailer_source'],'TMDB');self.assertEqual([p for p,_ in self.calls],[])
