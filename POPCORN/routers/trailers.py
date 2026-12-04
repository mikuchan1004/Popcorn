"""Trailer candidates and automatic fallback."""
from catalog_bridge import catalog_movie
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from youtube_trailers import choose as choose_trailers
from youtube_trailers import korean_main
from youtube_trailers import ranked_unique
from youtube_trailers import verified_tmdb
import asyncio
import re
from core import config as config_module
from routers import movie_metadata as movie_metadata_module
from services import tmdb_service as tmdb_service_module

router = APIRouter()

async def checked_tmdb_trailers(request,movie,metadata,excluded=()):
    if not metadata:return []
    candidates=await verified_tmdb(request,movie,metadata,excluded)
    # If Korean main trailer is missing, check other locales on the same movie ID.
    # Never search for a different TMDB title here.
    if not korean_main(candidates) and movie.get('tmdb_id') and any(config_module.credentials()):
        extra=[]
        for lang in ('en-US', metadata.get('original_language')):
            if not lang or lang in ('ko','en','ko-KR'):continue
            if any(v.get('language')==lang.split('-')[0] for v in metadata.get('trailers') or []):continue
            try:
                d=await tmdb_service_module.tmdb(request,f"/movie/{movie['tmdb_id']}/videos",language=lang)
                if d.get('id') not in (None,movie['tmdb_id']):continue
                extra.extend(tmdb_service_module.trailers({'videos':d}))
            except HTTPException:continue
        if extra:
            candidates=ranked_unique(candidates+await verified_tmdb(request,movie,dict(metadata,trailers=extra),excluded))
    return candidates


@router.get('/api/catalog/trailers')
async def kmrd_trailers(request: Request, movie_id: str = Query(min_length=1,max_length=128), failed: str = Query(default='',max_length=1199)):
    """Remaining TMDB candidates first, then YouTube search."""
    excluded=set(failed.split(',')) if failed else set()
    if len(excluded)>100 or any(not re.fullmatch(r'[A-Za-z0-9_-]{11}', v) for v in excluded):
        raise HTTPException(422,'잘못된 예고편 ID입니다.')
    movie=await catalog_movie(request,movie_id)
    candidates=[]
    try:
        movie['tmdb_id']=movie['tmdb_id'] or await tmdb_service_module.match_kmrd(request,movie)
        if movie['tmdb_id']:
            candidates=await checked_tmdb_trailers(request,movie,await movie_metadata_module.details(request,movie['tmdb_id']),excluded)
    except HTTPException:
        pass
    try:
        candidates=await asyncio.wait_for(choose_trailers(request,movie,candidates,excluded),timeout=35)
    except (HTTPException,asyncio.TimeoutError):
        if not candidates:return {'source':'KMRD','kmrd_movie_id':movie_id,'trailers':[],'status':'unavailable'}
    return {'source':'KMRD','kmrd_movie_id':movie_id,'trailers':candidates,'status':'ok' if candidates else 'empty'}
