import unittest
from fastapi.testclient import TestClient
from main import app

class VersionTests(unittest.TestCase):
    def test_release_and_cache(self):
        with TestClient(app) as c:
            for url in ('/', '/assets/detail.html', '/assets/style.css?v=1.0.16', '/api/health'):
                r = c.get(url)
                self.assertEqual(r.status_code, 200)
                self.assertIn('no-store', r.headers['cache-control'])
                self.assertEqual(r.headers['x-popcorn-version'], '1.0.16')
            self.assertEqual(c.get('/api/health').json()['version'], '1.0.16')
            self.assertIn("const UI_VERSION='1.0.16'", c.get('/').text)
            self.assertIn('/assets/style.css?v=1.0.16', c.get('/').text)
