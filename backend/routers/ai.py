"""
====================================================================
[AI 영화 추천 API] 담당 파일: backend/routers/ai.py
====================================================================
AI 추천 화면(ai.html, recommendations.html)과 연결할 추천 로직을 작성하는 곳입니다.
"""
import json
import re
from typing import Any, Dict, List, Optional

import pymysql
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from backend.db import get_db_connection, query_all, query_one

router = APIRouter(prefix="/api/ai", tags=["07. AI 추천 (AI)"])

RECOMMEND_LIMIT = 6
MIN_RATING_COUNT = 20

GENRE_KEYWORDS: Dict[str, List[str]] = {
    "SF": ["sf", "우주", "미래", "외계", "사이버", "시간여행", "로봇"],
    "액션": ["액션", "전투", "추격", "무술", "건물", "폭발"],
    "드라마": ["드라마", "감동", "인생", "성장", "가족", "휴먼"],
    "멜로/로맨스": ["로맨스", "멜로", "사랑", "연애", "첫사랑"],
    "스릴러": ["스릴러", "긴장", "추리", "반전", "서스펜스"],
    "코미디": ["코미디", "웃음", "유머", "개그", "가벼운", "주말"],
    "공포": ["공포", "호러", "귀신", "좀비", "무서운"],
    "애니메이션": ["애니", "애니메이션", "만화"],
    "범죄": ["범죄", "형사", "경찰", "느와르", "강도"],
    "판타지": ["판타지", "마법", "요정", "신화"],
    "미스터리": ["미스터리", "비밀", "사건"],
    "모험": ["모험", "어드벤처", "탐험", "여행"],
}


class RecommendRequest(BaseModel):
    prompt: str = ""
    limit: int = RECOMMEND_LIMIT


def _get_optional_session_user(request: Request) -> Optional[Dict[str, Any]]:
    """로그인 세션이 있으면 사용자 정보를 반환하고, 없으면 None을 반환합니다."""
    try:
        from backend.routers.auth import get_current_user

        user = get_current_user(request)
        if user and user.get("user_id") is not None:
            return user
    except HTTPException:
        return None
    except Exception:
        return None
    return None


def _extract_genres_and_keywords(prompt: str) -> tuple[List[str], List[str]]:
    lowered = prompt.lower()
    matched_genres: List[str] = []

    for genre_name, kws in GENRE_KEYWORDS.items():
        if genre_name.lower() in lowered or any(kw in lowered for kw in kws):
            matched_genres.append(genre_name)

    stop_words = {
        "영화", "추천", "해줘", "해주세요", "알려줘", "보여줘", "같은",
        "비슷한", "볼만한", "재밌는", "재미있는", "작품", "편", "좀", "추천해줘",
    }
    tokens = re.findall(r"[가-힣A-Za-z0-9]{2,}", prompt)
    keywords: List[str] = []
    for tok in tokens:
        cleaned = tok.strip()
        if cleaned.lower() not in stop_words and cleaned not in keywords:
            keywords.append(cleaned)

    return matched_genres, keywords[:4]


def _save_recommended_movies(user_id: int, movie_ids: List[int]) -> int:
    """추천된 영화 ID를 recommended_movies 테이블에 저장합니다."""
    if not movie_ids:
        return 0

    saved_count = 0
    with get_db_connection() as conn:
        try:
            with conn.cursor() as cur:
                for mid in movie_ids:
                    try:
                        cur.execute(
                            """
                            INSERT INTO recommended_movies (user_id, movie_id, created_at)
                            VALUES (%s, %s, NOW())
                            """,
                            (user_id, int(mid)),
                        )
                        saved_count += 1
                    except pymysql.err.IntegrityError:
                        continue
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return saved_count

