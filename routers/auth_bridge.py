"""Server-side page access gate and explicit integration contract. No demo accounts.
Team installs app.state.popcorn_auth; see AUTH_INTEGRATION.md.
"""
import inspect
import os
import re
from pathlib import PurePosixPath
from urllib.parse import urlsplit, unquote
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix='/api/auth', tags=['Team authentication bridge'])

def review_enabled():
    return os.getenv('POPCORN_ENABLE_REVIEW','0') == '1'

def review_frame(request):
    # Dev-only UI, never a trusted session. A deployed server must disable review.
    if not review_enabled() or request.headers.get('sec-fetch-dest') != 'iframe':
        return False
    ref = urlsplit(request.headers.get('referer',''))
    return ref.netloc == request.url.netloc and ref.scheme == request.url.scheme and (ref.path == '/test' or ref.path.startswith('/assets/'))

async def invoke(request, action, payload=None):
    adapter = getattr(request.app.state,'popcorn_auth',None)
    method = getattr(adapter,action,None)
    if not callable(method):
        raise HTTPException(503,'Authentication backend not connected.')
    result = method(request) if payload is None else method(request,payload)
    if inspect.isawaitable(result): result = await result
    return result

async def identity(request):
    try:
        data = await invoke(request,'session')
    except HTTPException:
        return None
    if isinstance(data,dict) and data.get('authenticated') is True and data.get('user_id') is not None:
        return data
    return None

async def page_gate(request, call_next):
    path = unquote(request.url.path).replace('\\','/')
    filename = PurePosixPath(path).name.lower()
    if path == '/test' or filename in {'test.html','page-list.html'}:
        if not review_enabled():
            return JSONResponse({'detail':'UI review disabled. Enable only in local development: POPCORN_ENABLE_REVIEW=1.'},403)
    elif path.startswith('/assets/') and filename.endswith('.html') and filename.startswith('admin') and not review_frame(request):
        principal = await identity(request)
        if not principal:
            return RedirectResponse('/assets/login.html?warning=required',status_code=303,headers={'Cache-Control':'no-store'})
        if principal.get('role') != 'admin':
            return RedirectResponse('/assets/forbidden.html',status_code=303,headers={'Cache-Control':'no-store'})
    return await call_next(request)

class Credentials(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username: str=Field(min_length=1,max_length=128)
    password: str=Field(min_length=1,max_length=1024)
class CheckId(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username: str=Field(min_length=1,max_length=128)
class Signup(Credentials):
    name: str=Field(min_length=1,max_length=100)
    email: str=Field(min_length=1,max_length=254)
    nickname: str=Field(min_length=1,max_length=100)
    terms: bool
    favorite_movie_ids: list[str]=Field(default_factory=list,max_length=1000)
    favorite_person_ids: list[str]=Field(default_factory=list,max_length=1000)

def same_origin(request):
    # Cookie-backed writes must be same-origin. Team may add CSRF tokens too.
    origin=request.headers.get('origin')
    if not origin or origin != str(request.base_url).rstrip('/'):
        raise HTTPException(403,'Same-origin request required.')

@router.get('/session')
async def session(request: Request):
    user=await identity(request)
    if not user: raise HTTPException(401,'Login required.')
    return JSONResponse({'authenticated':True,'role':user.get('role','member')},headers={'Cache-Control':'no-store'})

@router.post('/login')
async def login(request: Request, data: Credentials):
    same_origin(request)
    return await invoke(request,'login',data.model_dump())

def valid_id(username):
    return re.fullmatch(r'[A-Za-z0-9_]{4,20}',username) is not None

def valid_password(password):
    return (8 <= len(password) <= 20 and re.search(r'[A-Za-z]',password) and re.search(r'[0-9]',password) and re.search(r'[^A-Za-z0-9\s]',password) and not re.search(r'\s',password))

@router.post('/check-id')
async def check_id(request: Request, data: CheckId):
    same_origin(request)
    if not valid_id(data.username): raise HTTPException(422,'Invalid username format.')
    return await invoke(request,'check_id',data.model_dump())

@router.post('/signup')
async def signup(request: Request, data: Signup):
    same_origin(request)
    if not data.terms: raise HTTPException(422,'Terms consent required.')
    if not valid_id(data.username) or not valid_password(data.password) or not data.name.strip() or not data.nickname.strip() or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',data.email):
        raise HTTPException(422,'Registration input does not satisfy policy.')
    if any(not re.fullmatch(r'[0-9]{1,20}',v) for v in data.favorite_movie_ids+data.favorite_person_ids):
        raise HTTPException(422,'Invalid catalog ID.')
    return await invoke(request,'signup',data.model_dump())

@router.post('/withdraw')
async def withdraw(request: Request, data: Credentials):
    same_origin(request)
    if not await identity(request): raise HTTPException(401,'Login required.')
    return await invoke(request,'withdraw',data.model_dump())

@router.post('/logout')
async def logout(request: Request):
    same_origin(request)
    if not await identity(request): raise HTTPException(401,'Login required.')
    return await invoke(request,'logout')
