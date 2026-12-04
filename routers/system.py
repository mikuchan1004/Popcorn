"""Health and provider diagnostics."""
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Request
from providers import omdb
from providers import omdb_key
from providers import poster_url
from youtube_trailers import diagnostic as youtube_diagnostic
from youtube_trailers import youtube_key
import asyncio
from core import config as config_module
from services import tmdb_service as tmdb_service_module

router = APIRouter()

@router.get('/api/health')
async def health(request: Request):
    configured={'TMDB':any(config_module.credentials()),'OMDb':bool(omdb_key()),'YouTube':bool(youtube_key())}
    return {'status':'ok','version':request.app.version,'provider':'TMDB + OMDb + YouTube','credentials_configured':any(configured.values()),'providers':{k:{'configured':v} for k,v in configured.items()},'live_connection_verified':False,'env_file_exists':config_module.ENV_FILE.is_file(),'env_txt_detected':(config_module.ROOT / '.env.txt').is_file(),'launch_command':'python main.py'}


@router.get('/api/providers/check')
async def provider_check(request: Request):
    async def check(name, enabled, call):
        if not enabled: return {'provider':name,'status':'not_configured'}
        try:
            d=await call()
            url=tmdb_service_module.select_image(d,'posters','w500') if name=='TMDB' else poster_url(d.get('Poster'))
            return {'provider':name,'status':'ok','poster_url':url,'poster_available':bool(url)}
        except HTTPException as exc:
            return {'provider':name,'status':'error','http_status':exc.status_code,'detail':exc.detail}
    return {'providers':await asyncio.gather(check('TMDB',any(config_module.credentials()),lambda:tmdb_service_module.tmdb(request,'/movie/157336',language='ko-KR')),check('OMDb',bool(omdb_key()),lambda:omdb(request,'tt0816692')),youtube_diagnostic(request)),'note':'Metadata and URL only; browser image delivery is separate.'}
