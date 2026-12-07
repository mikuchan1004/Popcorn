"""People profiles, participating movies and confirmed roles."""
from catalog_bridge import catalog_movie
from catalog_bridge import participation
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from kmrd_reader import get_catalog
from kmrd_reader import norm
from person_profiles import commons_profile
import asyncio
from core import config as config_module
from routers import movies as movies_module
from services import tmdb_service as tmdb_service_module

router = APIRouter()

@router.get('/api/catalog/person-movies')
async def kmrd_person_movies(request: Request, person_id: str = Query(min_length=1,max_length=128), id_type: str = Query(pattern='^(tmdb|kmrd)$')):
    if id_type == 'tmdb' and (not person_id.isascii() or not person_id.isdigit() or not 0 < int(person_id) <= 2147483647):
        raise HTTPException(422, 'Invalid TMDB person identifier.')
    return await participation(request, person_id, id_type)


def confirmed_credit_roles(target, local_people, credits):
    """Match only a unique person within an already verified KMRD film."""
    pid = target.get('tmdb_person_id')
    names = {norm(target.get('name')), norm(target.get('original_name'))} - {''}
    if pid:
        matches = [x for x in credits if x.get('tmdb_person_id') == pid]
    else:
        matches = [x for x in credits if x.get('tmdb_person_id') and names & ({norm(x.get('name')),norm(x.get('original_name'))}-{''})]
        if len({x['tmdb_person_id'] for x in matches}) != 1 or sum(bool(names & ({norm(x.get('name')),norm(x.get('original_name'))}-{''})) for x in local_people) != 1:
            return []
    result=[]
    for x in matches:
        job=x.get('job') or ''; dept=x.get('department') or ''
        if 'character' in x: cat='출연'
        elif job=='Director': cat='감독'
        elif dept=='Writing': cat='각본'
        elif dept=='Production': cat='제작'
        elif job or dept: cat='기타'
        else: continue
        role={'category':cat,'role':x.get('character') or job or dept or ''}
        if role not in result: result.append(role)
    return result


@router.get('/api/catalog/person-roles')
async def kmrd_person_roles(request: Request, person_id: str=Query(min_length=1,max_length=128), offset: int=Query(default=0,ge=0), size: int=Query(default=6,ge=1,le=6)):
    # Never accept arbitrary movie IDs from the browser; derive the batch from KMRD.
    data=await participation(request,person_id,'kmrd')
    films=data['movies']; batch=films[offset:offset+size]; next_offset=offset+len(batch)
    if not batch:return {'person_id':person_id,'items':[],'next_offset':next_offset,'failed':0,'status':'complete'}
    if not any(config_module.credentials()):
        return {'person_id':person_id,'items':[m for m in batch if m['roles']],'next_offset':next_offset,'failed':0,'status':'unconfigured'}
    async def one(m):
        if m['roles']:return m,None
        async with request.app.state.role_gate:
            try:
                movie=await catalog_movie(request,m['kmrd_movie_id'])
                target=next((p for p in movie['people'] if p['kmrd_person_id']==person_id),None)
                if not target:return None,None
                tid=movie.get('tmdb_id') or await tmdb_service_module.match_kmrd(request,movie)
                if not tid:return None,None
                raw=await tmdb_service_module.tmdb(request,f'/movie/{tid}/credits',language='ko-KR')
                if raw.get('id') is not None and raw['id']!=tid:return None,502
                credits=[tmdb_service_module.person(p,True) for p in raw.get('cast',[])]+[tmdb_service_module.person(p) for p in raw.get('crew',[])]
                roles=confirmed_credit_roles(target,movie['people'],credits)
                return (dict(m,roles=roles) if roles else None),None
            except HTTPException as exc:return None,exc.status_code
    result=await asyncio.gather(*(one(m) for m in batch))
    errors=[e for _,e in result if e is not None]
    return {'person_id':person_id,'items':[m for m,_ in result if m is not None],'next_offset':next_offset,'failed':len(errors),'status':'limited' if 429 in errors else 'ok'}


@router.get('/api/catalog/person-profile')
async def kmrd_person_profile(request: Request, person_id: str=Query(min_length=1,max_length=128)):
    c=get_catalog()
    if person_id not in c.people:raise HTTPException(404,'KMRD 인물 없음')
    async def resolve():
        if any(config_module.credentials()):
            ids=sorted(set(c.by_person.get(person_id,[])),key=lambda m:-c.ratings.get(m,(0,0))[1])
            # Only two actual KMRD credits; no external filmography expansion.
            for mid in ids[:2]:
                try:
                    d=await movies_module.kmrd_movie(request,mid,include_trailer=False)
                    p=next((p for p in d['people'] if p['kmrd_person_id']==person_id),None)
                    if p and p.get('tmdb_person_id'):
                        if p.get('profile_url'):return {'profile_url':p['profile_url'],'source':'TMDB','tmdb_person_id':p['tmdb_person_id']}
                        result=await profile(request,p['tmdb_person_id'],False)
                        if result.get('profile_url'):return result
                except HTTPException:pass
        return {'profile_url':None,'status':'unavailable'}
    return await request.app.state.profile_cache.get(('kmrd',person_id),resolve)


@router.get('/api/people/{person_id}/profile')
async def profile(request: Request, person_id: int, fallback: bool=False):
    tmdb_service_module.validate_id(person_id)
    async def resolve():
        if not fallback and any(config_module.credentials()):
            try:
                d=await tmdb_service_module.tmdb(request,f'/person/{person_id}',language='ko-KR',append_to_response='images')
                if d.get('id')==person_id:
                    url=tmdb_service_module.image_url(d.get('profile_path'),'w185')
                    if not url:
                        for item in (d.get('images') or {}).get('profiles',[]):
                            url=tmdb_service_module.image_url(item.get('file_path'),'w185')
                            if url: break
                    if url: return {'tmdb_person_id':person_id,'profile_url':url,'source':'TMDB'}
            except HTTPException:
                pass
        found=await commons_profile(request.app.state.wiki_client,person_id)
        return {'tmdb_person_id':person_id,**(found or {'profile_url':None,'source':None,'status':'unavailable'})}
    return await request.app.state.profile_cache.get((person_id,fallback),resolve)
