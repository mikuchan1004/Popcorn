import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from fastapi.responses import JSONResponse
from main import app, FRONTEND

class Adapter:
    def session(self,request):
        value=request.cookies.get('test-session')
        if value in ('member','admin'): return {'authenticated':True,'user_id':'test','role':value}
    def login(self,request,data):
        from fastapi import HTTPException
        if data['password']!='MockPassword!1': raise HTTPException(401,'Invalid credentials')
        r=JSONResponse({'authenticated':True});r.set_cookie('test-session','member',httponly=True);return r
    def logout(self,request):
        r=JSONResponse({'ok':True});r.delete_cookie('test-session');return r
    def check_id(self,request,data):return {'available':data['username']!='taken'}
    def signup(self,request,data):return {'ok':True}
    def withdraw(self,request,data):return self.logout(request)

class Auth20(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict('os.environ',{'POPCORN_ENABLE_REVIEW':'0'});self.env.start();self.addCleanup(self.env.stop)
        self.client=TestClient(app);self.client.__enter__();self.addCleanup(self.client.__exit__,None,None,None)
        app.state.popcorn_auth=None;self.addCleanup(setattr,app.state,'popcorn_auth',None)
        self.origin={'origin':'http://testserver'}
    def test_guest_pages_open_admin_closed(self):
        for p in FRONTEND.glob('*.html'):
            r=self.client.get('/assets/'+p.name,follow_redirects=False)
            self.assertEqual(r.status_code,403 if p.name in ('test.html','page-list.html') else 303 if p.name.startswith('admin') else 200,p.name)
        self.assertEqual(self.client.get('/api/auth/session').status_code,401)
        self.assertEqual(self.client.post('/api/auth/login',json={'username':'test','password':'pw'},headers=self.origin).status_code,503)
    def test_review_is_opt_in(self):
        h={'sec-fetch-dest':'iframe','referer':'http://testserver/test'}
        self.assertEqual(self.client.get('/assets/index.html',headers=h,follow_redirects=False).status_code,200)
        self.assertEqual(self.client.get('/assets/admin.html',headers=h,follow_redirects=False).status_code,303)
        with patch.dict('os.environ',{'POPCORN_ENABLE_REVIEW':'1'}):
            self.assertEqual(self.client.get('/test').status_code,200)
            self.assertEqual(self.client.get('/assets/index.html',headers=h,follow_redirects=False).status_code,200)
            self.assertEqual(self.client.get('/assets/index.html',follow_redirects=False).status_code,200)
            self.assertEqual(self.client.get('/assets/admin.html',follow_redirects=False).status_code,303)
            self.assertEqual(self.client.get('/assets/admin.html',headers=h,follow_redirects=False).status_code,200)
    def test_adapter_session_and_admin(self):
        app.state.popcorn_auth=Adapter();c=self.client
        self.assertEqual(c.post('/api/auth/login',json={'username':'test','password':'wrong'},headers=self.origin).status_code,401)
        self.assertEqual(c.post('/api/auth/login',json={'username':'test','password':'MockPassword!1'},headers=self.origin).status_code,200)
        self.assertTrue(c.get('/api/auth/session').json()['authenticated'])
        for p in FRONTEND.glob('*.html'):
            if p.name.startswith('admin'): self.assertEqual(c.get('/assets/'+p.name,follow_redirects=False).status_code,303)
            elif p.name not in ('test.html','page-list.html'): self.assertEqual(c.get('/assets/'+p.name,follow_redirects=False).status_code,200)
        c.cookies.set('test-session','admin');self.assertEqual(c.get('/assets/admin.html',follow_redirects=False).status_code,200)
        c.cookies.clear();c.post('/api/auth/login',json={'username':'test','password':'MockPassword!1'},headers=self.origin)
        self.assertEqual(c.post('/api/auth/logout',json={},headers=self.origin).status_code,200)
        self.assertEqual(c.get('/assets/index.html',follow_redirects=False).status_code,200)
        self.assertEqual(c.get('/assets/admin.html',follow_redirects=False).status_code,303)
        self.assertEqual(c.get('/api/auth/session').status_code,401)
        self.assertEqual(c.post('/api/auth/withdraw',json={'username':'test','password':'pw'},headers=self.origin).status_code,401)
    def test_registration_and_csrf(self):
        app.state.popcorn_auth=Adapter();c=self.client
        self.assertEqual(c.post('/api/auth/check-id',json={'username':'test'}).status_code,403)
        self.assertEqual(c.post('/api/auth/check-id',json={'username':'a'},headers=self.origin).status_code,422)
        self.assertFalse(c.post('/api/auth/check-id',json={'username':'taken'},headers=self.origin).json()['available'])
        d={'username':'test','password':'MockPassword!1','name':'test','email':'a@b.com','nickname':'test','terms':True,'favorite_movie_ids':['42'],'favorite_person_ids':['7']}
        self.assertEqual(c.post('/api/auth/signup',json=d,headers=self.origin).status_code,200)
        self.assertEqual(c.post('/api/auth/signup',json={**d,'password':'weak'},headers=self.origin).status_code,422)
        self.assertEqual(c.post('/api/auth/withdraw',json={'username':'test','password':'pw'},headers=self.origin).status_code,401)
