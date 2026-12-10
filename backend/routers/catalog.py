"""
====================================================================
[영화 / 인물 카탈로그 API] 담당 파일: backend/routers/catalog.py
====================================================================
프론트엔드 `static/js/kmrd-ui.js`가 호출하는 영화·인물 조회 주소들입니다.
자세한 응답 구조 예시는 `docs/API_CONTRACT.md`와 `preview_support/preview-data.js`를 참고하세요.
"""
from typing import List, Optional
from fastapi import APIRouter, Query
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/catalog", tags=["02. 영화·인물 조회 (Catalog)"])


@router.get("/home", summary="메인 홈 영화 목록")
def catalog_home():
    """
    [목표 응답 키]
    source='KMRD', movie_count, top[], genres[], sections[{genre, movies[]}]
    """
    return not_ready("backend/routers/catalog.py", "홈 영화 목록 조회")


@router.get("/search", summary="영화·인물 검색 및 장르 필터")
def catalog_search(
    q: str = Query(default="", description="검색어"),
    kind: str = Query(default="movies", description="movies 또는 people"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=24, ge=1, le=100),
    genre: Optional[List[str]] = Query(default=None, description="장르 필터 (복수 가능)"),
):
    """
    [목표 응답 키]
    source, items[], total, page, page_size
    """
    return not_ready("backend/routers/catalog.py", "영화/인물 검색")


@router.get("/movie", summary="영화 상세 정보")
def catalog_movie(
    movie_id: str = Query(..., description="영화 ID"),
    include_trailer: bool = Query(default=True),
):
    """
    [목표 응답 키]
    source, kmrd_movie_id, title, original_title, year, genres[], countries[],
    grade, overview, people[], trailers[], rating_count, rating_average
    """
    return not_ready("backend/routers/catalog.py", "영화 상세 조회")


@router.get("/artwork", summary="영화 포스터/배경 이미지 조회")
def catalog_artwork(movie_id: str = Query(..., description="영화 ID")):
    """[목표 응답 키] poster_url, backdrop_url, poster_source"""
    return not_ready("backend/routers/catalog.py", "영화 포스터 조회")


@router.get("/person-movies", summary="인물 상세 및 참여작 목록")
def catalog_person_movies(
    person_id: str = Query(..., description="인물 ID"),
    id_type: str = Query(default="kmrd"),
):
    """[목표 응답 키] source, person{kmrd_person_id, name, ...}, movies[]"""
    return not_ready("backend/routers/catalog.py", "인물 참여작 조회")


@router.get("/person-profile", summary="인물 프로필 사진 조회")
def catalog_person_profile(person_id: str = Query(..., description="인물 ID")):
    """[목표 응답 키] profile_url"""
    return not_ready("backend/routers/catalog.py", "인물 프로필 사진 조회")


@router.get("/person-roles", summary="인물 역할 추가 불러오기")
def catalog_person_roles(
    person_id: str = Query(..., description="인물 ID"),
    offset: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
):
    """[목표 응답 키] person_id, next_offset, items[{kmrd_movie_id, roles[]}], failed, status"""
    return not_ready("backend/routers/catalog.py", "인물 역할 조회")


@router.get("/trailers", summary="예고편 후보 조회")
def catalog_trailers(movie_id: str = Query(default="")):
    return not_ready("backend/routers/catalog.py", "예고편 조회")
