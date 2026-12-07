import unittest
from unittest.mock import patch,AsyncMock
from fastapi.testclient import TestClient
from main import app
from kmrd_reader import get_catalog
class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=TestClient(app);cls.c.__enter__()
    @classmethod
    def tearDownClass(cls):cls.c.__exit__(None,None,None)
    def test_home_and_genres(self):
        d=self.c.get('/api/catalog/home').json();self.assertEqual(d['movie_count'],172728);self.assertEqual(len(d['genres']),26);self.assertEqual(d['person_count'],263435);self.assertEqual(len(d['top']),10)
        self.assertEqual(sum(n for _,n in get_catalog().ratings.values()),2601110)
    def test_search_and_detail(self):
        d=self.c.get('/api/catalog/search',params={'q':'인터스텔라'}).json();m=d['items'][0];self.assertEqual(m['kmrd_movie_id'],'45290')
        with patch('core.config.credentials',return_value=('','')):
            r=self.c.get('/api/catalog/movie',params={'movie_id':'45290'});self.assertEqual(r.status_code,200,r.text);m=r.json()
        self.assertEqual(m['title'],'인터스텔라');self.assertEqual(m['rating_count'],4404);self.assertTrue(m['people']);self.assertEqual(m['source'],'KMRD')
        p=m['people'][0];r=self.c.get('/api/catalog/person-movies',params={'person_id':p['kmrd_person_id'],'id_type':'kmrd'});self.assertEqual(r.status_code,200,r.text);self.assertIn('45290',[x['kmrd_movie_id'] for x in r.json()['movies']])
    def test_non_catalog_and_genres(self):
        with patch('services.tmdb_service.tmdb',new_callable=AsyncMock) as ext:
            self.assertEqual(self.c.get('/api/catalog/movie?movie_id=99999999999').status_code,404);ext.assert_not_called()
        d=self.c.get('/api/catalog/search',params=[('genre','SF'),('genre','액션')]).json();self.assertTrue(d['items']);self.assertTrue(all({'SF','액션'}<=set(m['genres']) for m in d['items']))
    def test_external_match(self):
        mock={'total_pages':1,'results':[{'id':123,'title':'인터스텔라','original_title':'Interstellar','release_date':'2014-01-01'},{'id':124,'title':'인터스텔라','original_title':'Interstellar','release_date':'2000-01-01'}]}
        with patch('core.config.credentials',return_value=('mock','')),patch('services.tmdb_service.tmdb',new=AsyncMock(return_value=mock)),patch('routers.movie_metadata.artwork',new=AsyncMock(return_value={'poster_url':'https://image.tmdb.org/t/p/w500/abc.jpg'})):
            r=self.c.get('/api/catalog/artwork?movie_id=45290');self.assertEqual(r.json()['metadata_status'],'available')
        mock['results'].append({'id':125,'title':'인터스텔라','original_title':'Interstellar','release_date':'2014-05-01'})
        with patch('core.config.credentials',return_value=('mock','')),patch('services.tmdb_service.tmdb',new=AsyncMock(return_value=mock)),patch('routers.movie_metadata.artwork',new_callable=AsyncMock) as ext:
            r=self.c.get('/api/catalog/artwork?movie_id=45290');self.assertEqual(r.json()['metadata_status'],'unavailable');ext.assert_not_called()
