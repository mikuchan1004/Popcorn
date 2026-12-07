import unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from main import app
from core.config import credentials

class LaunchAndImagesTests(unittest.TestCase):
    def test_health_diagnostics(self):
        with TestClient(app) as c:
            d=c.get('/api/health').json()
            self.assertEqual(d['launch_command'],'python main.py')
            self.assertIn('env_file_exists',d)
            self.assertIn('env_txt_detected',d)
    def test_bearer_prefix(self):
        with patch.dict('os.environ',{'TMDB_READ_ACCESS_TOKEN':'Bearer abc','TMDB_API_KEY':''}):
            self.assertEqual(credentials(),('abc',''))
    def test_proxy_valid_and_denied(self):
        with TestClient(app) as c:
            async def mock(request):
                self.assertEqual(request.url.host,'image.tmdb.org')
                self.assertNotIn('authorization',request.headers)
                return httpx.Response(200,headers={'Content-Type':'image/png'},content=b'example-image')
            app.state.image_client._transport=httpx.MockTransport(mock)
            # The default transport mounts may override a changed transport; replace the client.
            old=app.state.image_client
            app.state.image_client=httpx.AsyncClient(transport=httpx.MockTransport(mock))
            try:
                r=c.get('/api/images/proxy',params={'url':'https://image.tmdb.org/t/p/w500/example.png'})
                self.assertEqual(r.status_code,200);self.assertEqual(r.content,b'example-image')
                for url in ['http://image.tmdb.org/x','https://127.0.0.1/x','https://image.tmdb.org.evil.test/x','https://image.tmdb.org:444/x','https://image.tmdb.org/x?key=test']:
                    self.assertEqual(c.get('/api/images/proxy',params={'url':url}).status_code,400)
            finally:
                import asyncio
                asyncio.run(app.state.image_client.aclose())
                app.state.image_client=old
    def test_proxy_rejects_html_and_redirect(self):
        with TestClient(app) as c:
            old=app.state.image_client
            async def mock(req):
                if req.url.path=='/redirect':return httpx.Response(302,headers={'location':'http://localhost/'})
                return httpx.Response(200,headers={'content-type':'text/html'},content=b'<html>bad</html>')
            app.state.image_client=httpx.AsyncClient(transport=httpx.MockTransport(mock))
            try:
                for path in ['/redirect','/html']:
                    self.assertEqual(c.get('/api/images/proxy',params={'url':'https://image.tmdb.org'+path}).status_code,502)
            finally:
                import asyncio
                asyncio.run(app.state.image_client.aclose())
                app.state.image_client=old
