"""Allowlisted image proxy."""
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from fastapi.responses import Response
from providers import POSTER_HOSTS
from urllib.parse import urlsplit
import httpx

router = APIRouter()
IMAGE_HOSTS = POSTER_HOSTS | {'upload.wikimedia.org'}
MAX_IMAGE_BYTES = 8 * 1024 * 1024

@router.get('/api/images/proxy', include_in_schema=False)
async def image_proxy(request: Request, url: str = Query(max_length=2048)):
    try:
        p = urlsplit(url)
        valid = (p.scheme == 'https' and p.hostname in IMAGE_HOSTS and
                 not p.username and not p.password and p.port in (None, 443) and
                 p.path.startswith('/') and not p.path.startswith('//') and
                 not p.query and not p.fragment)
    except ValueError:
        valid = False
    if not valid:
        raise HTTPException(400, 'Unsupported image URL.')
    try:
        async with request.app.state.image_client.stream('GET', url, headers={'Accept':'image/*','User-Agent':'POPCORN-Educational-Prototype/1.0.22'}) as r:
            if r.status_code != 200:
                raise HTTPException(502, 'Image CDN response failed.')
            mime = r.headers.get('content-type','').split(';')[0].strip().lower()
            if mime not in {'image/jpeg','image/png','image/webp','image/gif','image/avif'}:
                raise HTTPException(502, 'CDN did not return a supported image.')
            chunks = bytearray()
            async for chunk in r.aiter_bytes():
                chunks.extend(chunk)
                if len(chunks) > MAX_IMAGE_BYTES:
                    raise HTTPException(502, 'Image exceeds size limit.')
            return Response(bytes(chunks), media_type=mime, headers={'Cache-Control':'private, max-age=300','X-Content-Type-Options':'nosniff'})
    except httpx.HTTPError:
        raise HTTPException(502, 'Server could not reach image CDN.') from None
