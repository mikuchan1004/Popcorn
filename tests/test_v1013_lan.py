import io, os, unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app, run
from core.server import server_settings, http_url
class LANTests(unittest.TestCase):
    def test_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(server_settings(), ('0.0.0.0',8000))
    def test_local_and_port_80(self):
        with patch.dict(os.environ, {'POPCORN_HOST':'127.0.0.1','POPCORN_PORT':'80'}):
            self.assertEqual(server_settings(), ('127.0.0.1',80))
            self.assertEqual(http_url('192.168.0.25',80),'http://192.168.0.25/')
    def test_invalid_settings(self):
        for h,p in [('bad','8000'),('0.0.0.0','abc'),('0.0.0.0','65536')]:
            with patch.dict(os.environ,{'POPCORN_HOST':h,'POPCORN_PORT':p}), self.assertRaises(SystemExit):
                server_settings()
    def test_run_default_and_print(self):
        with patch.dict(os.environ,{},clear=True),patch('core.server.lan_addresses',return_value=['192.168.0.25']),patch('uvicorn.run') as serve,redirect_stdout(io.StringIO()) as out:
            run(); serve.assert_called_once_with(app,host='0.0.0.0',port=8000)
            self.assertIn('http://192.168.0.25:8000/',out.getvalue())
    def test_lan_origin_and_private_files(self):
        with TestClient(app,base_url='http://192.168.0.25:8000') as c:
            self.assertEqual(c.get('/').status_code,200)
            self.assertEqual(c.get('/api/health').json()['version'],'1.0.22')
            for path in ('/.env','/data/rates.csv','/assets/.env','/assets/data/rates.csv','/main.py'):
                self.assertEqual(c.get(path).status_code,404)
