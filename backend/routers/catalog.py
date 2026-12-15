"""
====================================================================
[영화 / 인물 카탈로그 API] 담당 파일: backend/routers/catalog.py
====================================================================
프론트엔드 `static/js/kmrd-ui.js`가 호출하는 영화·인물 조회 주소들입니다.
자세한 응답 구조 예시는 `docs/API_CONTRACT.md`와 `preview_support/preview-data.js`를 참고하세요.
"""
import json
import re
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode
from urllib.request import Request as UrlRequest, urlopen

from fastapi import APIRouter, HTTPException, Query

from backend.config import BASE_DIR, OMDB_API_KEY, TMDB_API_KEY, YOUTUBE_API_KEY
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
_home_cache_lock = threading.Lock()
MAX_MEMORY_CACHE_SIZE = 2000


def invalidate_home_cache() -> None:
    """영화 추가·수정·삭제 시 홈 화면 캐시를 즉시 만료시킵니다."""
    with _home_cache_lock:
        _home_cache["expires_at"] = 0.0
        _home_cache["data"] = None


def _set_bounded_cache(cache: Dict[str, Dict[str, Any]], key: str, value: Dict[str, Any], max_size: int = MAX_MEMORY_CACHE_SIZE) -> None:
    """메모리 캐시가 무한정 커지지 않도록 상한을 유지합니다."""
    if key in cache:
        cache.pop(key, None)
    while len(cache) >= max_size:
        oldest_key = next(iter(cache))
        cache.pop(oldest_key, None)
    cache[key] = value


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
        "release_date": row["release_date"].isoformat() if hasattr(row.get("release_date"), "isoformat") else str(row.get("release_date") or ""),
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
            m.release_date,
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
    with _home_cache_lock:
        if _home_cache["data"] is not None and now < _home_cache["expires_at"]:
            return _home_cache["data"]
        data = _load_home_data()
        _home_cache["data"] = data
        _home_cache["expires_at"] = time.monotonic() + HOME_CACHE_TTL_SECONDS
        return data


# ==================================================
# 영화 제목 검색 함수 (STEP 07-08 단일 장르 필터 포함)
# ==================================================
def search_movies(
    keyword: str = "",
    page: int = 1,
    size: int = 24,
    genre: Optional[Any] = None
):
    # 페이지 번호 검사
    if page < 1:
        raise ValueError("페이지 번호는 1 이상이어야 합니다.")

    # 페이지당 영화 개수 검사
    if size < 1 or size > 100:
        raise ValueError("페이지당 개수는 1~100이어야 합니다.")

    # 1. 검색어·장르 앞뒤 공백 제거
    keyword = (keyword or "").strip()
    if isinstance(genre, str):
        raw_genres = [genre]
    elif genre:
        raw_genres = list(genre)
    else : 
        raw_genres = []
    genre_list : List[str] = []
    for g in raw_genres:
        cleaned = (g or "").strip()
        if cleaned and cleaned not in genre_list:
            genre_list.append(cleaned)

    # 2. 검색 조건(WHERE)과 파라미터를 동적으로 조립
    conditions = []
    where_params = []

    # 검색어가 입력된 경우에만 제목/영문 제목 LIKE 조건 추가
    if keyword:
        escaped_keyword = (
            keyword.replace("!", "!!")
                   .replace("%", "!%")
                   .replace("_", "!_")
        )
        search_word = f"%{escaped_keyword}%"
        conditions.append(
            "(m.title LIKE %s ESCAPE '!' OR m.title_eng LIKE %s ESCAPE '!')"
        )
        where_params.extend([search_word, search_word])

    # 단일/복수 장르 필터 조건 추가 (최대 10개)
    for genre_name in genre_list[:10]:
        conditions.append(
            """
            EXISTS (
                SELECT 1
                FROM movie_genres mg
                JOIN genres g ON g.genre_id = mg.genre_id
                WHERE mg.movie_id = m.movie_id
                  AND g.genre_name = %s
            )
            """
        )
        where_params.append(genre_name)

    # 조건이 하나 이상 있으면 WHERE로 묶고, 없으면 빈 문자열
    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    # 페이지 번호를 기준으로 건너뛸 데이터 개수 계산
    offset = (page - 1) * size

    # 3. 영화 검색 SQL 작성
    sql = f"""
        SELECT
            m.movie_id,
            m.title,
            m.title_eng,
            m.year,
            m.release_date,
            m.grade
        FROM movies m
        {where_sql}
        ORDER BY m.year DESC, m.movie_id DESC
        LIMIT %s OFFSET %s
    """

    # 4. SQL에 전달할 파라미터 설정 (검색 조건 + LIMIT/OFFSET)
    params = tuple(where_params) + (size, offset)

    # 5. 데이터베이스에서 영화 조회
    movies = query_all(sql, params)

    # 전체 검색 결과 개수 조회
    count_sql = f"""
        SELECT COUNT(*) AS total
        FROM movies m
        {where_sql}
    """

    # 검색 조건에 해당하는 전체 영화 개수 가져오기
    count_row = query_one(
        count_sql,
        tuple(where_params)
    )

    # 조회된 결과에서 전체 개수 추출
    total = int(count_row["total"])

    # 전체 페이지 수 계산
    total_pages = (total + size - 1) // size

    # 검색된 영화들의 고유 번호 추출
    movie_ids = [
        int(movie["movie_id"])
        for movie in movies
    ]

    # 기존 공통 함수를 이용하여 장르와 제작 국가 조회
    genres_map, countries_map = _fetch_movie_meta(movie_ids)

    # 영화별 평점 정보를 저장할 딕셔너리
    rating_map = {}

    # 검색된 영화가 있을 때만 평점 조회
    if movie_ids:

        # 영화 개수만큼 SQL 자리표시자 생성
        placeholders = ", ".join(["%s"] * len(movie_ids))

        # 평균 평점과 평가 건수 조회
        rating_sql = f"""
            SELECT
                movie_id,
                COUNT(*) AS rating_count,
                ROUND(AVG(rate), 2) AS rating_avg
            FROM kmrd_ratings
            WHERE movie_id IN ({placeholders})
            GROUP BY movie_id
        """

        # SQL 실행
        rating_rows = query_all(
            rating_sql,
            tuple(movie_ids)
        )

        # 영화 번호별로 평점 정보 저장
        for row in rating_rows:
            rating_map[int(row["movie_id"])] = row

    # 검색된 영화에 평점 정보 연결
    for movie in movies:

        # 현재 영화의 고유 번호
        movie_id = int(movie["movie_id"])

        # 해당 영화의 평점 정보 가져오기
        rating = rating_map.get(movie_id, {})

        # 평가 건수 연결
        movie["rating_count"] = rating.get(
            "rating_count", 0
        )

        # 평균 평점 연결
        movie["rating_avg"] = rating.get(
            "rating_avg", None
        )

    # 프런트엔드 영화 카드 형식으로 변환
    items = [
        _build_movie_card(
            movie,
            genres_map,
            countries_map
        )
        for movie in movies
    ]

    # 검색 결과 반환
    return {
        "source": "KMRD",
        "items": items,
        "total": total,
        "page": page,
        "page_size": size,
        "total_pages": total_pages
    }


