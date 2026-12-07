"""Shared external metadata and KMRD-to-TMDB identity matching."""
from fastapi import HTTPException
from kmrd_reader import norm
from providers import imdb_for
from providers import normalized
from providers import omdb
from providers import omdb_key
import httpx
from core import config as config_module



async def tmdb(request, path, **params):
    if not any(config_module.credentials()):
        raise HTTPException(503, 'TMDB credentials are not configured. See .env.example.')
    return await request.app.state.tmdb_cache.get((path,tuple(sorted(params.items()))),lambda: _tmdb(request,path,**params))


async def _tmdb(request, path, **params):
    token, key = config_module.credentials()
    if not (token or key):
        raise HTTPException(503, 'TMDB credentials are not configured. See .env.example.')
    headers = {'Accept': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    else:
        params['api_key'] = key
    try:
        response = await request.app.state.client.get(path, params=params, headers=headers)
    except httpx.RequestError:
        raise HTTPException(502, 'TMDB connection failed. Try again later.')
    if response.status_code == 404:
        raise HTTPException(404, 'TMDB movie not found.')
    if response.status_code == 429:
        retry = response.headers.get('Retry-After')
        raise HTTPException(429, 'TMDB rate limit reached.', headers={'Retry-After': retry} if retry else None)
    if response.status_code in (401, 403):
        raise HTTPException(502, 'TMDB authentication failed. Check the server credentials.')
    if response.status_code != 200:
        raise HTTPException(502, 'TMDB returned an unexpected response.')
    try:
        data = response.json()
    except ValueError:
        raise HTTPException(502, 'TMDB returned invalid JSON.')
    if not isinstance(data, dict):
        raise HTTPException(502, 'TMDB returned an unexpected JSON structure.')
    return data


def image_url(path, size):
    return f'{config_module.IMAGE_BASE}/{size}{path}' if isinstance(path, str) and path.startswith('/') and not path.startswith('//') else None


def select_image(data, kind, size):
    direct = data.get('poster_path' if kind == 'posters' else 'backdrop_path')
    if direct:
        return image_url(direct, size)
    items = (data.get('images') or {}).get(kind) or []
    preferred = {'ko': 0, 'en': 1, None: 2}
    items = sorted(items, key=lambda x: (preferred.get(x.get('iso_639_1'), 3), -(x.get('vote_average') or 0)))
    return next((url for x in items if (url := image_url(x.get('file_path'), size))), None)


def candidate(m):
    return {'tmdb_id': m.get('id'), 'title': m.get('title'), 'original_title': m.get('original_title'),
            'release_date': m.get('release_date') or None, 'original_language': m.get('original_language'),
            'poster_url': image_url(m.get('poster_path'), 'w500')}


def person(p, is_cast=False):
    return {'tmdb_person_id': p.get('id'), 'name': p.get('name'), 'original_name': p.get('original_name'),
            'profile_url': image_url(p.get('profile_path'), 'w185'),
            **({'character': p.get('character'), 'order': p.get('order')} if is_cast else
               {'department': p.get('department'), 'job': p.get('job')})}


def trailers(data):
    videos = (data.get('videos') or {}).get('results') or []
    out = []
    for v in videos:
        k = v.get('key')
        if v.get('site') != 'YouTube' or v.get('type') not in ('Trailer', 'Teaser') or not isinstance(k,str) or len(k)!=11 or not all(c.isascii() and (c.isalnum() or c in '_-') for c in k):
            continue
        out.append({'title': v.get('name'), 'type': v.get('type'), 'language': v.get('iso_639_1'), 'country': v.get('iso_3166_1'), 'official': bool(v.get('official')), 'source':'TMDB', 'youtube_id': k, 'url': f'https://www.youtube.com/watch?v={k}', 'embed_url': f'https://www.youtube-nocookie.com/embed/{k}'})
    return sorted(out, key=lambda x:(not x['official'], x['language']!='ko', x['type'] != 'Trailer'))


def validate_id(tmdb_id):
    if not 0 < tmdb_id <= 2147483647: raise HTTPException(422,'Invalid TMDB movie ID.')


async def omdb_fallback(request, tmdb_id, data, warnings):
    if not omdb_key(): return None
    imdb_id=imdb_for(tmdb_id,data)
    if not imdb_id:
        warnings.append('OMDb skipped: verified IMDb ID unavailable or conflicting.')
        return None
    try: return normalized(await omdb(request,imdb_id))
    except HTTPException as exc:
        warnings.append(f'OMDb: {exc.detail} (HTTP {exc.status_code})')
        return None


async def get_tmdb_or_error(request, id, warnings, **params):
    try:
        data=await tmdb(request,f'/movie/{id}',**params)
        if data.get('id') is not None and data['id']!=id: raise HTTPException(502,'TMDB movie identity mismatch.')
        return data,None
    except HTTPException as exc:
        warnings.append(f'TMDB: {exc.detail} (HTTP {exc.status_code})')
        return {},exc


def unavailable(error,warnings):
    if error and not omdb_key(): raise error
    raise HTTPException(502 if any(config_module.credentials()) or omdb_key() else 503,'; '.join(warnings) or 'No configured metadata provider.')


async def match_kmrd(request, movie):
    # Exact normalized title + exact year; ambiguous or unknown identities remain blank.
    year=movie.get('year',''); names={norm(movie.get('title','')),norm(movie.get('original_title',''))}-{''}
    if not any(config_module.credentials()) or not year.isdigit() or not names:return None
    matches={}
    for title in dict.fromkeys([movie.get('original_title'),movie.get('title')]):
        if not title:continue
        d=await tmdb(request,'/search/movie',query=title,language='ko-KR',include_adult='true',primary_release_year=int(year),page=1)
        # Do not assert uniqueness if remaining pages are unexamined.
        if d.get('total_pages',1)>1:return None
        for r in d.get('results',[]):
            if str(r.get('release_date',''))[:4]==year and names & {norm(r.get('title','')),norm(r.get('original_title',''))}:
                if isinstance(r.get('id'),int):matches[r['id']]=r
    if len(matches)!=1:return None
    return next(iter(matches))
