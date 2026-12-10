"""
====================================================================
[영화 / 인물 카탈로그 API] 담당 파일: backend/routers/catalog.py
====================================================================
프론트엔드 `static/js/kmrd-ui.js`가 호출하는 영화·인물 조회 주소들입니다.
자세한 응답 구조 예시는 `docs/API_CONTRACT.md`와 `preview_support/preview-data.js`를 참고하세요.
"""
import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Query

from backend.db import query_all, query_one
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/catalog", tags=["02. 영화·인물 조회 (Catalog)"])

# --------------------------------------------------------------------
# [홈 화면 설정] 메인에 보여줄 개수와 메모리 캐시 시간 (초)
# --------------------------------------------------------------------
HOME_TOP_LIMIT = 10            # 인기 TOP 영화 개수
HOME_SECTION_GENRE_COUNT = 6   # 메인에 노출할 장르 섹션 개수
HOME_SECTION_MOVIE_COUNT = 6   # 장르 섹션당 영화 카드 개수
HOME_MIN_RATING_COUNT = 50     # 인기 순위 최소 평점 참여 수
HOME_CACHE_TTL_SECONDS = 300   # 5분(300초) 동안 홈 결과 기억

# 메인에서 우선 보여줄 대표 장르 순서 (DB에 존재하는 장르만 자동 선택)
PREFERRED_HOME_GENRES = [
    "액션", "드라마", "SF", "멜로/로맨스", "스릴러", "코미디",
    "애니메이션", "범죄", "모험", "판타지", "공포", "미스터리",
]

_home_cache: Dict[str, Any] = {"expires_at": 0.0, "data": None}


def _fetch_movie_meta(movie_ids: List[int]) -> tuple[Dict[int, List[str]], Dict[int, List[str]]]:
    """여러 영화의 장르 목록과 제작 국가 목록을 한 번에 조회합니다. (읽기 전용)"""
    genres_map: Dict[int, List[str]] = {}
    countries_map: Dict[int, List[str]] = {}
    if not movie_ids:
        return genres_map, countries_map

    placeholders = ", ".join(["%s"] * len(movie_ids))
    params = tuple(movie_ids)

    genre_rows = query_all(
        f"""
        SELECT mg.movie_id, g.genre_name
        FROM movie_genres mg
        JOIN genres g ON g.genre_id = mg.genre_id
        WHERE mg.movie_id IN ({placeholders})
        ORDER BY mg.movie_id, g.genre_id
        """,
        params,
    )
    for row in genre_rows:
        genres_map.setdefault(row["movie_id"], []).append(row["genre_name"])

    country_rows = query_all(
        f"""
        SELECT movie_id, country
        FROM movie_countries
        WHERE movie_id IN ({placeholders})
        ORDER BY movie_id, movie_country_id
        """,
        params,
    )
    for row in country_rows:
        countries_map.setdefault(row["movie_id"], []).append(row["country"])

    return genres_map, countries_map


def _build_movie_card(
    row: Dict[str, Any],
    genres_map: Dict[int, List[str]],
    countries_map: Dict[int, List[str]],
) -> Dict[str, Any]:
    """DB 조회 결과를 프론트엔드(kmrd-ui.js)가 기대하는 영화 카드 형식으로 변환합니다."""
    mid = int(row["movie_id"])
    avg_raw = row.get("rating_avg")
    cnt_raw = row.get("rating_count")

    return {
        "kmrd_movie_id": str(mid),
        "title": row.get("title") or "",
        "original_title": row.get("title_eng") or "",
        "year": str(row["year"]) if row.get("year") is not None else "",
        "genres": genres_map.get(mid, []),
        "countries": countries_map.get(mid, []),
        "grade": row.get("grade") or "",
        "rating_average": round(float(avg_raw), 2) if avg_raw is not None else None,
        "rating_count": int(cnt_raw) if cnt_raw is not None else 0,
        "overview": "",
        "people": [],
        "trailers": [],
    }


def _load_home_data() -> Dict[str, Any]:
    """MariaDB에서 메인 홈페이지용 데이터를 조회해 조립합니다. (100% 읽기 전용)"""
    # 1. 전체 영화 수 & 전체 장르 목록 조회
    count_row = query_one("SELECT COUNT(*) AS cnt FROM movies")
    movie_count = int(count_row["cnt"]) if count_row else 0

    genre_rows = query_all("SELECT genre_name FROM genres ORDER BY genre_id")
    all_genres = [row["genre_name"] for row in genre_rows]

    # 2. 인기 영화 후보 조회 (평점 테이블은 딱 1번만 집계!)
    candidate_rows = query_all(
        """
        SELECT
            m.movie_id,
            m.title,
            m.title_eng,
            m.year,
            m.grade,
            r.rating_count,
            r.rating_avg
        FROM (
            SELECT
                movie_id,
                COUNT(*) AS rating_count,
                ROUND(AVG(rate), 2) AS rating_avg
            FROM kmrd_ratings
            GROUP BY movie_id
            HAVING COUNT(*) >= %s
            ORDER BY rating_avg DESC, rating_count DESC
            LIMIT 300
        ) r
        JOIN movies m ON m.movie_id = r.movie_id
        ORDER BY r.rating_avg DESC, r.rating_count DESC
        """,
        (HOME_MIN_RATING_COUNT,),
    )

    # 만약 평점 조건에 맞는 영화가 너무 적다면 최신 영화로 안전하게 보충
    if not candidate_rows:
        candidate_rows = query_all(
            """
            SELECT movie_id, title, title_eng, year, grade,
                   0 AS rating_count, NULL AS rating_avg
            FROM movies
            ORDER BY year DESC, movie_id DESC
            LIMIT 60
            """
        )

    candidate_ids = [int(row["movie_id"]) for row in candidate_rows]
    genres_map, countries_map = _fetch_movie_meta(candidate_ids)

    # 3. 인기 TOP 10 카드 생성
    candidate_cards = [
        _build_movie_card(row, genres_map, countries_map) for row in candidate_rows
    ]
    top_movies = candidate_cards[:HOME_TOP_LIMIT]

    # 4. 장르별 섹션 구성 (대표 장르 우선, 6개 장르 × 최대 6편)
    section_genres = [g for g in PREFERRED_HOME_GENRES if g in all_genres]
    for g in all_genres:
        if g not in section_genres:
            section_genres.append(g)

    sections: List[Dict[str, Any]] = []
    for genre_name in section_genres:
        if len(sections) >= HOME_SECTION_GENRE_COUNT:
            break
        matched = [m for m in candidate_cards if genre_name in m["genres"]][
            :HOME_SECTION_MOVIE_COUNT
        ]
        if matched:
            sections.append({"genre": genre_name, "movies": matched})

    return {
        "source": "KMRD",
        "movie_count": movie_count,
        "top": top_movies,
        "genres": all_genres,
        "sections": sections,
    }


@router.get("/home", summary="메인 홈 영화 목록")
def catalog_home():
    """
    [목표 응답 키]
    source='KMRD', movie_count, top[], genres[], sections[{genre, movies[]}]
    """
    now = time.monotonic()
    if _home_cache["data"] is not None and now < _home_cache["expires_at"]:
        return _home_cache["data"]

    data = _load_home_data()
    _home_cache["data"] = data
    _home_cache["expires_at"] = now + HOME_CACHE_TTL_SECONDS
    return data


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