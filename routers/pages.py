"""HTML pages and cache policy."""
from fastapi import APIRouter
from fastapi.responses import FileResponse, RedirectResponse
from core import config as config_module

router = APIRouter()

async def frontend_cache_policy(request, call_next):
    response = await call_next(request)
    if request.url.path in ('/', '/test', '/api/health') or (request.url.path.startswith('/assets/') and request.url.path.endswith(('.html', '.js', '.css'))):
        response.headers['Cache-Control'] = 'no-store, max-age=0'
        response.headers['X-Popcorn-Version'] = request.app.version
    return response


@router.get('/', include_in_schema=False)
async def ui():
    return RedirectResponse('/assets/login.html', status_code=307)


@router.get('/test', include_in_schema=False)
async def ui_test():
    return FileResponse(config_module.FRONTEND / 'test.html')