def _save_chat_history(
    user_id: int, prompt: str, reply: str, items: List[Dict[str, Any]]
) -> int:
    """AI 채팅 질문·답변·추천 영화 목록을 ai_chat_history 테이블에 저장합니다."""
    items_json = json.dumps(items, ensure_ascii=False)
    with get_db_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO ai_chat_history (user_id, prompt, reply, items_json, created_at)
                    VALUES (%s, %s, %s, %s, NOW())
                    """,
                    (user_id, prompt[:500], reply, items_json),
                )
                chat_id = int(cur.lastrowid or 0)
            conn.commit()
            return chat_id
        except Exception:
            conn.rollback()
            raise


@router.post("/recommend", summary="AI 영화 추천 요청")
def recommend(body: RecommendRequest, request: Request):
    prompt = (body.prompt or "").strip()
    if not prompt:
        raise HTTPException(status_code=422, detail="추천 요청 내용을 입력해 주세요.")

    limit = max(1, min(int(body.limit or RECOMMEND_LIMIT), 20))
    matched_genres, keywords = _extract_genres_and_keywords(prompt)

    conditions: List[str] = []
    params: List[Any] = []

    if matched_genres:
        placeholders = ", ".join(["%s"] * len(matched_genres))
        conditions.append(
            f"""
            EXISTS (
                SELECT 1
                FROM movie_genres mg
                JOIN genres g ON g.genre_id = mg.genre_id
                WHERE mg.movie_id = m.movie_id
                  AND g.genre_name IN ({placeholders})
            )
            """
        )
        params.extend(matched_genres)

    for kw in keywords:
        escaped = kw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like_val = f"%{escaped}%"
        conditions.append("(m.title LIKE %s ESCAPE '\\\\' OR m.title_eng LIKE %s ESCAPE '\\\\')")
        params.extend([like_val, like_val])

    rows: List[Dict[str, Any]] = []
    if conditions:
        where_sql = " OR ".join(conditions)
        rows = query_all(
            f"""
            SELECT
                m.movie_id,
                m.title,
                m.title_eng,
                m.year,
                m.grade,
                COALESCE(r.rating_count, 0) AS rating_count,
                r.rating_avg
            FROM movies m
            LEFT JOIN (
                SELECT
                    movie_id,
                    COUNT(*) AS rating_count,
                    ROUND(AVG(rate), 2) AS rating_avg
                FROM kmrd_ratings
                GROUP BY movie_id
                HAVING COUNT(*) >= %s
            ) r ON r.movie_id = m.movie_id
            WHERE ({where_sql})
            ORDER BY COALESCE(r.rating_count, 0) DESC, COALESCE(r.rating_avg, 0) DESC, m.year DESC, m.movie_id DESC
            LIMIT %s
            """,
            tuple([MIN_RATING_COUNT] + params + [limit]),
        )

    if len(rows) < limit:
        existing_ids = {int(r["movie_id"]) for r in rows}
        need = limit - len(rows)
        fallback_rows = query_all(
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
                LIMIT 50
            ) r
            JOIN movies m ON m.movie_id = r.movie_id
            ORDER BY r.rating_avg DESC, r.rating_count DESC
            """,
            (MIN_RATING_COUNT,),
        )
        for fb in fallback_rows:
            mid = int(fb["movie_id"])
            if mid not in existing_ids:
                rows.append(fb)
                existing_ids.add(mid)
                if len(rows) >= limit:
                    break

    movie_ids = [int(r["movie_id"]) for r in rows]
    genre_map: Dict[int, List[str]] = {}
    if movie_ids:
        placeholders = ", ".join(["%s"] * len(movie_ids))
        g_rows = query_all(
            f"""
            SELECT mg.movie_id, g.genre_name
            FROM movie_genres mg
            JOIN genres g ON g.genre_id = mg.genre_id
            WHERE mg.movie_id IN ({placeholders})
            ORDER BY mg.movie_id, g.genre_id
            """,
            tuple(movie_ids),
        )
        for gr in g_rows:
            genre_map.setdefault(int(gr["movie_id"]), []).append(gr["genre_name"])

    items: List[Dict[str, Any]] = []
    for r in rows:
        mid = int(r["movie_id"])
        genres = genre_map.get(mid, [])
        avg_val = r.get("rating_avg")
        reason_parts: List[str] = []
        if matched_genres:
            overlap = [g for g in genres if g in matched_genres]
            if overlap:
                reason_parts.append(f"장르({', '.join(overlap)}) 일치")
        if avg_val is not None:
            reason_parts.append(f"평점 {float(avg_val):.2f}점")
        items.append(
            {
                "movie_id": mid,
                "kmrd_movie_id": str(mid),
                "title": r.get("title") or "",
                "original_title": r.get("title_eng") or "",
                "year": str(r["year"]) if r.get("year") is not None else "",
                "grade": r.get("grade") or "",
                "genres": genres,
                "rating_average": round(float(avg_val), 2) if avg_val is not None else None,
                "rating_count": int(r.get("rating_count") or 0),
                "reason": " · ".join(reason_parts) if reason_parts else "인기 추천 영화",
            }
        )

    session_user = _get_optional_session_user(request)
    saved_count = 0
    if session_user and movie_ids:
        saved_count = _save_recommended_movies(int(session_user["user_id"]), movie_ids)

    genre_desc = f"({', '.join(matched_genres)} 중심) " if matched_genres else ""
    reply = (
        f"'{prompt}' 요청에 맞춰 {genre_desc}추천 영화 {len(items)}편을 골랐어요."
        if items
        else f"'{prompt}' 조건에 맞는 영화를 찾지 못해 인기 영화를 안내해 드려요."
    )
    session_user = _get_optional_session_user(request)
    saved_count = 0
    chat_id = None
    if session_user:
        uid = int(session_user["user_id"])
        if movie_ids:
            saved_count = _save_recommended_movies(uid, movie_ids)
        chat_id = _save_chat_history(uid, prompt, reply, items)

    return {
        "chat_id": chat_id,
        "prompt": prompt,
        "reply": reply,
        "matched_genres": matched_genres,
        "items": items,
        "saved_count": saved_count,
    }

