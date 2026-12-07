"""YouTube Data API v3 fallback for a KMRD film, never a catalog source."""
import asyncio
import html
import os
import re
import time
import unicodedata
import httpx
from fastapi import HTTPException

ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
# Recognise trailer numbering without treating a film sequel number as decoration.
ORDINAL = r'(?:[1-9]\d?\s*차|(?:첫|두|세|네|다섯|여섯|일곱|여덟|아홉)\s*번\s*째|(?:첫|두|세|네)\s*번째|\b(?:first|second|third|fourth)\b)'
MARKER = re.compile(r'(?i)(?:(?:\bofficial\b|\bmain\b|\bfinal\b|공식|메인|최종|본|'+ORDINAL+r')\s*)*(?:\b(?:trailer|teaser)\b|예고편|티[저져](?:\s*영상)?|公式(?:予告|トレーラー)|予告編)(?:\s*(?:#\s*\d{1,2}|'+ORDINAL+r'))?')
OFFICIAL = re.compile(r'(?i)\bofficial\b|공식|공개\s*예고편|메인\s*예고편|公式')
BAD = re.compile(r'(?i)\b(?:fan[ -]?(?:made|edit|trailer)|concept|reaction|review|recap|explained|parody|fake|ai[ -]generated|full movie|gameplay)\b|리뷰|리액션|팬메이드|팬\s*제작|가짜|요약|패러디|결말|해석|예고편\s*분석|영화\s*리뷰|非公式|비공식|unofficial')
YEAR = re.compile(r'(?<!\d)(18\d{2}|19\d{2}|20\d{2}|21\d{2})(?!\d)')
VARIANTS = {
    'encore':r'앙코르|앵콜|\bencore\b',
    'extended':r'확장판|확장본|\bextended(?:\s+(?:cut|edition|version))?\b',
    'director':r'감독판|디렉터스\s*컷|\bdirector[’\']?s\s+cut\b',
    'remaster':r'리마스터|\bremaster(?:ed)?\b',
    'rerelease':r'재개봉|\bre[ -]?release\b',
    'special':r'특별판|스페셜\s*에디션|\bspecial\s+edition\b',
    'uncut':r'무삭제판|무삭제|\buncut\b',
}
EDGE = ' \t\n-–—|:·[](){}<>〈〉《》「」『』“”"\'!'
LOCALE = re.compile(r'(?i)(?:한국어|한글|한국어판|국내|한국|Korean)\s*(?:자막(?:판)?|더빙(?:판)?|sub(?:titles?)?|dub(?:bed)?)|(?:한글자막|한국어자막|한국어더빙|국내판)|\b(?:Korean\s+subtitled|Korean\s+version)\b')


def variant_flags(title):
    return {k for k,p in VARIANTS.items() if re.search(p, str(title or ''), re.I)}


def exact_names(movie):
    titles = [str(movie.get(k) or '').strip() for k in ('title','original_title')]
    titles = [t for t in titles if norm(t) not in ('','unknown','nr','nan','none','미확인','제목미확인')]
    # If one alias identifies a special cut, an alias that omits that cut cannot identify it.
    flags = set().union(*(variant_flags(t) for t in titles))
    return [t for t in titles if variant_flags(t) == flags]


def strip_title(s, year):
    """Remove only outer formatting and trailer decorations, never arbitrary subtitles."""
    s = s.strip(EDGE)
    if year:
        # Strip a standalone year at an edge, never a number embedded in a film title.
        s = re.sub(r'\s*[\[(]'+re.escape(year)+r'(?:[\])])?\s*$', '', s).strip(EDGE)
        s = re.sub(r'\s+'+re.escape(year)+r'\s*$', '', s).strip(EDGE)
    # A language label is allowed only as a suffix explicitly separated from the title.
    for m in reversed(list(LOCALE.finditer(s))):
        if not s[m.end():].strip(EDGE) and m.start()>0 and s[m.start()-1] in EDGE:
            s=s[:m.start()].strip(EDGE)
            break
    return s


