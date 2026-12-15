"""
====================================================================
[마이페이지 API] 담당 파일: backend/routers/mypage.py
====================================================================
내 정보, 찜한 영화, 볼 영화(워치리스트), 관심 인물 기능을 구현하는 곳입니다.
"""
import re
from typing import Optional
from urllib.parse import urlparse

import pymysql
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from backend.db import get_db_connection, query_all, query_one
from backend.routers.auth import (
    _password_fingerprint,
    get_current_user,
    hash_password,
    is_valid_password,
    set_session_cookie,
    verify_password,
)
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/mypage", tags=["04. 마이페이지 (MyPage)"])


@router.get("/profile", summary="내 프로필 조회")
def get_profile(request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    movie_counts = query_one(
        """
        SELECT
            COALESCE(SUM(CASE WHEN is_favorite = 1 THEN 1 ELSE 0 END), 0) AS favorite_count,
            COALESCE(SUM(CASE WHEN is_watchlist = 1 THEN 1 ELSE 0 END), 0) AS watchlist_count
        FROM user_movies
        WHERE user_id = %s
        """,
        (user_id,),
    ) or {}

    person_count_row = query_one(
        "SELECT COUNT(*) AS cnt FROM favorite_people WHERE user_id = %s",
        (user_id,),
    ) or {}

    rating_count_row = query_one(
        "SELECT COUNT(*) AS cnt FROM ratings WHERE user_id = %s",
        (user_id,),
    ) or {}

    created_at = user.get("created_at")
    created_at_str = (
        created_at.isoformat(sep=" ", timespec="seconds")
        if hasattr(created_at, "isoformat")
        else str(created_at or "")
    )

    return {
        "user_id": user_id,
        "username": user["login_id"],
        "name": user["name"],
        "email": user["email"],
        "nickname": user["nickname"],
        "profile_image": user.get("profile_image") or "",
        "role": user["role"],
        "user_status_id": int(user["user_status_id"]),
        "warning_count": int(user.get("warning_count") or 0),
        "created_at": created_at_str,
        "counts": {
            "favorites": int(movie_counts.get("favorite_count") or 0),
            "watchlist": int(movie_counts.get("watchlist_count") or 0),
            "favorite_people": int(person_count_row.get("cnt") or 0),
            "ratings": int(rating_count_row.get("cnt") or 0),
        },
    }

class MovieToggleRequest(BaseModel):
    movie_id: str

class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    nickname: Optional[str] = None
    profile_image: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None


def _validate_email_address(email: str) -> str:
    cleaned = str(email or "").strip()
    if not cleaned or len(cleaned) > 255 or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
        raise HTTPException(status_code=422, detail="올바른 이메일 주소를 입력해 주세요.")
    return cleaned


def _validate_profile_image_url(url: str) -> str:
    cleaned = str(url or "").strip()
    if not cleaned:
        return ""
    if len(cleaned) > 2048 or any(ch.isspace() for ch in cleaned):
        raise HTTPException(status_code=422, detail="올바른 프로필 이미지 경로를 입력해 주세요.")
    if cleaned.startswith("/assets/"):
        if ".." in cleaned.split("/"):
            raise HTTPException(status_code=422, detail="올바른 프로필 이미지 경로를 입력해 주세요.")
        return cleaned
    parsed = urlparse(cleaned)
    if parsed.scheme in ("http", "https") and parsed.hostname:
        return cleaned
    raise HTTPException(
        status_code=422,
        detail="프로필 이미지는 http(s) URL 또는 /assets/ 경로만 사용할 수 있습니다.",
    )


@router.patch("/profile", summary="내 프로필 수정")
def update_profile(body: ProfileUpdateRequest, request: Request, response: Response):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    set_clauses = []
    params = []
    new_pw_hash: Optional[str] = None

    if body.name is not None:
        name_val = body.name.strip()
        if not name_val or len(name_val) > 50:
            raise HTTPException(status_code=422, detail="이름은 1~50자로 입력해 주세요.")
        set_clauses.append("name = %s")
        params.append(name_val)

    if body.email is not None:
        email_val = _validate_email_address(body.email)
        dup_email = query_one(
            "SELECT user_id FROM users WHERE email = %s AND user_id != %s",
            (email_val, user_id),
        )
        if dup_email is not None:
            raise HTTPException(status_code=409, detail="이미 사용 중인 이메일입니다.")
        set_clauses.append("email = %s")
        params.append(email_val)

    if body.nickname is not None:
        nick_val = body.nickname.strip()
        if not nick_val or len(nick_val) > 50:
            raise HTTPException(status_code=422, detail="닉네임은 1~50자로 입력해 주세요.")
        set_clauses.append("nickname = %s")
        params.append(nick_val)

    if body.profile_image is not None:
        img_val = _validate_profile_image_url(body.profile_image)
        set_clauses.append("profile_image = %s")
        params.append(img_val if img_val else None)

    if body.new_password is not None and body.new_password != "":
        current_pw = body.current_password or ""
        if not current_pw:
            raise HTTPException(
                status_code=422,
                detail="비밀번호를 변경하려면 현재 비밀번호를 입력해 주세요.",
            )
        auth_row = query_one(
            "SELECT password_hash FROM users WHERE user_id = %s",
            (user_id,),
        )
        if auth_row is None or not verify_password(current_pw, auth_row.get("password_hash") or ""):
            raise HTTPException(
                status_code=401,
                detail="현재 비밀번호가 일치하지 않습니다.",
            )
        if not is_valid_password(body.new_password):
            raise HTTPException(
                status_code=422,
                detail="비밀번호는 8~20자이며 영문, 숫자, 특수문자를 모두 포함하고 공백이 없어야 합니다.",
            )
        new_pw_hash = hash_password(body.new_password)
        set_clauses.append("password_hash = %s")
        params.append(new_pw_hash)

    if not set_clauses:
        raise HTTPException(status_code=422, detail="수정할 프로필 항목을 입력해 주세요.")

    params.append(user_id)

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"UPDATE users SET {', '.join(set_clauses)} WHERE user_id = %s",
                    tuple(params),
                )
            conn.commit()
        except pymysql.err.IntegrityError as exc:
            conn.rollback()
            if exc.args and exc.args[0] == 1062:
                raise HTTPException(status_code=409, detail="이미 사용 중인 이메일 또는 닉네임입니다.")
            raise
        except Exception:
            conn.rollback()
            raise

    updated = get_profile(request)
    if new_pw_hash is not None:
        set_session_cookie(
            response=response,
            user_id=user_id,
            role=str(updated.get("role") or user.get("role") or "member"),
            nickname=str(updated.get("nickname") or ""),
            pw_fp=_password_fingerprint(new_pw_hash),
        )
    return {"ok": True, "profile": updated}

