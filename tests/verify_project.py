"""Run from project root: python tests/verify_project.py (httpx needed only for optional ASGI test)."""
from pathlib import Path
import sys, hashlib, re, json
from html.parser import HTMLParser
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from render_pages import ROOT, PAGES, render_page

class Links(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if key in ('href','src') and value and value.startswith('./'):
                self.links.append(value.split('?')[0].split('#')[0])

assert len(PAGES)==53
assert hashlib.sha256((ROOT/'static/style.css').read_bytes()).hexdigest()=='5b8050dc78d6e683dd00373e72d104e4a7d36590df826c6b82057fd0038724a7'
assert (ROOT/'static/style.css').read_bytes()==(ROOT/'preview/style.css').read_bytes()
assert len(list((ROOT/'static/genres').glob('*.webp')))==30
for name in PAGES:
    normal=render_page(name); preview=render_page(name,static_preview=True)
    assert preview==(ROOT/'preview'/name).read_text(encoding='utf-8'), name
    assert 'src="/assets/preview-data.js"' not in normal, name
    parser=Links(); parser.feed(preview)
    for href in parser.links: assert (ROOT/'preview'/href).is_file(), (name,href)
print('PASS: 53 rendered pages, preview files/relative links, original CSS hash, 30 genre images')
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError, RuntimeError):
    print('Optional ASGI test skipped: install httpx')
else:
    with TestClient(app) as client:
        assert client.get('/',follow_redirects=False).status_code==307
        for name,info in PAGES.items():
            response=client.get('/assets/'+name,follow_redirects=False)
            expected=307 if info['screen_id'].startswith('admin') else 200
            assert response.status_code==expected,(name,response.status_code)
        for name in ['style.css','js/01-data-api.js','js/kmrd-ui.js','genres/0.webp']:
            assert client.get('/assets/'+name).status_code==200,name
        assert client.get('/assets/preview-data.js').status_code==404
        assert client.get('/api/health').status_code==200
        health=client.get('/api/health').json()
        assert 'version' in health and 'providers' in health and 'database' in health
        assert client.get('/api/auth/session').status_code==200
        assert client.get('/api/auth/session').json().get('authenticated') is False
        assert client.post('/api/auth/find-id',json={}).status_code==422
        assert client.post('/api/auth/find-password',json={}).status_code==422
        assert client.post('/api/auth/reset-password',json={}).status_code==401
        assert client.get('/api/__nonexistent_route__').status_code==503
    print('PASS: ASGI route responses, static assets, preview isolation, implemented APIs, 503 fallback, admin block')