# Only recognisable promotional text is discarded; arbitrary suffixes remain a mismatch.
PROMO = re.compile(r'(?i)(?:올\s*해|금년|역대)\s*(?:최고(?:의)?|최다)\s*조회\s*수|(?:\d{1,2}\s*월\s*(?:\d{1,2}\s*일\s*)?|\d{1,2}[./-]\d{1,2}\s*)?(?:대\s*개봉|개봉\s*(?:예정|확정)|개봉)|\b(?:coming soon|in cinemas|in theaters|now showing)\b')
BRACKETED = re.compile(r'\[([^\[\]]+)\]|〈([^〈〉]+)〉|《([^《》]+)》|<([^<>]+)>|「([^「」]+)」|『([^『』]+)』|“([^“”]+)”|"([^"\n]+)"')


def decoration_only(s, year):
    s=LOCALE.sub('', s)
    s=PROMO.sub('',s)
    s=re.sub(r'(?i)'+ORDINAL+r'|\bofficial\b|공식|메인|최종|공개|영화(?=\s|$)|\b(?:HD|4K|UHD|1080p)\b', '', s)
    if year: s=re.sub(r'(?<!\d)'+re.escape(year)+r'(?!\d)', '', s)
    return not s.strip(EDGE)


def year_evidence(snippet, year, years, trusted_film):
    if years-{year}:return False
    if trusted_film or year in years:return True
    description=html.unescape(str(snippet.get('description') or ''))[:1200]
    if year in YEAR.findall(description):return True
    # The original release campaign may omit the year in the video title/description.
    # Publication close to release is weaker evidence, never overrides an explicit mismatch.
    published=str(snippet.get('publishedAt') or '')
    return bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}.*',published) and (published[:4]==year or (published[:4]==str(int(year)-1) and published[5:7] in ('10','11','12')))) if year and year.isdigit() else False


def korean_video(title, snippet=None):
    snippet=snippet or {}
    return bool(re.search(r'[가-힣]',title) and (re.search(r'예고편|티저',title) or LOCALE.search(title))) or str(snippet.get('defaultAudioLanguage') or '').lower().split('-')[0]=='ko' or str(snippet.get('defaultLanguage') or '').lower().split('-')[0]=='ko'


def match(snippet, names, year, *, trusted_film=False, official=False):
    title = html.unescape(str(snippet.get('title') or ''))
    description = html.unescape(str(snippet.get('description') or ''))
    if BAD.search(title) or (not trusted_film and re.search(r'(?i)fan[ -]made|concept trailer|팬메이드|팬\s*제작|비공식|unofficial',description[:300])) or not MARKER.search(title):
        return None
    # The film-name segment must still match in full. Only controlled trailer labels
    # and release publicity may surround it; don't fall back to substring matching.
    for marker in MARKER.finditer(title):
        left,right=title[:marker.start()],title[marker.end():]
        candidates=[]
        for film,other in ((left,right),(right,left)):
            if not decoration_only(other,year):continue
            full=norm(film.strip(EDGE)); cleaned=norm(strip_title(film,year))
            if cleaned not in names:
                cleaned=norm(strip_title(re.sub(r'^(?:영화|movie|film)\s+', '',film.strip(EDGE),flags=re.I),year))
            if full in names:
                candidates.append((film,set(YEAR.findall(other))))
            elif cleaned in names:
                candidates.append((film,(set(YEAR.findall(film))-set(YEAR.findall(cleaned))) | set(YEAR.findall(other))))
        # A clearly delimited complete title is safe only when the rest is known publicity.
        # This handles e.g. "올 해 최고의 조회수! [변호인] 두번째 공식 예고편! 12월 19일 대개봉!".
        for bracket in BRACKETED.finditer(title):
            if bracket.start()<marker.end() and marker.start()<bracket.end():continue
            film=next(x for x in bracket.groups() if x is not None)
            if norm(film) not in names and norm(strip_title(film,year)) not in names:continue
            outside=title[:bracket.start()]+' '+title[bracket.end():]
            # Remove the specific marker only; other text must be recognised decoration.
            outside=MARKER.sub('',outside,count=1)
            if not decoration_only(outside,year):continue
            years=(set(YEAR.findall(film))-set(YEAR.findall(norm(strip_title(film,year))))) | set(YEAR.findall(outside))
            candidates.append((film,years))
        for film,years in candidates:
            if not year_evidence(snippet,year,years,trusted_film):continue
            # For search results without an official claim, require original-release evidence.
            # Never label an unverified uploader as official.
            if not (official or OFFICIAL.search(title) or trusted_film or year in years or str(snippet.get('publishedAt') or '')[:4]==year):continue
            return ('Teaser' if re.search(r'(?i)teaser|티[저져]',marker.group()) else 'Trailer',korean_video(title,snippet),year in years)
    return None