@router.get("/history", summary="내 AI 추천 영화 이력 조회")
def recommendation_history(request: Request, limit: int = 20):
    from backend.routers.auth import get_current_user

    user = get_current_user(request)
    user_id = int(user["user_id"])
    safe_limit = max(1, min(int(limit or 20), 100))

    rows = query_all(
        """
        SELECT
            rm.recommended_movie_id,
            rm.movie_id,
            rm.created_at,
            m.title,
            m.title_eng,
            m.year,
            m.grade
        FROM recommended_movies rm
        JOIN movies m ON m.movie_id = rm.movie_id
        WHERE rm.user_id = %s
        ORDER BY rm.created_at DESC, rm.recommended_movie_id DESC
        LIMIT %s
        """,
        (user_id, safe_limit),
    )

    movie_ids = list({int(r["movie_id"]) for r in rows})
    genre_map: Dict[int, List[str]] = {}
    if movie_ids:
        placeholders = ", ".join(["%s"] * len(movie_ids))
        g_rows = query_all(
            f"""
            SELECT mg.movie_id, g.genre_name
            FROM movie_genres mg
            JOIN genres g ON g.genre_id = mg.genre_id
            WHERE mg.movie_id IN ({placeholders})
            ORDER BY mg.movie_id, g.genre_id
            """,
            tuple(movie_ids),
        )
        for gr in g_rows:
            genre_map.setdefault(int(gr["movie_id"]), []).append(gr["genre_name"])

    items: List[Dict[str, Any]] = []
    for r in rows:
        mid = int(r["movie_id"])
        created = r.get("created_at")
        items.append(
            {
                "recommended_movie_id": int(r["recommended_movie_id"]),
                "movie_id": mid,
                "kmrd_movie_id": str(mid),
                "title": r.get("title") or "",
                "original_title": r.get("title_eng") or "",
                "year": str(r["year"]) if r.get("year") is not None else "",
                "grade": r.get("grade") or "",
                "genres": genre_map.get(mid, []),
                "created_at": created.strftime("%Y-%m-%d %H:%M:%S") if hasattr(created, "strftime") else str(created or ""),
            }
        )

    return {
        "items": items,
        "total": len(items),
    }

@router.get("/chats", summary="내 AI 채팅 내역 조회")
def list_chat_history(request: Request, limit: int = 20):
    from backend.routers.auth import get_current_user

    user = get_current_user(request)
    user_id = int(user["user_id"])
    safe_limit = max(1, min(int(limit or 20), 50))

    rows = query_all(
        """
        SELECT chat_id, prompt, reply, items_json, created_at
        FROM ai_chat_history
        WHERE user_id = %s
        ORDER BY created_at DESC, chat_id DESC
        LIMIT %s
        """,
        (user_id, safe_limit),
    )

    chats: List[Dict[str, Any]] = []
    for r in rows:
        created = r.get("created_at")
        try:
            parsed_items = json.loads(r.get("items_json") or "[]")
            if not isinstance(parsed_items, list):
                parsed_items = []
        except Exception:
            parsed_items = []
        chats.append(
            {
                "chat_id": int(r["chat_id"]),
                "prompt": r.get("prompt") or "",
                "reply": r.get("reply") or "",
                "items": parsed_items,
                "created_at": created.strftime("%Y-%m-%d %H:%M:%S") if hasattr(created, "strftime") else str(created or ""),
            }
        )

    return {"items": chats, "total": len(chats)}
