"""Resolve profile photos by verified TMDB person IDs, never by name alone."""
from urllib.parse import urlsplit, unquote
import httpx
from fastapi import HTTPException

HEADERS = {'User-Agent': 'POPCORN-Educational-Prototype/0.5 (movie profile photo lookup)', 'Accept': 'application/json'}

def safe_commons_url(value, host):
    try:
        p=urlsplit(value or '')
        return value if p.scheme=='https' and p.hostname==host and not p.username and not p.password and p.port in (None,443) else None
    except ValueError:
        return None

async def commons_profile(client, person_id):
    # P4985 is the external identifier for a TMDB person, P18 is an image.
    query = f'''SELECT DISTINCT ?person ?image WHERE {{ ?person wdt:P4985 "{int(person_id)}"; wdt:P31 wd:Q5. OPTIONAL {{ ?person wdt:P18 ?image. }} }} LIMIT 10'''
    try:
        r=await client.get('https://query.wikidata.org/sparql',params={'query':query,'format':'json'},headers=HEADERS)
        r.raise_for_status()
        rows=r.json()['results']['bindings']
        people={row['person']['value'] for row in rows}
        if len(people)!=1: return None
        for row in rows:
            raw=row.get('image',{}).get('value','')
            parsed=urlsplit(raw)
            if parsed.hostname!='commons.wikimedia.org' or '/Special:FilePath/' not in parsed.path: continue
            filename=unquote(parsed.path.split('/Special:FilePath/',1)[1])
            if not filename: continue
            response=await client.get('https://commons.wikimedia.org/w/api.php',params={'action':'query','titles':'File:'+filename,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':240,'format':'json','formatversion':2},headers=HEADERS)
            response.raise_for_status()
            for page in response.json().get('query',{}).get('pages',[]):
                info=(page.get('imageinfo') or [{}])[0]
                url=safe_commons_url(info.get('thumburl') or info.get('url'),'upload.wikimedia.org')
                credit=safe_commons_url(info.get('descriptionurl'),'commons.wikimedia.org')
                license_name=(info.get('extmetadata') or {}).get('LicenseShortName',{}).get('value','')
                if url and credit and license_name:
                    return {'profile_url':url,'source':'Wikimedia Commons','credit_url':credit,'license':license_name}
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return None
