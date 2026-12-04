"""OMDb metadata fallback; no ratings or certification imported."""
import asyncio
import os
import re
import time
from collections import OrderedDict
from urllib.parse import urlsplit
import httpx
from fastapi import HTTPException

# IDs for the twelve existing UI demo films only. For other movies use TMDB's IMDb ID.
DEMO_IMDB = dict(zip(
    [693134,872585,27205,157336,496243,313369,286217,329865,49047,244786,475557,372058],
    ['tt15239678','tt15398776','tt1375666','tt0816692','tt6751668','tt3783958','tt3659388','tt2543164','tt1454468','tt2582802','tt7286456','tt5311514']))
POSTER_HOSTS = {'m.media-amazon.com','images-na.ssl-images-amazon.com','ia.media-imdb.com','images-amazon.com','images-eu.ssl-images-amazon.com','images.imdb.com','image.tmdb.org'}

def omdb_key():
    return os.getenv('OMDB_API_KEY','').strip()

def text(v):
    return v.strip() if isinstance(v,str) and v.strip() and v.strip().upper() != 'N/A' else None

def imdb_for(id, data=None):
    data=data or {}
    value=text(data.get('imdb_id')) or text((data.get('external_ids') or {}).get('imdb_id'))
    known=DEMO_IMDB.get(id)
    if value and known and value != known:
        return None  # conflicting identifiers; do not guess
    value=value or known
    return value if value and re.fullmatch(r'tt\d{7,12}',value) else None

def poster_url(v):
    try:
        p=urlsplit(text(v) or '')
        if p.scheme=='https' and p.hostname in POSTER_HOSTS and not p.username and not p.password and p.port in (None,443) and p.path:
            return v.strip()
    except ValueError:
        pass
    return None

class Cache:
    def __init__(self, ttl=1800, limit=512):
        self.ttl=ttl; self.limit=limit; self.values=OrderedDict(); self.pending={}
    async def get(self,key,loader):
        now=time.monotonic()
        if key in self.values:
            until,data=self.values[key]
            if until>now:
                self.values.move_to_end(key); return data
            del self.values[key]
        if key not in self.pending:
            async def run():
                try:
                    data=await loader()
                    self.values[key]=(time.monotonic()+self.ttl,data)
                    while len(self.values)>self.limit: self.values.popitem(last=False)
                    return data
                finally:
                    self.pending.pop(key,None)
            self.pending[key]=asyncio.create_task(run())
        return await asyncio.shield(self.pending[key])

async def omdb(request, imdb_id):
    key=omdb_key()
    if not key: raise HTTPException(503,'OMDb credentials are not configured.')
    async def fetch():
        try:
            r=await request.app.state.omdb_client.get('/',params={'apikey':key,'i':imdb_id,'plot':'full','r':'json','type':'movie'})
        except httpx.RequestError:
            raise HTTPException(502,'OMDb connection failed.') from None
        if r.status_code in (401,403): raise HTTPException(502,'OMDb authentication failed. Check key activation.')
        if r.status_code==429: raise HTTPException(429,'OMDb request limit reached.')
        if r.status_code!=200: raise HTTPException(502,'OMDb returned an unexpected response.')
        try: d=r.json()
        except ValueError: raise HTTPException(502,'OMDb returned invalid JSON.') from None
        if not isinstance(d,dict): raise HTTPException(502,'OMDb returned unexpected JSON.')
        if d.get('Response')!='True':
            msg=str(d.get('Error','')).lower()
            if 'limit' in msg: raise HTTPException(429,'OMDb request limit reached.')
            if 'key' in msg or 'unauthor' in msg: raise HTTPException(502,'OMDb authentication failed. Check key activation.')
            if 'not found' in msg: raise HTTPException(404,'OMDb movie not found.')
            raise HTTPException(502,'OMDb lookup failed.')
        if d.get('imdbID')!=imdb_id or d.get('Type')!='movie': raise HTTPException(502,'OMDb returned a different movie identity.')
        return d
    return await request.app.state.omdb_cache.get(imdb_id,fetch)

def names(v, role=None):
    return [{'name':n.strip(),'original_name':n.strip(),'profile_url':None,**({'job':role,'department':'Directing' if role=='Director' else 'Writing'} if role else {'character':None})} for n in (text(v) or '').split(',') if n.strip()]

def normalized(d):
    runtime=re.fullmatch(r'(\d+)\s*min',text(d.get('Runtime')) or '',re.I)
    year=text(d.get('Year'))
    return {'title':text(d.get('Title')),'original_title':text(d.get('Title')),'release_date':year if year and re.fullmatch(r'\d{4}',year) else None,'runtime_minutes':int(runtime.group(1)) if runtime else None,'genres':[x.strip() for x in (text(d.get('Genre')) or '').split(',') if x.strip()], 'production_countries':[{'name':x.strip()} for x in (text(d.get('Country')) or '').split(',') if x.strip()], 'overview':text(d.get('Plot')),'overview_language':'en-US' if text(d.get('Plot')) else None,'poster_url':poster_url(d.get('Poster')),'cast':names(d.get('Actors')),'directors':names(d.get('Director'),'Director'),'crew':names(d.get('Director'),'Director')+names(d.get('Writer'),'Writer')}
