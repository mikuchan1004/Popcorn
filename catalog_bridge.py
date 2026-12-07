"""Read-only contract for the team's KMRD catalog. No CSV/DB/ML creation.
Default reader uses the provided CSV snapshot without modifying it.
"""
import asyncio
import importlib
import inspect
import os
from fastapi import HTTPException

CATEGORIES = {'출연','감독','각본','제작','기타'}

def reader(request):
    injected = getattr(request.app.state, 'kmrd_reader', None)
    if injected is not None:
        return injected
    module = os.getenv('POPCORN_KMRD_READER', 'kmrd_reader').strip()
    if not module:
        raise HTTPException(503, 'KMRD 조회가 비활성화되어 있습니다.')
    try:
        return importlib.import_module(module)
    except ImportError:
        raise HTTPException(503, 'KMRD 조회 모듈을 불러올 수 없습니다.') from None

async def read(request, method, *args):
    fn = getattr(reader(request), method, None)
    if not callable(fn):
        raise HTTPException(503, 'KMRD 조회 인터페이스가 연결되지 않았습니다.')
    try:
        value = await fn(*args) if inspect.iscoroutinefunction(fn) else await asyncio.to_thread(fn,*args)
        if inspect.isawaitable(value):
            value = await value
    except Exception:
        raise HTTPException(502, 'KMRD 조회 실패. 팀 데이터 연결을 확인하세요.') from None
    if value is None:
        raise HTTPException(404, 'KMRD에서 확인된 정보가 없습니다.')
    if not isinstance(value, dict):
        raise HTTPException(502, 'KMRD 응답 형식 오류.')
    return value

def string(value):
    return str(value).strip() if isinstance(value,(str,int)) and not isinstance(value,bool) else ''

def external_id(value):
    if isinstance(value,int) and not isinstance(value,bool) and 0 < value <= 2147483647:
        return value
    return None

def person_record(row):
    if not isinstance(row,dict):
        raise HTTPException(502,'KMRD 인물 레코드 오류.')
    pid, name = string(row.get('kmrd_person_id')), string(row.get('name'))
    if not pid or not name:
        raise HTTPException(502,'KMRD 인물 식별 정보 누락.')
    return {'kmrd_person_id':pid,'name':name,'original_name':string(row.get('original_name')),'tmdb_person_id':external_id(row.get('tmdb_person_id'))}

def roles(row):
    result=[]
    for item in row.get('roles') or []:
        if not isinstance(item,dict): continue
        cat=string(item.get('category'))
        if cat not in CATEGORIES: continue
        role={'category':cat,'role':string(item.get('role'))}
        if role not in result: result.append(role)
    return result

def movie_record(row):
    if not isinstance(row,dict):
        raise HTTPException(502,'KMRD 영화 레코드 오류.')
    mid,title=string(row.get('kmrd_movie_id')),string(row.get('title'))
    if not mid or not title:
        raise HTTPException(502,'KMRD 영화 식별 정보 누락.')
    return {'kmrd_movie_id':mid,'title':title,'original_title':string(row.get('original_title')),'year':string(row.get('year')),'tmdb_id':external_id(row.get('tmdb_id')),'roles':roles(row), 'genres':[string(g) for g in row.get('genres',[]) if string(g)], 'countries':[string(g) for g in row.get('countries',[]) if string(g)], 'rating_average':row.get('rating_average'), 'rating_count':row.get('rating_count',0)}

async def participation(request, person_id, id_type):
    data=await read(request,'person_movies',person_id,id_type)
    person=person_record(data.get('person'))
    if (id_type=='kmrd' and person['kmrd_person_id']!=person_id) or (id_type=='tmdb' and str(person['tmdb_person_id'])!=person_id):
        raise HTTPException(502,'KMRD 인물 식별자 불일치.')
    if not isinstance(data.get('movies'),list):
        raise HTTPException(502,'KMRD 참여작 목록 형식 오류.')
    unique={}
    for raw in data['movies']:
        film=movie_record(raw)
        key=film['kmrd_movie_id']
        if key in unique:
            old=unique[key]
            if (old['title'],old['year'],old['tmdb_id'])!=(film['title'],film['year'],film['tmdb_id']):
                raise HTTPException(502,'KMRD 영화 식별 정보 충돌.')
            for role in film['roles']:
                if role not in old['roles']: old['roles'].append(role)
        else: unique[key]=film
    return {'source':'KMRD','person':person,'movies':list(unique.values())}

async def catalog_movie(request, movie_id):
    data=await read(request,'movie',movie_id)
    movie=movie_record(data)
    if movie['kmrd_movie_id']!=movie_id:
        raise HTTPException(502,'KMRD 영화 식별자 불일치.')
    movie['grade']=string(data.get('grade'))
    movie['genres']=[string(x) for x in data.get('genres',[]) if string(x)] if isinstance(data.get('genres'),list) else []
    movie['people']=[]
    for item in data.get('people') or []:
        p=person_record(item); p['roles']=roles(item); movie['people'].append(p)
    return movie
