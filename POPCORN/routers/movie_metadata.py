"""Legacy TMDB metadata and artwork endpoints; shared enrichment helpers."""
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Request
from providers import imdb_for
from youtube_trailers import ranked_unique
from core import config as config_module
from services import tmdb_service as tmdb_service_module

router = APIRouter()

@router.get('/api/movies/{tmdb_id}')
async def details(request: Request, tmdb_id: int):
    tmdb_service_module.validate_id(tmdb_id)
    warnings=[]
    data,error=await tmdb_service_module.get_tmdb_or_error(request,tmdb_id,warnings,language='ko-KR',append_to_response='credits,videos,images',include_image_language='ko,en,null')
    overview=data.get('overview') or None
    video_list=tmdb_service_module.trailers(data)
    overview_language='ko-KR' if overview else None
    if data and (not overview or not any(v.get('official') and v.get('language')=='ko' and v.get('type')=='Trailer' for v in video_list)):
        try:
            fallback=await tmdb_service_module.tmdb(request,f'/movie/{tmdb_id}',language='en-US',append_to_response='videos')
            if not overview and fallback.get('overview'):
                overview=fallback['overview']; overview_language='en-US'
            if fallback.get('id') in (None,tmdb_id): video_list=ranked_unique(video_list+tmdb_service_module.trailers(fallback))
        except HTTPException as exc: warnings.append(f'English fallback unavailable (HTTP {exc.status_code}).')
    if data and not any(v.get('official') and v.get('language')=='ko' and v.get('type')=='Trailer' for v in video_list) and data.get('original_language') not in (None,'','ko','en'):
        try:
            original=await tmdb_service_module.tmdb(request,f'/movie/{tmdb_id}',language=data['original_language'],append_to_response='videos')
            if original.get('id') in (None,tmdb_id): video_list=ranked_unique(video_list+tmdb_service_module.trailers(original))
        except HTTPException: pass
    credits=data.get('credits') or {}
    cast=[tmdb_service_module.person(p,True) for p in credits.get('cast',[])]
    crew=[tmdb_service_module.person(p) for p in credits.get('crew',[])]
    result={'tmdb_id':tmdb_id,'title':data.get('title'),'original_title':data.get('original_title'),'release_date':data.get('release_date') or None,'original_language':data.get('original_language'),'runtime_minutes':data.get('runtime') or None,'genres':[x.get('name') for x in data.get('genres',[])],'production_countries':data.get('production_countries',[]),'overview':overview,'overview_language':overview_language,'poster_url':tmdb_service_module.select_image(data,'posters','w500'),'backdrop_url':tmdb_service_module.select_image(data,'backdrops','w1280'),'trailers':video_list,'cast':cast,'directors':[p for p in crew if p['job']=='Director'],'crew':crew}
    fields=['title','original_title','release_date','runtime_minutes','genres','production_countries','overview','poster_url','cast','directors','crew']
    sources={k:'TMDB' for k,v in result.items() if v and k!='tmdb_id'}
    extra=None
    if not data or any(not result[k] for k in fields):
        extra=await tmdb_service_module.omdb_fallback(request,tmdb_id,data,warnings)
        if extra:
            for k in fields:
                if not result[k] and extra.get(k):
                    result[k]=extra[k]; sources[k]='OMDb'
                    if k=='overview': result['overview_language']=extra['overview_language']; sources['overview_language']='OMDb'
    if not data and not extra: tmdb_service_module.unavailable(error,warnings)
    result.update(source='TMDB + OMDb' if data and 'OMDb' in sources.values() else 'TMDB' if data else 'OMDb',field_sources=sources,imdb_id=imdb_for(tmdb_id,data),warnings=warnings,attribution='This product uses the TMDB API but is not endorsed or certified by TMDB. OMDb data: CC BY-NC 4.0.')
    return result


@router.get('/api/movies/{tmdb_id}/artwork')
async def artwork(request: Request, tmdb_id: int):
    tmdb_service_module.validate_id(tmdb_id)
    warnings=[]
    data,error=await tmdb_service_module.get_tmdb_or_error(request,tmdb_id,warnings,language='ko-KR',append_to_response='images',include_image_language='ko,en,null')
    poster=tmdb_service_module.select_image(data,'posters','w500')
    extra=None
    if not poster: extra=await tmdb_service_module.omdb_fallback(request,tmdb_id,data,warnings)
    if not data and not extra: tmdb_service_module.unavailable(error,warnings)
    extra=extra or {}
    return {'source':'TMDB + OMDb' if data and extra else 'TMDB' if data else 'OMDb','tmdb_id':tmdb_id,'title':data.get('title') or extra.get('title'),'original_title':data.get('original_title') or extra.get('original_title'),'release_date':data.get('release_date') or extra.get('release_date'),'poster_url':poster or extra.get('poster_url'),'poster_source':'TMDB' if poster else 'OMDb' if extra.get('poster_url') else None,'backdrop_url':tmdb_service_module.select_image(data,'backdrops','w1280'),'warnings':warnings}


@router.get('/api/movies/{tmdb_id}/poster-fallback')
async def poster_fallback(request: Request, tmdb_id: int):
    tmdb_service_module.validate_id(tmdb_id)
    warnings=[]
    data={}
    # For non-demo IDs, only use the IMDb ID from the matching TMDB record.
    if any(config_module.credentials()):
        data,_=await tmdb_service_module.get_tmdb_or_error(request,tmdb_id,warnings,language='ko-KR',append_to_response='images',include_image_language='ko,en,null')
    extra=await tmdb_service_module.omdb_fallback(request,tmdb_id,data,warnings)
    return {'tmdb_id':tmdb_id,'poster_url':(extra or {}).get('poster_url'),'poster_source':'OMDb' if (extra or {}).get('poster_url') else None,'warnings':warnings}
