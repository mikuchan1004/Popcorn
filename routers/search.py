"""Movie/person search and genre filtering (shared list endpoint)."""
from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from kmrd_reader import get_catalog
from services import tmdb_service as tmdb_service_module

router = APIRouter()

@router.get('/api/movies/lookup')
async def lookup(request: Request, title: str = Query(min_length=1,max_length=300), year: int | None = Query(default=None,ge=1800,le=2200), page: int=Query(default=1,ge=1,le=500)):
    title = title.strip()
    if not title:
        raise HTTPException(422, 'Title must not be blank.')
    params = {'query':title, 'language':'ko-KR', 'include_adult':'false', 'page':page}
    if year is not None:
        params['primary_release_year'] = year
    result = await tmdb_service_module.tmdb(request, '/search/movie', **params)
    return {'source':'TMDB', 'query':title, 'year':year, 'page':result.get('page',page), 'total_pages':result.get('total_pages',0), 'total_results':result.get('total_results',0), 'requires_identity_verification':True, 'candidates':[tmdb_service_module.candidate(m) for m in result.get('results',[])]}


@router.get('/api/catalog/search')
def catalog_search(q: str=Query(default='',max_length=200), kind: str=Query(default='movies',pattern='^(movies|people)$'), genre: list[str]=Query(default=[]), page: int=Query(default=1,ge=1,le=100000), size: int=Query(default=24,ge=1,le=60)):
    if len(genre)>3: raise HTTPException(422,'장르는 최대 3개까지 선택할 수 있습니다.')
    return get_catalog().search(q,kind,genre,page,size)