def trailer_rank(item):
    return (item.get('language')!='ko' and item.get('country')!='KR',item.get('type')!='Trailer',item.get('official') is not True,item.get('source')!='TMDB')


def ranked_unique(items, excluded=()):
    seen=set(excluded); out=[]
    for item in sorted(items,key=trailer_rank):
        vid=item.get('youtube_id')
        if isinstance(vid,str) and ID.fullmatch(vid) and vid not in seen:
            seen.add(vid);out.append(item)
    return out


def korean_main(items):
    return any(x.get('language')=='ko' and x.get('type')=='Trailer' for x in items)


def youtube_key():
    return os.getenv('YOUTUBE_API_KEY', '').strip()


def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKC', html.unescape(str(s or ''))).casefold() if c.isalnum())


async def api(request, endpoint, **params):
    if not youtube_key():
        raise HTTPException(503, 'YouTube API key is not configured.')
    try:
        response = await request.app.state.youtube_client.get(endpoint, params={**params, 'key': youtube_key()})
    except httpx.RequestError:
        raise HTTPException(502, 'YouTube connection failed.') from None
    if response.status_code in (403, 429):
        raise HTTPException(response.status_code, 'YouTube API access or quota limit. Check key restrictions and quota.')
    if response.status_code != 200:
        raise HTTPException(502, 'YouTube API request failed. Check key configuration.')
    try:
        data = response.json()
    except ValueError:
        raise HTTPException(502, 'YouTube returned invalid JSON.') from None
    if not isinstance(data, dict) or not isinstance(data.get('items'), list):
        raise HTTPException(502, 'YouTube returned an unexpected response.')
    return data['items']


def playable(video):
    status = video.get('status') or {}
    content = video.get('contentDetails') or {}
    region = content.get('regionRestriction') or {}
    return (status.get('privacyStatus') == 'public' and status.get('embeddable') is True
            and status.get('uploadStatus') == 'processed'
            and 'KR' not in region.get('blocked', [])
            and ('allowed' not in region or 'KR' in region['allowed'])
            and (content.get('contentRating') or {}).get('ytRating') != 'ytAgeRestricted')


