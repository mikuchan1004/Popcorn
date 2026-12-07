import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app, FRONTEND

class ReviewSeparationTests(unittest.TestCase):
    def test_review_only_in_test_page(self):
        pages=[p for p in FRONTEND.glob('*.html') if p.name not in ('test.html','page-list.html')]
        self.assertEqual(len(pages),51)
        with patch.dict('os.environ',{'POPCORN_ENABLE_REVIEW':'1'}), TestClient(app) as c:
            iframe={'sec-fetch-dest':'iframe','referer':'http://testserver/test'}
            for p in pages:
                response=c.get('/assets/'+p.name,headers=iframe,follow_redirects=False)
                self.assertEqual(response.status_code,200,p.name)
                self.assertIn('data-ui-version="1.0.22"',response.text,p.name)
                for marker in ('class="review"','screenPicker','sourcePicker','UI 검토 모드','mobile-preview'):
                    self.assertNotIn(marker,response.text,p.name)
            response=c.get('/test')
            self.assertEqual(response.status_code,200)
            self.assertIn('no-store',response.headers['cache-control'])
            for marker in ('screenPicker','sourcePicker','<iframe','providerCheck'):
                self.assertIn(marker,response.text)
            self.assertNotIn('class="review"',c.get('/').text)
    def test_review_styles_removed(self):
        css=(FRONTEND/'style.css').read_text()
        for marker in ('.review','.build-version','.mobile-preview','#apiStatus'):
            self.assertNotIn(marker,css)
        self.assertIn('.compact-ui',css)