# ==================================================
# 인물 이름 검색 함수 (STEP 07-07 참여 작품 수 포함)
# ==================================================
def search_people(
    keyword: str,
    page: int = 1,
    size: int = 24
):
    # 페이지 번호 검사
    if page < 1:
        raise ValueError("페이지 번호는 1 이상이어야 합니다.")

    # 페이지당 인물 개수 검사
    if size < 1 or size > 100:
        raise ValueError("페이지당 개수는 1~100이어야 합니다.")

    # 검색어 앞뒤 공백 제거
    keyword = keyword.strip()
    offset = (page - 1) * size

    if keyword:
        escaped_keyword = (
            keyword.replace("!", "!!")
                   .replace("%", "!%")
                   .replace("_", "!_")
        )
        search_word = f"%{escaped_keyword}%"
        sql = """
            SELECT
                people_id,
                korean,
                original
            FROM people
            WHERE korean LIKE %s ESCAPE '!'
               OR original LIKE %s ESCAPE '!'
            ORDER BY korean ASC, people_id ASC
            LIMIT %s OFFSET %s
        """
        params = (
            search_word,
            search_word,
            size,
            offset,
        )
    else:
        sql = """
            SELECT
                people_id,
                korean,
                original
            FROM people
            ORDER BY korean ASC, people_id ASC
            LIMIT %s OFFSET %s
        """
        params = (
            size,
            offset,
        )

    # 데이터베이스에서 인물 조회
    people = query_all(sql, params)

    # 전체 인물 검색 결과 개수 조회
    if keyword:
        count_sql = """
            SELECT COUNT(*) AS total
            FROM people
            WHERE korean LIKE %s ESCAPE '!'
               OR original LIKE %s ESCAPE '!'
        """
        count_row = query_one(count_sql, (search_word, search_word))
    else:
        count_row = query_one("SELECT COUNT(*) AS total FROM people")

    # 전체 검색 결과 개수
    total = int(count_row["total"])

    # 전체 페이지 수 계산
    total_pages = (total + size - 1) // size

    # 검색된 인물들의 고유 번호 추출
    people_ids = [
        int(person["people_id"])
        for person in people
    ]

    # 인물별 참여 작품 수를 저장할 딕셔너리
    movie_count_map = {}

    # 검색된 인물이 있을 때만 castings 테이블에서 일괄 조회
    if people_ids:

        # 인물 수만큼 SQL 자리표시자(%s) 생성
        placeholders = ", ".join(["%s"] * len(people_ids))

        # 인물별 참여 작품 수 집계 (같은 영화 중복 캐스팅은 1편으로 계산)
        count_movie_sql = f"""
            SELECT
                people_id,
                COUNT(DISTINCT movie_id) AS movie_count
            FROM castings
            WHERE people_id IN ({placeholders})
            GROUP BY people_id
        """

        # SQL 실행
        movie_count_rows = query_all(
            count_movie_sql,
            tuple(people_ids)
        )

        # 인물 번호별로 참여 작품 수 저장
        for row in movie_count_rows:
            movie_count_map[int(row["people_id"])] = int(row["movie_count"])

    # 인물 검색 결과 형식 변환
    items = []

    for person in people:
        person_id = int(person["people_id"])

        items.append({
            "kmrd_person_id": str(person_id),
            "name": person.get("korean") or person.get("original") or "",
            "original_name": person.get("original") or "",
            "movie_count": movie_count_map.get(person_id, 0)
        })

    # 최종 인물 검색 결과 반환
    return {
        "source": "KMRD",
        "items": items,
        "total": total,
        "page": page,
        "page_size": size,
        "total_pages": total_pages
    }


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
    normalized_kind = (kind or "movies").strip().lower()

    try : 
        if normalized_kind == "movies":
            return search_movies(
                keyword=q,
                page=page,
                size=size,
                genre=genre,
            )
        if normalized_kind == "people":
            return search_people(
                keyword=q,
                page=page,
                size=size,
            )
    except ValueError as exc:
        raise HTTPException(status_code = 400, detail=str(exc))

    raise HTTPException(
        status_code = 400,
        detail = "kind 값은  'movies' 또는 'people'만 사용할 수 있습니다.",
    )


# ==================================================
# 인물 참여 역할 분류 공통 함수
# ==================================================
def _classify_casting_role(role, leading):

    # 역할명 앞뒤 공백 제거
    role_text = (role or "").strip()

    # 영문 역할명을 소문자로 변환
    role_name = role_text.lower()

    # 주연 여부 확인
    is_leading = bool(leading)

    # 출연 역할
    if role_name in (
        "배우", "출연", "주연", "조연",
        "actor", "actress", "cast"
    ):
        category = "출연"

    # 감독 역할
    elif role_name in ("감독", "director"):
        category = "감독"

    # 각본 역할
    elif role_name in ("각본", "작가", "writer", "screenplay"):
        category = "각본"

    # 제작 역할
    elif role_name in ("제작", "제작자", "producer"):
        category = "제작"

    # 역할명은 없지만 주연으로 등록된 경우
    elif not role_text and is_leading:
        category = "출연"
        role_text = "주연"

    # 구체적인 역할을 확인할 수 없는 경우
    else:
        category = "기타"
        role_text = role_text or "역할 미확인"

    # 분류 결과 반환
    return category, role_text