def _parse_positive_int_id(raw_id: str, label: str = "영화 ID") -> int:
    value = str(raw_id or "").strip()
    if not value.isascii() or not value.isdigit() or int(value) < 1:
        raise HTTPException(
            status_code=422,
            detail=f"올바른 {label}를 입력해 주세요.",
        )
    return int(value)


@router.get("/favorites", summary="찜한 영화 목록")
def get_favorites(request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    rows = query_all(
        """
        SELECT
            um.movie_id,
            um.is_favorite,
            um.is_watchlist,
            um.created_at,
            m.title,
            m.title_eng,
            m.year,
            m.grade
        FROM user_movies um
        JOIN movies m ON um.movie_id = m.movie_id
        WHERE um.user_id = %s
          AND um.is_favorite = 1
        ORDER BY um.created_at DESC, um.user_movie_id DESC
        """,
        (user_id,),
    )

    items = []
    for row in rows:
        created_at = row.get("created_at")
        items.append(
            {
                "kmrd_movie_id": str(row["movie_id"]),
                "movie_id": int(row["movie_id"]),
                "title": row.get("title") or "",
                "original_title": row.get("title_eng") or "",
                "year": str(row["year"]) if row.get("year") is not None else "",
                "grade": row.get("grade") or "",
                "is_favorite": bool(row.get("is_favorite")),
                "is_watchlist": bool(row.get("is_watchlist")),
                "created_at": (
                    created_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(created_at, "isoformat")
                    else str(created_at or "")
                ),
            }
        )

    return {"items": items, "total": len(items)}


@router.post("/favorites", summary="찜한 영화 추가")
def add_favorite(body: MovieToggleRequest, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])
    movie_id = _parse_positive_int_id(body.movie_id, "영화 ID")

    movie = query_one(
        "SELECT movie_id, title FROM movies WHERE movie_id = %s",
        (movie_id,),
    )
    if movie is None:
        raise HTTPException(status_code=404, detail="해당 영화를 찾을 수 없습니다.")

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT user_movie_id
                    FROM user_movies
                    WHERE user_id = %s AND movie_id = %s
                    """,
                    (user_id, movie_id),
                )
                existing = cursor.fetchone()
                if existing:
                    cursor.execute(
                        """
                        UPDATE user_movies
                        SET is_favorite = 1
                        WHERE user_movie_id = %s
                        """,
                        (existing["user_movie_id"],),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO user_movies (user_id, movie_id, is_favorite, is_watchlist)
                        VALUES (%s, %s, 1, 0)
                        """,
                        (user_id, movie_id),
                    )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {"ok": True, "movie_id": str(movie_id), "is_favorite": True}


