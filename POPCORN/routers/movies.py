"""KMRD movie detail and artwork."""
from catalog_bridge import catalog_movie
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from kmrd_reader import norm
from youtube_trailers import choose as choose_trailers
import asyncio
from routers import movie_metadata as movie_metadata_module
from routers import trailers as trailers_module
from services import tmdb_service as tmdb_service_module

router = APIRouter()

@router.get('/api/catalog/artwork')
async def kmrd_artwork(request: Request, movie_id: str=Query(min_length=1,max_length=128)):
    m=await catalog_movie(request,movie_id)
    result={'kmrd_movie_id':movie_id,'poster_url':None,'backdrop_url':None,'metadata_status':'unavailable'}
    try:
        tid=m.get('tmdb_id') or await tmdb_service_module.match_kmrd(request,m)
        if tid:
            d=await movie_metadata_module.artwork(request,tid)
            result.update(poster_url=d.get('poster_url'),poster_source=d.get('poster_source') or d.get('source'),backdrop_url=d.get('backdrop_url'),metadata_status='available')
    except HTTPException:pass
    return result


@router.get('/api/catalog/movie')
async def kmrd_movie(request: Request, movie_id: str = Query(min_length=1,max_length=128), include_trailer: bool = True):
    movie = await catalog_movie(request, movie_id)
    # Only augment the team's verified identifiers and never add external people or films.
    movie['source']='KMRD'
    movie['metadata_status']='unavailable'
    movie.update(poster_url=None,backdrop_url=None,overview=None,trailers=[])
    metadata={}
    try:
        movie['tmdb_id']=movie['tmdb_id'] or await tmdb_service_module.match_kmrd(request,movie)
    except HTTPException:
        pass
    if movie['tmdb_id']:
        try:
            metadata=await movie_metadata_module.details(request,movie['tmdb_id'])
            for key in ('poster_url','backdrop_url','overview'):
                movie[key]=metadata.get(key)
            movie['poster_source']=(metadata.get('field_sources') or {}).get('poster_url') or metadata.get('source')
            if not movie['genres']: movie['genres']=metadata.get('genres') or []
            movie['metadata_status']='available'
            credits=(metadata.get('cast') or [])+(metadata.get('crew') or [])
            for person in movie['people']:
                pid=person['tmdb_person_id']
                matches=[p for p in credits if pid and p.get('tmdb_person_id')==pid]
                if not pid:
                    names={norm(person['name']),norm(person['original_name'])}-{''}
                    matches=[p for p in credits if names & {norm(p.get('name','')),norm(p.get('original_name',''))} and p.get('tmdb_person_id')]
                    # Unique matching identity on both sides of this verified film only.
                    if len({p['tmdb_person_id'] for p in matches})!=1 or sum(bool(names & ({norm(x['name']),norm(x['original_name'])}-{''})) for x in movie['people'])!=1:matches=[]
                    if matches:person['tmdb_person_id']=matches[0]['tmdb_person_id']
                if matches and not person['roles']:
                    for p in matches:
                        job=p.get('job') or '';category='출연' if 'character' in p else '감독' if job=='Director' else '각본' if p.get('department')=='Writing' else '제작' if p.get('department')=='Production' else '기타'
                        role={'category':category,'role':p.get('character') or job or ''}
                        if role not in person['roles']:person['roles'].append(role)
                person['profile_url']=next((p['profile_url'] for p in matches if p.get('profile_url')),None)
                # A character label is enrichment only; it cannot establish participation.
                if not any(r['role'] for r in person['roles']):
                    for r in person['roles']:
                        if r['category']=='출연':
                            r['role']=next((p['character'] for p in matches if p.get('character')),'')
        except HTTPException:
            pass
    if include_trailer:
        candidates=await trailers_module.checked_tmdb_trailers(request,movie,metadata)
        try:
            movie['trailers']=await asyncio.wait_for(choose_trailers(request,movie,candidates),timeout=35)
        except (HTTPException,asyncio.TimeoutError):
            movie['trailers']=candidates
    movie['trailers']=movie['trailers'] or []
    movie['trailer_source']=((movie['trailers'][0].get('source') or 'TMDB') if movie['trailers'] else None)
    return movie