async def search_language(request,movie,lang):
    if not youtube_key():return []
    year=str(movie.get('year') or '')
    if not re.fullmatch(r'(?:18|19|20|21)\d{2}',year):return []
    titles=exact_names(movie); names={norm(t) for t in titles}
    if not names:return []
    title=titles[0] if lang=='ko' else titles[-1]
    suffix='예고편' if lang=='ko' else 'trailer'
    # Quotes improve retrieval, but only the exact-title validation admits a candidate.
    q=f'"{title}" {suffix}'
    state=request.app.state
    async def search():
        async with state.youtube_gate:
            if time.monotonic()<state.youtube_retry_at:
                raise HTTPException(429,'YouTube temporarily paused after an access or quota error.')
            try:
                results=await api(request,'/search',part='snippet',type='video',q=q,maxResults=25,regionCode='KR',relevanceLanguage=lang,videoEmbeddable='true',videoSyndicated='true',safeSearch='moderate')
                ids=[]
                for r in results:
                    vid=(r.get('id') or {}).get('videoId')
                    if isinstance(vid,str) and ID.fullmatch(vid) and vid not in ids:ids.append(vid)
                if not ids:return []
                videos=await api(request,'/videos',part='snippet,status,contentDetails',id=','.join(ids))
                ranked=[]
                for video in videos:
                    vid=video.get('id');snippet=video.get('snippet') or {}
                    result=match(snippet,names,year)
                    if vid not in ids or not result or not playable(video):continue
                    kind,korean,explicit_year=result
                    ranked.append(((not korean,kind!='Trailer',not bool(OFFICIAL.search(str(snippet.get('title') or ''))),not explicit_year,ids.index(vid)),{'title':html.unescape(snippet.get('title') or ''),'type':kind,'language':'ko' if korean else snippet.get('defaultAudioLanguage'),'official':False,'official_claim':bool(OFFICIAL.search(str(snippet.get('title') or ''))),'source':'YouTube','youtube_id':vid,'url':f'https://www.youtube.com/watch?v={vid}','embed_url':f'https://www.youtube-nocookie.com/embed/{vid}'}))
                return [x[1] for x in sorted(ranked,key=lambda x:x[0])]
            except HTTPException as exc:
                if exc.status_code in (403,429):state.youtube_retry_at=time.monotonic()+900
                elif exc.status_code==502:state.youtube_retry_at=time.monotonic()+60
                raise
    return await state.youtube_cache.get(('relaxed-kr-v3',movie['kmrd_movie_id'],tuple(titles),year,lang),search)


async def verified_tmdb(request,movie,metadata,excluded=()):
    """Trust video records attached to the already matched TMDB movie ID.

    Do not require the video label to contain the movie name, or spend YouTube
    quota to revalidate TMDB's labels. Player errors drive fallback instead.
    """
    if not movie.get('tmdb_id') or metadata.get('tmdb_id') not in (None,movie['tmdb_id']):return []
    year=str(movie.get('year') or '')
    names={norm(t) for t in exact_names(movie)}
    meta_names={norm(metadata.get(k)) for k in ('title','original_title')}-{''}
    meta_year=str(metadata.get('release_date') or '')[:4]
    if (meta_names and not names & meta_names) or (re.fullmatch(r'(?:18|19|20|21)\d{2}',year) and meta_year and meta_year!=year):return []
    local=str(movie.get('title') or ''); other=str(metadata.get('title') or '')
    if other and variant_flags(local)!=variant_flags(other) and (variant_flags(local) or variant_flags(other)):return []
    out=[]
    for v in ranked_unique(metadata.get('trailers') or [],excluded):
        if v.get('type') not in ('Trailer','Teaser') or v.get('source','TMDB')!='TMDB':continue
        if BAD.search(str(v.get('title') or '')):continue
        out.append(dict(v,source='TMDB'))
    return ranked_unique(out)


async def choose(request,movie,tmdb_items,excluded=()):
    """Any eligible TMDB candidate wins; YouTube is a fallback only."""
    items=ranked_unique(tmdb_items,excluded)
    if items or not youtube_key():return items
    ko=await search_language(request,movie,'ko')
    items=ranked_unique(ko,excluded)
    if not items:
        en=await search_language(request,movie,'en')
        items=ranked_unique(en,excluded)
    return items


async def fallback(request,movie):
    return await choose(request,movie,[])


async def diagnostic(request):
    if not youtube_key(): return {'provider':'YouTube','status':'not_configured'}
    try:
        # videos.list is cheaper than search; no user search quota spent on diagnostics.
        await api(request, '/videos', part='id', id='zSWdZVtXT7E')
        return {'provider':'YouTube','status':'ok','detail':'videos.list 인증 성공 (검색 할당량 별도)'}
    except HTTPException as exc:
        return {'provider':'YouTube','status':'error','http_status':exc.status_code,'detail':exc.detail}
