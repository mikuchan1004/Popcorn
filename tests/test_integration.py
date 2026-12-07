import unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from main import app

class IntegrationTests(unittest.TestCase):
    def test_ui_and_assets(self):
        with TestClient(app) as c:
            self.assertEqual(c.get('/').status_code, 200)
            self.assertIn('data-screen-id="login"', c.get('/').text)
            entry = c.get('/', follow_redirects=False)
            self.assertEqual(entry.status_code, 307)
            self.assertEqual(entry.headers['location'], '/assets/login.html')
            self.assertEqual(c.get('/assets/index.html', follow_redirects=False).status_code, 200)
            with patch.dict('os.environ', {'POPCORN_ENABLE_REVIEW':'0'}):
                self.assertEqual(c.get('/test').status_code,403)
            self.assertEqual(c.get('/assets/detail.html',follow_redirects=False).status_code,200)
            self.assertEqual(c.get('/assets/style.css').status_code, 200)
            self.assertEqual(c.get('/.env').status_code, 404)
            self.assertEqual(c.get('/assets/.env').status_code, 404)
    def test_artwork(self):
        with patch.dict('os.environ', {'TMDB_READ_ACCESS_TOKEN':'mock','TMDB_API_KEY':''}):
            with TestClient(app) as c:
                async def get(path, *, params, headers):
                    self.assertEqual(path, '/movie/157336')
                    self.assertEqual(headers['Authorization'], 'Bearer mock')
                    return httpx.Response(200, json={'id':157336,'poster_path':'/p.jpg','backdrop_path':'/b.jpg'})
                app.state.client.get=get
                r=c.get('/api/movies/157336/artwork')
                self.assertEqual(r.status_code,200)
                self.assertEqual(r.json()['poster_url'],'https://image.tmdb.org/t/p/w500/p.jpg')
                self.assertEqual(r.json()['backdrop_url'],'https://image.tmdb.org/t/p/w1280/b.jpg')
