import unittest
from types import SimpleNamespace
from unittest.mock import patch,AsyncMock
from fastapi.testclient import TestClient
from main import app, FRONTEND
from kmrd_reader import get_catalog
from catalog_bridge import roles

class V105Tests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app);self.client.__enter__();self.addCleanup(self.client.__exit__,None,None,None);self.addCleanup(setattr,app.state,'kmrd_reader',None)
        self.p={'kmrd_person_id':'p1','name':'인물','original_name':'Test Person'}
        self.films=[{'kmrd_movie_id':f'm{i}','title':f'Test {i}','year':'2000','tmdb_id':i} for i in range(1,4)]
        app.state.kmrd_reader=SimpleNamespace(person_movies=lambda *_:{'person':self.p,'movies':self.films},movie=lambda mid:dict(next(m for m in self.films if m['kmrd_movie_id']==mid),people=[self.p]))
    def test_only_confirmed_local_roles(self):
        async def external(req,path,**kwargs):
            if '/1/' in path:return {'id':1,'cast':[{'id':12,'name':'Test Person','character':'Hero'},{'id':99,'name':'Other','character':'Other'}],'crew':[{'id':12,'name':'Test Person','job':'Director','department':'Directing'}]}
            if '/2/' in path:return {'id':2,'cast':[{'id':12,'name':'Test Person'},{'id':13,'name':'Test Person'}]}
            return {'id':3,'crew':[{'id':99,'name':'Other','job':'Director'}]}
        with patch('core.config.credentials',return_value=('mock','')),patch('services.tmdb_service.tmdb',side_effect=external):
            d=self.client.get('/api/catalog/person-roles?person_id=p1&size=6').json()
        self.assertEqual(d['next_offset'],3);self.assertEqual([m['kmrd_movie_id'] for m in d['items']],['m1']);self.assertEqual({r['category'] for r in d['items'][0]['roles']},{'출연','감독'})
    def test_no_key_hides_unknown(self):
        with patch('core.config.credentials',return_value=('','')),patch('services.tmdb_service.tmdb',new_callable=AsyncMock) as ext:
            d=self.client.get('/api/catalog/person-roles?person_id=p1').json();self.assertEqual(d['status'],'unconfigured');self.assertEqual(d['items'],[]);ext.assert_not_called()
    def test_unknown_not_other(self):self.assertEqual(roles({'roles':[{'category':'미확인','role':''}]}),[])
    def test_batch_limits(self):
        self.assertEqual(self.client.get('/api/catalog/person-roles?person_id=p1&size=7').status_code,422)
    def test_genre_art(self):
        import re
        s=(FRONTEND/'kmrd-ui.js').read_text();names=re.search(r'const genreArt=\[(.*?)\]',s).group(1).replace("'",'').split(',')
        self.assertEqual(len(get_catalog().genre_order),26)
        for g in get_catalog().genre_order:
            self.assertIn(g,names)
            raw=(FRONTEND/'genres'/f'{names.index(g)}.webp').read_bytes();self.assertEqual(raw[:4],b'RIFF');self.assertEqual(raw[8:12],b'WEBP');self.assertEqual(int.from_bytes(raw[4:8],'little')+8,len(raw))
