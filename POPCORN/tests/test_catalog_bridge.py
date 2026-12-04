import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from main import app

class CatalogBridgeTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app);self.client.__enter__()
        self.addCleanup(self.client.__exit__,None,None,None)
        self.addCleanup(setattr,app.state,'kmrd_reader',None)
    def test_unconfigured_never_uses_external_filmography(self):
        app.state.kmrd_reader=None
        with patch.dict(os.environ,{'POPCORN_KMRD_READER':''}),patch('services.tmdb_service.tmdb',new_callable=AsyncMock) as ext:
            r=self.client.get('/api/catalog/person-movies?person_id=525&id_type=tmdb')
            self.assertEqual(r.status_code,503);ext.assert_not_called()
    def test_deduplicate_and_keep_team_roles_only(self):
        def person_movies(pid,kind):
            self.assertEqual((pid,kind),('525','tmdb'))
            return {'person':{'kmrd_person_id':'p1','name':'TEST PERSON','tmdb_person_id':525},'movies':[
                {'kmrd_movie_id':'m1','title':'TEST MOVIE','year':2000,'roles':[{'category':'감독','role':'감독'}]},
                {'kmrd_movie_id':'m1','title':'TEST MOVIE','year':2000,'roles':[{'category':'각본','role':'각본'}]}]}
        app.state.kmrd_reader=SimpleNamespace(person_movies=person_movies)
        with patch('services.tmdb_service.tmdb',new_callable=AsyncMock) as ext:
            r=self.client.get('/api/catalog/person-movies?person_id=525&id_type=tmdb');self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(len(r.json()['movies']),1);self.assertEqual(len(r.json()['movies'][0]['roles']),2);ext.assert_not_called()
    def test_identity_mismatch(self):
        app.state.kmrd_reader=SimpleNamespace(person_movies=lambda *_:{'person':{'kmrd_person_id':'p2','name':'TEST','tmdb_person_id':99},'movies':[]})
        self.assertEqual(self.client.get('/api/catalog/person-movies?person_id=525&id_type=tmdb').status_code,502)
    def test_movie_enrichment_is_whitelisted(self):
        app.state.kmrd_reader=SimpleNamespace(movie=lambda *_:{'kmrd_movie_id':'m1','title':'KMRD TITLE','year':'2000','tmdb_id':123,'people':[{'kmrd_person_id':'p1','name':'KMRD PERSON','tmdb_person_id':12,'roles':[{'category':'출연','role':''}]}]})
        with patch('routers.movie_metadata.details',new=AsyncMock(return_value={'title':'EXTERNAL TITLE','release_date':'2025','runtime_minutes':99,'cast':[{'tmdb_person_id':12,'name':'EXTERNAL PERSON','character':'role','profile_url':'https://image.tmdb.org/t/p/w185/x.jpg'},{'tmdb_person_id':999,'name':'UNRELATED'}],'crew':[],'genres':['SF'],'poster_url':'https://image.tmdb.org/t/p/w500/p.jpg','overview':'plot','trailers':[]})):
            r=self.client.get('/api/catalog/movie?movie_id=m1');self.assertEqual(r.status_code,200,r.text);d=r.json()
            self.assertEqual(d['title'],'KMRD TITLE');self.assertEqual(d['year'],'2000');self.assertEqual(len(d['people']),1);self.assertEqual(d['people'][0]['name'],'KMRD PERSON');self.assertEqual(d['people'][0]['roles'][0]['role'],'role');self.assertNotIn('runtime_minutes',d);self.assertNotIn('UNRELATED',r.text)
    def test_no_mapping_preserves_movie_without_external_api(self):
        app.state.kmrd_reader=SimpleNamespace(movie=lambda *_:{'kmrd_movie_id':'m2','title':'TEAM FILM','year':1999})
        with patch('routers.movie_metadata.details',new_callable=AsyncMock) as ext:
            r=self.client.get('/api/catalog/movie?movie_id=m2');self.assertEqual(r.status_code,200);self.assertEqual(r.json()['title'],'TEAM FILM');ext.assert_not_called()
    def test_frontend_never_scans_external_participation(self):
        from main import FRONTEND
        for file in FRONTEND.glob('*.html'):
            if file.name in ('test.html','page-list.html'):continue
            s=file.read_text();self.assertNotIn('scanCatalog()',s);self.assertNotIn("'/api/people/'+id+'/movies'",s);self.assertIn('/api/catalog/person-movies?',s)