@router.delete("/favorites/{movie_id}", summary="찜한 영화 해제")
def remove_favorite(movie_id: str, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])
    numeric_movie_id = _parse_positive_int_id(movie_id, "영화 ID")

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT user_movie_id, is_watchlist
                    FROM user_movies
                    WHERE user_id = %s AND movie_id = %s
                    """,
                    (user_id, numeric_movie_id),
                )
                existing = cursor.fetchone()
                if existing:
                    if int(existing.get("is_watchlist") or 0) == 1:
                        cursor.execute(
                            """
                            UPDATE user_movies
                            SET is_favorite = 0
                            WHERE user_movie_id = %s
                            """,
                            (existing["user_movie_id"],),
                        )
                    else:
                        cursor.execute(
                            """
                            DELETE FROM user_movies
                            WHERE user_movie_id = %s
                            """,
                            (existing["user_movie_id"],),
                        )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {"ok": True, "movie_id": str(numeric_movie_id), "is_favorite": False}

def _set_user_movie_flag(user_id: int, movie_id: int, flag_col: str, enabled: bool) -> None:
    if flag_col not in ("is_favorite", "is_watchlist"):
        raise ValueError("지원하지 않는 영화 상태 컬럼입니다.")

    if enabled:
        movie = query_one(
            "SELECT movie_id FROM movies WHERE movie_id = %s",
            (movie_id,),
        )
        if movie is None:
            raise HTTPException(status_code=404, detail="해당 영화를 찾을 수 없습니다.")

    other_col = "is_watchlist" if flag_col == "is_favorite" else "is_favorite"
    new_val = 1 if enabled else 0

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT user_movie_id, {other_col}
                    FROM user_movies
                    WHERE user_id = %s AND movie_id = %s
                    """,
                    (user_id, movie_id),
                )
                existing = cursor.fetchone()
                if existing:
                    if not enabled and int(existing.get(other_col) or 0) == 0:
                        cursor.execute(
                            "DELETE FROM user_movies WHERE user_movie_id = %s",
                            (existing["user_movie_id"],),
                        )
                    else:
                        cursor.execute(
                            f"UPDATE user_movies SET {flag_col} = %s WHERE user_movie_id = %s",
                            (new_val, existing["user_movie_id"]),
                        )
                elif enabled:
                    fav_val = 1 if flag_col == "is_favorite" else 0
                    watch_val = 1 if flag_col == "is_watchlist" else 0
                    cursor.execute(
                        """
                        INSERT INTO user_movies (user_id, movie_id, is_favorite, is_watchlist)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (user_id, movie_id, fav_val, watch_val),
                    )
            conn.commit()
        except Exception:
            conn.rollback()
            raise


@router.get("/watchlist", summary="볼 영화(워치리스트) 목록")
def get_watchlist(request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    rows = query_all(
        """
        SELECT
            um.movie_id,
            um.is_favorite,
            um.is_watchlist,
            um.created_at,
            m.title,
            m.title_eng,
            m.year,
            m.grade
        FROM user_movies um
        JOIN movies m ON um.movie_id = m.movie_id
        WHERE um.user_id = %s
          AND um.is_watchlist = 1
        ORDER BY um.created_at DESC, um.user_movie_id DESC
        """,
        (user_id,),
    )

    items = []
    for row in rows:
        created_at = row.get("created_at")
        items.append(
            {
                "kmrd_movie_id": str(row["movie_id"]),
                "movie_id": int(row["movie_id"]),
                "title": row.get("title") or "",
                "original_title": row.get("title_eng") or "",
                "year": str(row["year"]) if row.get("year") is not None else "",
                "grade": row.get("grade") or "",
                "is_favorite": bool(row.get("is_favorite")),
                "is_watchlist": bool(row.get("is_watchlist")),
                "created_at": (
                    created_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(created_at, "isoformat")
                    else str(created_at or "")
                ),
            }
        )

    return {"items": items, "total": len(items)}


@router.post("/watchlist", summary="볼 영화(워치리스트) 추가")
def add_watchlist(body: MovieToggleRequest, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])
    movie_id = _parse_positive_int_id(body.movie_id, "영화 ID")

    _set_user_movie_flag(user_id, movie_id, "is_watchlist", True)
    return {"ok": True, "movie_id": str(movie_id), "is_watchlist": True}


@router.delete("/watchlist/{movie_id}", summary="볼 영화(워치리스트) 해제")
def remove_watchlist(movie_id: str, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])
    numeric_movie_id = _parse_positive_int_id(movie_id, "영화 ID")

    _set_user_movie_flag(user_id, numeric_movie_id, "is_watchlist", False)
    return {"ok": True, "movie_id": str(numeric_movie_id), "is_watchlist": False}

class PersonToggleRequest(BaseModel):
    person_id: str


@router.get("/favorite-people", summary="관심 인물 목록")
def get_favorite_people(request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    rows = query_all(
        """
        SELECT
            fp.people_id,
            fp.created_at,
            p.korean,
            p.original
        FROM favorite_people fp
        JOIN people p ON fp.people_id = p.people_id
        WHERE fp.user_id = %s
        ORDER BY fp.created_at DESC, fp.favorite_id DESC
        """,
        (user_id,),
    )

    items = []
    for row in rows:
        created_at = row.get("created_at")
        items.append(
            {
                "kmrd_person_id": str(row["people_id"]),
                "person_id": int(row["people_id"]),
                "name": row.get("korean") or row.get("original") or "",
                "original_name": row.get("original") or "",
                "created_at": (
                    created_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(created_at, "isoformat")
                    else str(created_at or "")
                ),
            }
        )

    return {"items": items, "total": len(items)}


@router.post("/favorite-people", summary="관심 인물 추가")
def add_favorite_person(body: PersonToggleRequest, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])
    person_id = _parse_positive_int_id(body.person_id, "인물 ID")

    person = query_one(
        "SELECT people_id FROM people WHERE people_id = %s",
        (person_id,),
    )
    if person is None:
        raise HTTPException(status_code=404, detail="해당 인물을 찾을 수 없습니다.")

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT favorite_id
                    FROM favorite_people
                    WHERE user_id = %s AND people_id = %s
                    """,
                    (user_id, person_id),
                )
                if cursor.fetchone() is None:
                    cursor.execute(
                        """
                        INSERT INTO favorite_people (user_id, people_id)
                        VALUES (%s, %s)
                        """,
                        (user_id, person_id),
                    )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {"ok": True, "person_id": str(person_id), "is_favorite": True}