#==========================================
#영화 상세 정보 조회 함수 
#==========================================
def get_movie_detail(movie_id: str) -> Optional[Dict[str, Any]]:
    raw_id = str(movie_id or "").strip()

    if not raw_id.isascii() or not raw_id.isdigit():
        raise ValueError("영화 ID는 숫자만 입력할 수 있습니다.")

    numeric_id = int(raw_id) 
    if numeric_id < 1:
        raise ValueError("영화 ID는 1 이상의 숫자여야 합니다.")

    sql = '''
        select  
            movie_id,
            title,
            title_eng,
            year,
            release_date,
            grade
        from movies
        where movie_id = %s
    '''
    row = query_one(sql, (numeric_id,))

    if row is None:
        return None

    genres_map, countries_map = _fetch_movie_meta([numeric_id])
    genres = genres_map.get(numeric_id, [])
    countries = countries_map.get(numeric_id, [])

    rating_sql = '''
        select
            count(*) as rating_count,
            round(avg(rate), 2) as rating_avg
        from kmrd_ratings
        where movie_id = %s
    '''
    rating_row = query_one(rating_sql, (numeric_id,)) or {}
    rating_count = int(rating_row.get('rating_count') or 0)
    rating_average = (
        float(rating_row['rating_avg'])
        if rating_row.get('rating_avg') is not None
        else None
    )

    cast_sql = '''
        select
            c.people_id,
            p.korean,
            p.original,
            c.cast_order,
            c.`leading`,
            c.role
        from castings c
        join people p on p.people_id = c.people_id
        where c.movie_id = %s
        order by c.cast_order asc, c.people_id asc
    '''
    cast_rows = query_all(cast_sql, (numeric_id,))

    people : List[Dict[str, Any]] = []
    people_map : Dict[int, Dict[str, Any]] = {}

    for cast_row in cast_rows:
        pid = int(cast_row["people_id"])

        # 공통 함수를 이용하여 참여 역할 분류
        category, role_text = _classify_casting_role(
            cast_row.get("role"),
            cast_row.get("leading")
        )    

        if pid not in people_map:
            person_item = {
                "kmrd_person_id" : str(pid),
                "name" : cast_row.get("korean") or cast_row.get('original') or "",
                "original_name": cast_row.get('original') or "",
                "roles" : [],
            }
            people_map[pid] = person_item
            people.append(person_item)

        role_entry = {"category" : category, "role" : role_text}
        if role_entry not in people_map[pid]["roles"]:
            people_map[pid]['roles'].append(role_entry)

    return {
        "source" : "KMRD",
        "kmrd_movie_id" : str(row["movie_id"]),
        "title" : row.get('title') or "",
        "original_title" : row.get('title_eng') or "",
        "year" : str(row['year']) if row.get('year') is not None else "",
        "release_date" : row["release_date"].isoformat() if hasattr(row.get("release_date"), "isoformat") else str(row.get("release_date") or ""),
        "grade" : row.get('grade') or "",
        "overview" : "",
        "genres" : genres,
        "countries" : countries,
        "rating_count" : rating_count,
        "rating_average" : rating_average,
        "people" : people,
        "trailers" : [],
    }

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
    try:
        movie = get_movie_detail(movie_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if movie is None:
        raise HTTPException(
            status_code=404,
            detail="해당 ID의 영화를 찾을 수 없습니다.",
        )

    movie["poster_url"] = ""
    movie["backdrop_url"] = ""
    movie["poster_source"] = ""
    canonical_id = str(movie.get("kmrd_movie_id") or movie_id)
    art_tmdb_id: Optional[int] = None
    try:
        art = get_movie_artwork(canonical_id) or {}
        movie["poster_url"] = art.get("poster_url", "")
        movie["backdrop_url"] = art.get("backdrop_url", "")
        movie["poster_source"] = art.get("poster_source", "")
        raw_tmdb_id = art.get("tmdb_id")
        if isinstance(raw_tmdb_id, int) and raw_tmdb_id > 0:
            art_tmdb_id = raw_tmdb_id
        if not movie.get("overview") and art.get("overview"):
            movie["overview"] = art.get("overview", "")
        if not movie.get("release_date") and art.get("release_date"):
            movie["release_date"] = art.get("release_date", "")
        current_grade = str(movie.get("grade") or "").strip().upper()
        if (not current_grade or current_grade in ("UNKNOWN", "NR", "미확인")) and art.get("grade"):
            movie["grade"] = art.get("grade", "")
    except Exception:
        pass

    if include_trailer:
        movie["trailers"] = []
        try:
            trailer_res = get_movie_trailers(canonical_id, tmdb_id=art_tmdb_id) or {}
            movie["trailers"] = trailer_res.get("trailers", [])
        except Exception:
            pass

    return movie

# ==================================================
# 외부 API 공통 JSON 조회 및 영화 포스터/배경 조회 (STEP 15-03)
# ==================================================
EXTERNAL_MEDIA_TIMEOUT = 6
ARTWORK_CACHE_TTL_SECONDS = 3600
ARTWORK_MISS_CACHE_TTL_SECONDS = 60
_artwork_cache: Dict[str, Dict[str, Any]] = {}

def _fetch_external_json(url: str) -> Optional[Dict[str, Any]]:
    """외부 API(TMDB/OMDb/YouTube)에서 JSON을 안전하게 조회합니다."""
    req = UrlRequest(
        url,
        headers={
            "User-Agent": "POPCORN-Media-Client/1.0",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(req, timeout=EXTERNAL_MEDIA_TIMEOUT) as resp:
            return json.loads(resp.read(2 * 1024 * 1024).decode("utf-8", errors="ignore"))
    except Exception:
        return None


def _clean_media_title(value: Any) -> str:
    text = str(value or "").strip()
    if not text or text.upper() in ("UNKNOWN", "[UNKNOWN_TITLE_EN]", "N/A"):
        return ""
    return text


def _normalize_title_for_match(text: str) -> str:
    """제목 비교를 위해 소문자·공백·특수문자를 정규화합니다."""
    cleaned = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(text or ""))
    cleaned = re.sub(r"[^0-9a-zA-Z가-힣]", "", cleaned)
    return cleaned.lower()


def _expand_title_variants(raw_title: str) -> List[str]:
    """'Matrix, The'나 부제·괄호 표기를 검색 가능한 후보 목록으로 확장합니다."""
    text = _clean_media_title(raw_title)
    if not text:
        return []

    variants: List[str] = []

    def _add(val: str) -> None:
        v = " ".join(val.split()).strip()
        if v and v not in variants:
            variants.append(v)

    _add(text)
    no_parens = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text)
    _add(no_parens)

    for candidate in list(variants):
        match = re.match(r"^(.+?),\s*(The|A|An)$", candidate, re.IGNORECASE)
        if match:
            _add(f"{match.group(2)} {match.group(1)}")

    for sep in (":", " - "):
        if sep in text:
            head = text.split(sep, 1)[0].strip()
            if len(head) >= 2:
                _add(head)

    if "," in text:
        for part in text.split(","):
            cleaned = part.strip()
            if len(cleaned) >= 2 and cleaned.lower() not in ("the", "a", "an"):
                _add(cleaned)

    return variants


def _extract_release_year(date_text: Any) -> Optional[int]:
    match = re.search(r"(19\d{2}|20\d{2})", str(date_text or ""))
    return int(match.group(1)) if match else None


def _score_title_pair(cand_titles: List[str], target_titles: List[str]) -> float:
    best = 0.0
    for cand in cand_titles:
        cand_raw = cand.strip().lower()
        cand_norm = _normalize_title_for_match(cand)
        if not cand_norm:
            continue
        for target in target_titles:
            target_raw = target.strip().lower()
            target_norm = _normalize_title_for_match(target)
            if not target_norm:
                continue
            if cand_raw == target_raw:
                best = max(best, 60.0)
            elif cand_norm == target_norm:
                best = max(best, 50.0)
            elif (
                len(cand_norm) >= 2
                and len(target_norm) >= 2
                and (cand_norm in target_norm or target_norm in cand_norm)
            ):
                ratio = min(len(cand_norm), len(target_norm)) / max(len(cand_norm), len(target_norm))
                if ratio >= 0.45:
                    best = max(best, 25.0)
    return best


def _score_tmdb_candidate(
    item: Dict[str, Any],
    target_titles: List[str],
    target_year: Optional[int],
    is_korean_movie: bool,
) -> tuple[float, float]:
    cand_titles = [
        str(item.get("title") or item.get("name") or "").strip(),
        str(item.get("original_title") or item.get("original_name") or "").strip(),
    ]
    title_score = _score_title_pair(cand_titles, target_titles)
    score = title_score

    cand_year = _extract_release_year(item.get("release_date") or item.get("first_air_date"))
    if target_year is not None and cand_year is not None:
        diff = abs(cand_year - target_year)
        if diff == 0:
            score += 35.0
        elif diff == 1:
            score += 25.0
        elif diff == 2:
            score += 10.0
        elif diff <= 4:
            score -= 15.0
        else:
            score -= 45.0

    orig_lang = str(item.get("original_language") or "").strip().lower()
    if is_korean_movie and orig_lang == "ko":
        score += 15.0
    elif not is_korean_movie and orig_lang == "ko":
        score -= 10.0

    if item.get("poster_path"):
        score += 5.0

    pop = float(item.get("popularity") or 0.0)
    score += min(pop / 100.0, 5.0)
    return score, title_score


def _fetch_tmdb_movie_detail_ko(tmdb_id: int) -> Dict[str, Any]:
    if not TMDB_API_KEY or tmdb_id < 1:
        return {}
    params = {
        "api_key": TMDB_API_KEY,
        "language": "ko-KR",
        "append_to_response": "release_dates",
    }
    return _fetch_external_json(
        f"https://api.themoviedb.org/3/movie/{tmdb_id}?" + urlencode(params)
    ) or {}


def _map_tmdb_certification_to_kr(cert: str, country_code: str) -> str:
    raw = str(cert or "").strip()
    if not raw:
        return ""
    upper = raw.upper()
    if country_code == "KR":
        if upper in ("ALL", "전체", "전체 관람가", "전체관람가"):
            return "전체 관람가"
        if upper in ("12", "12세", "12세 관람가", "12세 이상 관람가"):
            return "12세 관람가"
        if upper in ("15", "15세", "15세 관람가", "15세 이상 관람가"):
            return "15세 관람가"
        if upper in ("18", "19", "청소년 관람불가", "청소년관람불가", "청불", "제한상영가"):
            return "청소년 관람불가"
        return raw
    if country_code == "US":
        if upper == "G":
            return "전체 관람가"
        if upper in ("PG", "PG-13"):
            return "12세 관람가"
        if upper in ("R", "NC-17"):
            return "청소년 관람불가"
    return ""


def _extract_kr_release_and_grade(detail: Dict[str, Any]) -> tuple[str, str]:
    release_date = ""
    grade = ""
    blocks = (detail.get("release_dates") or {}).get("results") or []

    def _pick_from_country(iso: str) -> tuple[str, str]:
        for entry in blocks:
            if str(entry.get("iso_3166_1") or "").upper() != iso:
                continue
            items = entry.get("release_dates") or []
            # 극장 개봉(type=3) 우선 정렬
            ordered = sorted(items, key=lambda x: 0 if x.get("type") == 3 else 1)
            picked_date = ""
            picked_grade = ""
            for item in ordered:
                rdate = str(item.get("release_date") or "").strip()[:10]
                if not picked_date and re.fullmatch(r"\d{4}-\d{2}-\d{2}", rdate):
                    picked_date = rdate
                if not picked_grade:
                    mapped = _map_tmdb_certification_to_kr(str(item.get("certification") or ""), iso)
                    if mapped:
                        picked_grade = mapped
                if picked_date and picked_grade:
                    break
            return picked_date, picked_grade
        return "", ""

    kr_date, kr_grade = _pick_from_country("KR")
    release_date = kr_date or str(detail.get("release_date") or "").strip()[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", release_date):
        release_date = ""

    grade = kr_grade
    if not grade:
        _, us_grade = _pick_from_country("US")
        grade = us_grade

    return release_date, grade


def _fetch_tmdb_tv_detail_ko(tmdb_id: int) -> Dict[str, Any]:
    """TMDB TV 시리즈의 한국어 상세 정보와 관람등급을 조회합니다."""
    if not TMDB_API_KEY or tmdb_id < 1:
        return {}
    params = {
        "api_key": TMDB_API_KEY,
        "language": "ko-KR",
        "append_to_response": "content_ratings",
    }
    return _fetch_external_json(
        f"https://api.themoviedb.org/3/tv/{tmdb_id}?" + urlencode(params)
    ) or {}


def _map_tmdb_tv_rating_to_kr(rating: str, country_code: str) -> str:
    """TMDB TV 관람등급 코드를 한국 등급 표기로 변환합니다."""
    raw = str(rating or "").strip()
    if not raw:
        return ""
    if country_code == "KR":
        return _map_tmdb_certification_to_kr(raw, "KR")
    if country_code == "US":
        upper = raw.upper()
        if upper in ("TV-G", "TV-Y", "TV-Y7"):
            return "전체 관람가"
        if upper == "TV-PG":
            return "12세 관람가"
        if upper == "TV-14":
            return "15세 관람가"
        if upper == "TV-MA":
            return "청소년 관람불가"
    return ""


def _extract_kr_tv_release_and_grade(detail: Dict[str, Any]) -> tuple[str, str]:
    """TMDB TV 상세 응답에서 첫 방영일(YYYY-MM-DD)과 한국 기준 관람등급을 추출합니다."""
    release_date = str(detail.get("first_air_date") or "").strip()[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", release_date):
        release_date = ""

    blocks = (detail.get("content_ratings") or {}).get("results") or []
    ratings_by_iso = {
        str(entry.get("iso_3166_1") or "").upper(): str(entry.get("rating") or "").strip()
        for entry in blocks
    }
    grade = _map_tmdb_tv_rating_to_kr(ratings_by_iso.get("KR", ""), "KR")
    if not grade:
        grade = _map_tmdb_tv_rating_to_kr(ratings_by_iso.get("US", ""), "US")

    return release_date, grade


def _find_best_tmdb_media(
    media_type: str,
    title: str,
    original_title: str,
    year: str,
    countries: Optional[List[str]] = None,
) -> tuple[Optional[Dict[str, Any]], str]:
    """TMDB 영화(/search/movie) 또는 TV 시리즈(/search/tv)에서 가장 일치하는 항목을 찾습니다."""
    if not TMDB_API_KEY:
        return None, ""

    ko_variants = _expand_title_variants(title)
    en_variants = _expand_title_variants(original_title)
    target_titles = list(dict.fromkeys(ko_variants + en_variants))
    if not target_titles:
        return None, ""

    target_year = int(year) if year.isdigit() else None
    country_text = " ".join(countries or [])
    is_korean_movie = any(k in country_text for k in ("한국", "대한민국", "Korea"))

    queries: List[tuple[str, str]] = []
    if is_korean_movie:
        for q in ko_variants:
            queries.append((q, "ko-KR"))
        for q in en_variants:
            if q not in ko_variants:
                queries.append((q, "en-US"))
    else:
        for q in en_variants:
            queries.append((q, "en-US"))
        for q in ko_variants:
            queries.append((q, "ko-KR"))

    seen_q = set()
    unique_queries: List[tuple[str, str]] = []
    for q, lang in queries:
        key = (q.lower(), lang)
        if key not in seen_q:
            seen_q.add(key)
            unique_queries.append((q, lang))

    search_endpoint = "https://api.themoviedb.org/3/search/tv" if media_type == "tv" else "https://api.themoviedb.org/3/search/movie"
    year_param_key = "first_air_date_year" if media_type == "tv" else "year"

    best_score = -999.0
    best_title_score = 0.0
    best_item: Optional[Dict[str, Any]] = None
    best_lang = ""

    for query_text, lang in unique_queries[:6]:
        params: Dict[str, str] = {
            "api_key": TMDB_API_KEY,
            "query": query_text,
            "language": lang,
            "include_adult": "false",
        }
        if target_year is not None:
            params[year_param_key] = str(target_year)

        data = _fetch_external_json(
            f"{search_endpoint}?" + urlencode(params)
        )
        results = (data or {}).get("results") or []

        if target_year is not None and not results:
            params.pop(year_param_key, None)
            data = _fetch_external_json(
                f"{search_endpoint}?" + urlencode(params)
            )
            results = (data or {}).get("results") or []

        for item in results:
            score, t_score = _score_tmdb_candidate(item, target_titles, target_year, is_korean_movie)
            if score > best_score:
                best_score = score
                best_title_score = t_score
                best_item = item
                best_lang = lang

        if best_item and best_score >= 95.0 and best_item.get("poster_path"):
            break

    if best_item is None or best_title_score < 25.0:
        return None, ""
    if target_year is not None and best_score < 55.0:
        return None, ""
    if target_year is None and best_title_score < 50.0:
        return None, ""
    return best_item, best_lang


def _find_best_tmdb_movie(
    title: str,
    original_title: str,
    year: str,
    countries: Optional[List[str]] = None,
) -> tuple[Optional[Dict[str, Any]], str]:
    return _find_best_tmdb_media("movie", title, original_title, year, countries=countries)


def _find_best_tmdb_tv(
    title: str,
    original_title: str,
    year: str,
    countries: Optional[List[str]] = None,
) -> tuple[Optional[Dict[str, Any]], str]:
    """TMDB TV 시리즈에서 가장 일치하는 항목을 찾습니다."""
    return _find_best_tmdb_media("tv", title, original_title, year, countries=countries)


def _find_uploaded_movie_poster(movie_id: int) -> str:
    posters_dir = Path(BASE_DIR) / "static" / "uploads" / "posters"
    if not posters_dir.is_dir():
        return ""
    for ext in ("jpg", "jpeg", "png", "webp", "gif"):
        candidate = posters_dir / f"movie_{movie_id}.{ext}"
        if candidate.is_file():
            return f"/assets/uploads/posters/{candidate.name}"
    return ""


def _search_tmdb_movie_artwork(
    title: str,
    original_title: str,
    year: str,
    countries: Optional[List[str]] = None,
) -> Dict[str, Any]:
    empty: Dict[str, Any] = {
        "tmdb_id": None,
        "poster_url": "",
        "backdrop_url": "",
        "poster_source": "",
        "overview": "",
        "release_date": "",
        "grade": "",
    }
    media_type = "movie"
    best_item, _ = _find_best_tmdb_movie(title, original_title, year, countries=countries)
    if best_item is None:
        media_type = "tv"
        best_item, _ = _find_best_tmdb_tv(title, original_title, year, countries=countries)
    if best_item is None:
        return empty

    poster_path = best_item.get("poster_path") or ""
    backdrop_path = best_item.get("backdrop_path") or ""
    overview = str(best_item.get("overview") or "").strip()
    date_raw = best_item.get("first_air_date") if media_type == "tv" else best_item.get("release_date")
    release_date = str(date_raw or "").strip()[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", release_date):
        release_date = ""
    grade = ""

    tmdb_id = best_item.get("id")
    if isinstance(tmdb_id, int) and tmdb_id > 0:
        if media_type == "tv":
            ko_detail = _fetch_tmdb_tv_detail_ko(tmdb_id)
            kr_rdate, kr_grade = _extract_kr_tv_release_and_grade(ko_detail)
        else:
            ko_detail = _fetch_tmdb_movie_detail_ko(tmdb_id)
            kr_rdate, kr_grade = _extract_kr_release_and_grade(ko_detail)
        ko_overview = str(ko_detail.get("overview") or "").strip()
        if ko_overview:
            overview = ko_overview
        if not poster_path and ko_detail.get("poster_path"):
            poster_path = ko_detail["poster_path"]
        if not backdrop_path and ko_detail.get("backdrop_path"):
            backdrop_path = ko_detail["backdrop_path"]
        if kr_rdate:
            release_date = kr_rdate
        if kr_grade:
            grade = kr_grade

    return {
        "tmdb_id": tmdb_id if isinstance(tmdb_id, int) else None,
        "poster_url": f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else "",
        "backdrop_url": f"https://image.tmdb.org/t/p/w1280{backdrop_path}" if backdrop_path else "",
        "poster_source": "TMDB" if poster_path else "",
        "overview": overview,
        "release_date": release_date,
        "grade": grade,
    }


def _search_omdb_movie_info(title: str, original_title: str, year: str) -> Dict[str, str]:
    empty = {"poster_url": "", "overview": ""}
    if not OMDB_API_KEY:
        return empty

    target_year = int(year) if year.isdigit() else None
    search_candidates = _expand_title_variants(original_title) + _expand_title_variants(title)
    target_titles = list(dict.fromkeys(search_candidates))
    seen = set()
    ordered_titles: List[str] = []
    for cand in search_candidates:
        if not re.search(r"[A-Za-z]", cand):
            continue
        key = cand.lower()
        if key not in seen:
            seen.add(key)
            ordered_titles.append(cand)

    for search_title in ordered_titles[:5]:
        params = {"apikey": OMDB_API_KEY, "t": search_title, "plot": "full"}
        if target_year is not None:
            params["y"] = str(target_year)
        data = _fetch_external_json("https://www.omdbapi.com/?" + urlencode(params)) or {}

        if str(data.get("Response", "")).lower() != "true" and target_year is not None:
            params.pop("y", None)
            data = _fetch_external_json("https://www.omdbapi.com/?" + urlencode(params)) or {}

        if str(data.get("Response", "")).lower() != "true":
            continue

        omdb_title = str(data.get("Title") or "").strip()
        if _score_title_pair([omdb_title], target_titles) < 25.0:
            continue

        omdb_year = _extract_release_year(data.get("Year"))
        if target_year is not None and omdb_year is not None and abs(omdb_year - target_year) > 2:
            continue

        poster = str(data.get("Poster") or "").strip()
        if poster.startswith("http://"):
            poster = "https://" + poster[len("http://"):]
        if not poster.startswith("https://") or poster.upper() == "N/A":
            poster = ""

        plot = str(data.get("Plot") or "").strip()
        if plot.upper() == "N/A":
            plot = ""

        if poster or plot:
            return {"poster_url": poster, "overview": plot}

    return empty


def get_movie_artwork(movie_id: str) -> Optional[Dict[str, Any]]:
    raw_id = str(movie_id or "").strip()
    if not raw_id.isascii() or not raw_id.isdigit():
        raise ValueError("영화 ID는 숫자만 입력할 수 있습니다.")

    numeric_id = int(raw_id)
    if numeric_id < 1:
        raise ValueError("영화 ID는 1 이상의 숫자여야 합니다.")

    cache_key = str(numeric_id)
    now = time.monotonic()
    cached = _artwork_cache.get(cache_key)
    if cached and now < cached["expires_at"]:
        return cached["data"]

    row = query_one(
        "SELECT movie_id, title, title_eng, year FROM movies WHERE movie_id = %s",
        (numeric_id,),
    )
    if row is None:
        return None

    _, countries_map = _fetch_movie_meta([numeric_id])
    countries = countries_map.get(numeric_id, [])

    title = _clean_media_title(row.get("title"))
    original_title = _clean_media_title(row.get("title_eng"))
    year = str(row["year"]) if row.get("year") is not None else ""

    art = _search_tmdb_movie_artwork(title, original_title, year, countries=countries)
    if not art["poster_url"] or not art["overview"]:
        omdb_info = _search_omdb_movie_info(title, original_title, year)
        if not art["poster_url"] and omdb_info["poster_url"]:
            art["poster_url"] = omdb_info["poster_url"]
            art["poster_source"] = "OMDb"
        if not art["overview"] and omdb_info["overview"]:
            art["overview"] = omdb_info["overview"]

    uploaded_poster = _find_uploaded_movie_poster(numeric_id)
    if uploaded_poster:
        art["poster_url"] = uploaded_poster
        art["poster_source"] = "UPLOAD"

    result = {
        "movie_id": cache_key,
        "tmdb_id": art.get("tmdb_id"),
        "poster_url": art["poster_url"],
        "backdrop_url": art["backdrop_url"],
        "poster_source": art["poster_source"],
        "overview": art["overview"],
        "release_date": art.get("release_date", ""),
        "grade": art.get("grade", ""),
    }
    has_data = bool(result["poster_url"] or result["overview"] or result["release_date"] or result["grade"])
    ttl = ARTWORK_CACHE_TTL_SECONDS if has_data else ARTWORK_MISS_CACHE_TTL_SECONDS
    _set_bounded_cache(_artwork_cache, cache_key, {
        "expires_at": now + ttl,
        "data": result,
    })
    return result


@router.get("/artwork", summary="영화 포스터/배경 이미지 조회")
def catalog_artwork(movie_id: str = Query(..., description="영화 ID")):
    """[목표 응답 키] poster_url, backdrop_url, poster_source"""
    try:
        result = get_movie_artwork(movie_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if result is None:
        raise HTTPException(status_code=404, detail="해당 ID의 영화를 찾을 수 없습니다.")

    return result

# ==================================================
# 인물 상세 정보 및 참여 영화 조회 함수
# ==================================================
def get_person_movies(
    person_id: str
) -> Optional[Dict[str, Any]]:

    # 인물 ID 앞뒤 공백 제거
    raw_id = str(person_id or "").strip()

    # 인물 ID 숫자 검사
    if not raw_id.isascii() or not raw_id.isdigit():
        raise ValueError("인물 ID는 숫자만 입력할 수 있습니다.")

    # 문자열을 정수로 변환
    numeric_id = int(raw_id)

    # 인물 ID 범위 검사
    if numeric_id < 1:
        raise ValueError("인물 ID는 1 이상의 숫자여야 합니다.")

    # 인물 기본 정보 조회 SQL
    person_sql = """
        SELECT
            people_id,
            korean,
            original
        FROM people
        WHERE people_id = %s
    """

    # 데이터베이스에서 인물 한 명 조회
    person_row = query_one(
        person_sql,
        (numeric_id,)
    )

    # 해당 인물이 존재하지 않는 경우
    if person_row is None:
        return None

    
    # 인물이 참여한 영화 목록 조회
    movie_sql = """
        SELECT DISTINCT
            m.movie_id,
            m.title,
            m.title_eng,
            m.year,
            m.grade
        FROM castings c
        JOIN movies m
            ON c.movie_id = m.movie_id
        WHERE c.people_id = %s
        ORDER BY m.year DESC, m.movie_id DESC
    """

    # 참여 영화 목록 조회
    movie_rows = query_all(
        movie_sql,
        (numeric_id,)
    )

    # 인물 기본 정보를 API 형식으로 변환
    person = {
        "kmrd_person_id": str(person_row["people_id"]),
        "name": person_row.get("korean") or person_row.get("original") or "",
        "original_name": person_row.get("original") or "",
        "movie_count": len(movie_rows)
    }

    # 참여 영화들의 고유 번호 추출
    movie_ids = [
        int(movie["movie_id"])
        for movie in movie_rows
    ]

    # 영화별 장르 및 제작 국가 조회
    genres_map, countries_map = _fetch_movie_meta(movie_ids)

    # 영화별 평점 저장 공간
    rating_map = {}

    # 참여 영화가 존재하는 경우에만 조회
    if movie_ids:

        # 영화 개수만큼 SQL 자리표시자 생성
        placeholders = ", ".join(["%s"] * len(movie_ids))

        # 영화별 평균 평점 및 평가 건수 조회
        rating_sql = f"""
            SELECT
                movie_id,
                COUNT(*) AS rating_count,
                ROUND(AVG(rate), 2) AS rating_avg
            FROM kmrd_ratings
            WHERE movie_id IN ({placeholders})
            GROUP BY movie_id
        """

        # 평점 데이터 조회
        rating_rows = query_all(
            rating_sql,
            tuple(movie_ids)
        )

        # 영화 번호별로 평점 정보 저장
        for row in rating_rows:
            rating_map[int(row["movie_id"])] = row

    # 현재 인물의 영화별 참여 역할 조회
    role_sql = """
        SELECT
            movie_id,
            cast_order,
            `leading`,
            role
        FROM castings
        WHERE people_id = %s
        ORDER BY movie_id ASC, cast_order ASC, casting_id ASC
    """

    # 참여 역할 데이터 조회
    role_rows = query_all(
        role_sql,
        (numeric_id,)
    )


    # 영화별 참여 역할 저장 공간
    roles_map = {}

    # 참여 역할을 화면의 분류 기준에 맞게 변환
    for row in role_rows:

        movie_id = int(row["movie_id"])

        # 공통 함수를 이용하여 참여 역할 분류
        category, role_text = _classify_casting_role(
            row.get("role"),
            row.get("leading")
        )

        # 참여 역할 데이터 구성
        role_entry = {
            "category": category,
            "role": role_text
        }

        # 해당 영화의 역할 목록 생성
        movie_roles = roles_map.setdefault(movie_id, [])

        # 중복 역할이 없는 경우에만 추가
        if role_entry not in movie_roles:
            movie_roles.append(role_entry)

    # 최종 참여 영화 목록 저장 공간
    movies = []

    # 각 영화에 장르, 국가, 평점, 역할 연결
    for movie in movie_rows:

        # 현재 영화의 고유 번호
        movie_id = int(movie["movie_id"])

        # 해당 영화의 평점 정보 가져오기
        rating = rating_map.get(movie_id, {})

        # 평가 건수 연결
        movie["rating_count"] = rating.get("rating_count", 0)

        # 평균 평점 연결
        movie["rating_avg"] = rating.get("rating_avg", None)

        # 기존 영화 카드 형식으로 변환
        movie_card = _build_movie_card(
            movie,
            genres_map,
            countries_map
        )

        # 현재 인물의 참여 역할 연결
        movie_card["roles"] = roles_map.get(movie_id, [])

        # 완성된 영화 카드 추가
        movies.append(movie_card)

    # 인물 상세 정보 및 참여 영화 목록 반환
    return {
        "source": "KMRD",
        "person": person,
        "movies": movies
    }

@router.get("/person-movies", summary="인물 상세 및 참여작 목록")
def catalog_person_movies(
    person_id: str = Query(..., description="인물 ID"),
    id_type: str = Query(default="kmrd"),
):
    """[목표 응답 키] source, person{kmrd_person_id, name, ...}, movies[]"""
    # 인물 ID 종류 검사
    if id_type != "kmrd":
        raise HTTPException(
            status_code=400,
            detail="id_type은 'kmrd'만 사용할 수 있습니다."
        )

    # 인물 상세 정보 및 참여 영화 조회
    try:
        result = get_person_movies(person_id)

    # 잘못된 인물 ID 입력 처리
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    # 해당 인물이 존재하지 않는 경우
    if result is None:
        raise HTTPException(
            status_code=404,
            detail="해당 ID의 인물을 찾을 수 없습니다."
        )

    # 정상 조회 결과 반환
    return result


# ==================================================
# 인물 프로필 사진 조회 (STEP 15-04: TMDB 연동)
# ==================================================
PERSON_PROFILE_CACHE_TTL_SECONDS = 3600
PERSON_MISS_CACHE_TTL_SECONDS = 60
_person_profile_cache: Dict[str, Dict[str, Any]] = {}


def _search_tmdb_person_profile(korean_name: str, original_name: str) -> str:
    if not TMDB_API_KEY:
        return ""

    queries: List[tuple[str, str]] = []
    if original_name:
        queries.append((original_name, "en-US"))
    if korean_name and korean_name != original_name:
        queries.append((korean_name, "ko-KR"))

    for query_text, lang in queries:
        params = {
            "api_key": TMDB_API_KEY,
            "query": query_text,
            "language": lang,
            "include_adult": "false",
        }
        data = _fetch_external_json(
            "https://api.themoviedb.org/3/search/person?" + urlencode(params)
        )
        results = (data or {}).get("results") or []
        for item in results:
            profile_path = item.get("profile_path") or ""
            if profile_path:
                return f"https://image.tmdb.org/t/p/w500{profile_path}"

    return ""


def get_person_profile(person_id: str) -> Optional[Dict[str, Any]]:
    raw_id = str(person_id or "").strip()
    if not raw_id.isascii() or not raw_id.isdigit():
        raise ValueError("인물 ID는 숫자만 입력할 수 있습니다.")

    numeric_id = int(raw_id)
    if numeric_id < 1:
        raise ValueError("인물 ID는 1 이상의 숫자여야 합니다.")

    cache_key = str(numeric_id)
    now = time.monotonic()
    cached = _person_profile_cache.get(cache_key)
    if cached and now < cached["expires_at"]:
        return cached["data"]

    row = query_one(
        "SELECT people_id, korean, original FROM people WHERE people_id = %s",
        (numeric_id,),
    )
    if row is None:
        return None

    korean_name = _clean_media_title(row.get("korean"))
    original_name = _clean_media_title(row.get("original"))
    profile_url = _search_tmdb_person_profile(korean_name, original_name)

    result = {
        "person_id": cache_key,
        "profile_url": profile_url,
        "profile_source": "TMDB" if profile_url else "",
    }
    ttl = PERSON_PROFILE_CACHE_TTL_SECONDS if profile_url else PERSON_MISS_CACHE_TTL_SECONDS
    _set_bounded_cache(_person_profile_cache, cache_key, {
        "expires_at": now + ttl,
        "data": result,
    })
    return result

@router.get("/person-profile", summary="인물 프로필 사진 조회")
def catalog_person_profile(person_id: str = Query(..., description="인물 ID")):
    """[목표 응답 키] profile_url"""
    try:
        result = get_person_profile(person_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if result is None:
        raise HTTPException(status_code=404, detail="해당 ID의 인물을 찾을 수 없습니다.")

    return result

# ==================================================
# 인물 참여 영화별 역할 분할 조회 함수 (STEP 09-04)
# ==================================================
def get_person_roles(
    person_id: str,
    offset: int = 0,
    size: int = 20,
) -> Optional[Dict[str, Any]]:
    raw_id = str(person_id or "").strip()

    if not raw_id.isascii() or not raw_id.isdigit():
        raise ValueError("인물 ID는 숫자만 입력할 수 있습니다.")

    numeric_id = int(raw_id)
    if numeric_id < 1:
        raise ValueError("인물 ID는 1 이상의 숫자여야 합니다.")

    if offset < 0:
        raise ValueError("offset은 0 이상이어야 합니다.")

    if size < 1 or size > 100:
        raise ValueError("size는 1~100이어야 합니다.")

    # 인물 존재 여부 확인
    person_row = query_one(
        "SELECT people_id FROM people WHERE people_id = %s",
        (numeric_id,),
    )
    if person_row is None:
        return None

    # 참여 영화 목록을 get_person_movies()와 같은 정렬 기준으로 분할 조회
    movie_sql = """
        SELECT DISTINCT
            m.movie_id,
            m.year
        FROM castings c
        JOIN movies m ON c.movie_id = m.movie_id
        WHERE c.people_id = %s
        ORDER BY m.year DESC, m.movie_id DESC
        LIMIT %s OFFSET %s
    """
    movie_rows = query_all(movie_sql, (numeric_id, size, offset))
    movie_ids = [int(row["movie_id"]) for row in movie_rows]

    # 선택된 영화들의 역할만 일괄 조회 (빈 페이지에서는 IN () 실행 방지)
    roles_map: Dict[int, List[Dict[str, str]]] = {}
    if movie_ids:
        placeholders = ", ".join(["%s"] * len(movie_ids))
        role_sql = f"""
            SELECT
                movie_id,
                cast_order,
                `leading`,
                role
            FROM castings
            WHERE people_id = %s
              AND movie_id IN ({placeholders})
            ORDER BY movie_id ASC, cast_order ASC, casting_id ASC
        """
        role_rows = query_all(role_sql, (numeric_id, *movie_ids))

        for row in role_rows:
            movie_id = int(row["movie_id"])
            category, role_text = _classify_casting_role(
                row.get("role"),
                row.get("leading"),
            )
            role_entry = {"category": category, "role": role_text}
            movie_roles = roles_map.setdefault(movie_id, [])
            if role_entry not in movie_roles:
                movie_roles.append(role_entry)

    # 조회된 영화 순서를 유지하며 응답 항목 조립
    items = [
        {
            "kmrd_movie_id": str(movie_id),
            "roles": roles_map.get(movie_id, []),
        }
        for movie_id in movie_ids
    ]

    return {
        "person_id": str(numeric_id),
        "next_offset": offset + len(items),
        "items": items,
        "failed": 0,
        "status": "ok",
    }

@router.get("/person-roles", summary="인물 역할 추가 불러오기")
def catalog_person_roles(
    person_id: str = Query(..., description="인물 ID"),
    offset: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
):
    """[목표 응답 키] person_id, next_offset, items[{kmrd_movie_id, roles[]}], failed, status"""
    try:
        result = get_person_roles(person_id, offset=offset, size=size)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="해당 ID의 인물을 찾을 수 없습니다.",
        )

    return result

# ==================================================
# 영화 예고편 후보 조회 (STEP 15-05: TMDB + YouTube 연동)
# ==================================================
TRAILER_CACHE_TTL_SECONDS = 3600
TRAILER_MISS_CACHE_TTL_SECONDS = 60
_trailer_cache: Dict[str, Dict[str, Any]] = {}


def _is_valid_youtube_id(video_id: str) -> bool:
    if len(video_id) != 11:
        return False
    return all(ch.isalnum() or ch in ("_", "-") for ch in video_id)


def _search_tmdb_movie_trailers(
    title: str,
    original_title: str,
    year: str,
    countries: Optional[List[str]] = None,
    tmdb_id: Optional[int] = None,
) -> List[Dict[str, str]]:
    if not TMDB_API_KEY:
        return []

    if not isinstance(tmdb_id, int) or tmdb_id < 1:
        best_item, _ = _find_best_tmdb_movie(title, original_title, year, countries=countries)
        tmdb_id = best_item.get("id") if best_item else None
    if not isinstance(tmdb_id, int) or tmdb_id < 1:
        return []

    items: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for lang_code, short_lang in (("ko-KR", "ko"), ("en-US", "en")):
        vdata = _fetch_external_json(
            f"https://api.themoviedb.org/3/movie/{tmdb_id}/videos?"
            + urlencode({"api_key": TMDB_API_KEY, "language": lang_code})
        )
        for v in (vdata or {}).get("results") or []:
            if str(v.get("site") or "").lower() != "youtube":
                continue
            vid = str(v.get("key") or "").strip()
            if not _is_valid_youtube_id(vid) or vid in seen:
                continue
            vtype = str(v.get("type") or "Trailer")
            if vtype not in ("Trailer", "Teaser"):
                continue
            seen.add(vid)
            items.append({
                "youtube_id": vid,
                "title": str(v.get("name") or f"{title or original_title} 예고편"),
                "type": vtype,
                "language": short_lang,
                "_official": bool(v.get("official")),
            })

    items.sort(
        key=lambda x: (
            0 if x["type"] == "Trailer" else 1,
            0 if x["_official"] else 1,
            0 if x["language"] == "ko" else 1,
        )
    )
    for item in items:
        item.pop("_official", None)
    return items


def _search_youtube_trailers(
    title: str,
    original_title: str,
    year: str,
    countries: Optional[List[str]] = None,
) -> List[Dict[str, str]]:
    if not YOUTUBE_API_KEY:
        return []

    country_text = " ".join(countries or [])
    is_korean_movie = any(k in country_text for k in ("한국", "대한민국", "Korea"))
    ko_variants = _expand_title_variants(title)
    en_variants = _expand_title_variants(original_title)
    base_title = (ko_variants[0] if is_korean_movie and ko_variants else (en_variants[0] if en_variants else (ko_variants[0] if ko_variants else "")))
    if not base_title:
        return []

    suffix = "공식 예고편" if is_korean_movie else "official trailer"
    q = f"{base_title} {year} {suffix}".strip() if year.isdigit() else f"{base_title} {suffix}"

    params = {
        "key": YOUTUBE_API_KEY,
        "part": "snippet",
        "type": "video",
        "videoEmbeddable": "true",
        "maxResults": "5",
        "q": q,
    }
    data = _fetch_external_json(
        "https://www.googleapis.com/youtube/v3/search?" + urlencode(params)
    )

    title_keys = [
        _normalize_title_for_match(t)
        for t in (ko_variants + en_variants)
        if len(_normalize_title_for_match(t)) >= 2
    ]

    items: List[Dict[str, str]] = []
    seen: set[str] = set()
    for entry in (data or {}).get("items") or []:
        vid = str((entry.get("id") or {}).get("videoId") or "").strip()
        if not _is_valid_youtube_id(vid) or vid in seen:
            continue
        snippet = entry.get("snippet") or {}
        vid_title = str(snippet.get("title") or "")
        vid_norm = _normalize_title_for_match(vid_title)
        if title_keys and not any(k in vid_norm for k in title_keys):
            continue
        seen.add(vid)
        items.append({
            "youtube_id": vid,
            "title": vid_title or f"{title or original_title} 예고편",
            "type": "Trailer",
            "language": "ko" if is_korean_movie else ("en" if original_title else "ko"),
        })
    return items


def get_movie_trailers(
    movie_id: str,
    failed_ids: Optional[set[str]] = None,
    tmdb_id: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    raw_id = str(movie_id or "").strip()
    if not raw_id.isascii() or not raw_id.isdigit():
        raise ValueError("영화 ID는 숫자만 입력할 수 있습니다.")

    numeric_id = int(raw_id)
    if numeric_id < 1:
        raise ValueError("영화 ID는 1 이상의 숫자여야 합니다.")

    cache_key = str(numeric_id)
    now = time.monotonic()
    cached = _trailer_cache.get(cache_key)
    if cached and now < cached["expires_at"]:
        all_trailers = cached["trailers"]
    else:
        row = query_one(
            "SELECT movie_id, title, title_eng, year FROM movies WHERE movie_id = %s",
            (numeric_id,),
        )
        if row is None:
            return None

        _, countries_map = _fetch_movie_meta([numeric_id])
        countries = countries_map.get(numeric_id, [])

        title = _clean_media_title(row.get("title"))
        original_title = _clean_media_title(row.get("title_eng"))
        year = str(row["year"]) if row.get("year") is not None else ""

        all_trailers = _search_tmdb_movie_trailers(title, original_title, year, countries=countries, tmdb_id=tmdb_id)
        if not all_trailers:
            all_trailers = _search_youtube_trailers(title, original_title, year, countries=countries)

        ttl = TRAILER_CACHE_TTL_SECONDS if all_trailers else TRAILER_MISS_CACHE_TTL_SECONDS
        _set_bounded_cache(_trailer_cache, cache_key, {
            "expires_at": now + ttl,
            "trailers": all_trailers,
        })

    excluded = failed_ids or set()
    filtered = [t for t in all_trailers if t["youtube_id"] not in excluded]
    return {
        "source": "KMRD",
        "kmrd_movie_id": cache_key,
        "status": "ok",
        "trailers": filtered,
        "items": filtered,
        "exhausted": len(filtered) == 0,
    }


@router.get("/trailers", summary="예고편 후보 조회")
def catalog_trailers(
    movie_id: str = Query(..., description="영화 ID"),
    failed: str = Query(default="", description="재생 실패한 YouTube ID 목록(쉼표 구분)"),
):
    """[목표 응답 키] source='KMRD', kmrd_movie_id, status, trailers[{youtube_id, title, type, language}]"""
    failed_set = {x.strip() for x in (failed or "").split(",") if x.strip()}
    try:
        result = get_movie_trailers(movie_id, failed_ids=failed_set)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if result is None:
        raise HTTPException(status_code=404, detail="해당 ID의 영화를 찾을 수 없습니다.")

    return result