@router.delete("/favorite-people/{person_id}", summary="관심 인물 해제")
def remove_favorite_person(person_id: str, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])
    numeric_person_id = _parse_positive_int_id(person_id, "인물 ID")

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM favorite_people
                    WHERE user_id = %s AND people_id = %s
                    """,
                    (user_id, numeric_person_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {"ok": True, "person_id": str(numeric_person_id), "is_favorite": False}

class RatingUpsertRequest(BaseModel):
    movie_id: str
    rate: int


def _validate_rating_score(rate: int) -> int:
    if isinstance(rate, bool) or not isinstance(rate, int) or rate < 1 or rate > 10:
        raise HTTPException(
            status_code=422,
            detail="별점은 1부터 10 사이의 정수로 입력해 주세요.",
        )
    return rate


@router.get("/ratings", summary="내 영화 별점 목록")
def get_my_ratings(request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    rows = query_all(
        """
        SELECT
            r.rating_id,
            r.movie_id,
            r.rate,
            r.rated_at,
            m.title,
            m.title_eng,
            m.year,
            m.grade
        FROM ratings r
        JOIN movies m ON r.movie_id = m.movie_id
        WHERE r.user_id = %s
        ORDER BY r.rated_at DESC, r.rating_id DESC
        """,
        (user_id,),
    )

    items = []
    for row in rows:
        rated_at = row.get("rated_at")
        items.append(
            {
                "rating_id": int(row["rating_id"]),
                "kmrd_movie_id": str(row["movie_id"]),
                "movie_id": int(row["movie_id"]),
                "title": row.get("title") or "",
                "original_title": row.get("title_eng") or "",
                "year": str(row["year"]) if row.get("year") is not None else "",
                "grade": row.get("grade") or "",
                "rate": int(row["rate"]),
                "rated_at": (
                    rated_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(rated_at, "isoformat")
                    else str(rated_at or "")
                ),
            }
        )

    return {"items": items, "total": len(items)}


@router.post("/ratings", summary="내 영화 별점 등록·수정")
def upsert_my_rating(body: RatingUpsertRequest, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])
    movie_id = _parse_positive_int_id(body.movie_id, "영화 ID")
    rate = _validate_rating_score(body.rate)

    movie = query_one(
        "SELECT movie_id FROM movies WHERE movie_id = %s",
        (movie_id,),
    )
    if movie is None:
        raise HTTPException(status_code=404, detail="해당 영화를 찾을 수 없습니다.")

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT rating_id
                    FROM ratings
                    WHERE user_id = %s AND movie_id = %s
                    """,
                    (user_id, movie_id),
                )
                existing = cursor.fetchone()
                if existing:
                    cursor.execute(
                        """
                        UPDATE ratings
                        SET rate = %s, rated_at = CURRENT_TIMESTAMP()
                        WHERE rating_id = %s
                        """,
                        (rate, existing["rating_id"]),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO ratings (user_id, movie_id, rate)
                        VALUES (%s, %s, %s)
                        """,
                        (user_id, movie_id, rate),
                    )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "movie_id": str(movie_id),
        "rate": rate,
    }


@router.delete("/ratings/{movie_id}", summary="내 영화 별점 삭제")
def delete_my_rating(movie_id: str, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])
    numeric_movie_id = _parse_positive_int_id(movie_id, "영화 ID")

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM ratings
                    WHERE user_id = %s AND movie_id = %s
                    """,
                    (user_id, numeric_movie_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "movie_id": str(numeric_movie_id),
        "deleted": True,
    }