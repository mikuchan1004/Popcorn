"""
====================================================================
[자유게시판 API] 담당 파일: backend/routers/board.py
====================================================================
팀에서 직접 설계·구현하는 게시판 영역의 시작 뼈대입니다.
URL이나 필드는 팀 회의 결과에 맞게 자유롭게 바꾸셔도 됩니다.
"""
import re
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from backend.db import  get_db_connection, query_all, query_one
from backend.routers.auth import get_current_user
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/board", tags=["03. 게시판 (Board)"])


class PostCreateRequest(BaseModel):
    title: str
    content: str
    image_path: Optional[str] = None


POST_IMAGE_PATH_RE = re.compile(r"^/assets/uploads/posts/[0-9a-f]{32}\.(jpg|png|webp|gif)$")


def _validate_post_image_path(raw_image: str) -> Optional[str]:
    cleaned = (raw_image or "").strip()
    if not cleaned:
        return None
    if len(cleaned) > 2048 or ".." in cleaned or not POST_IMAGE_PATH_RE.fullmatch(cleaned):
        raise HTTPException(
            status_code=422,
            detail="올바른 첨부 이미지 경로가 아닙니다. (/assets/uploads/posts/...)",
        )
    return cleaned


class PostUpdateRequest(BaseModel):
    title: str
    content: str
    image_path: Optional[str] = None


@router.get("/posts", summary="게시글 목록 조회")
def list_posts(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    q: Optional[str] = Query(default=None),
    field: str = Query(default="title", description="검색 기준: title 또는 author"),
):
    raw_q = q.default if hasattr(q, "default") else q
    keyword = (raw_q or "").strip()
    search_field = (field or "title").strip().lower()
    where_sql = ""
    params = []

    if keyword:
        escaped = (
            keyword.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        like_val = f"%{escaped}%"
        if search_field == "author":
            where_sql = " WHERE COALESCE(u.nickname, u.login_id, '') LIKE %s ESCAPE '\\\\'"
            params.append(like_val)
        else:
            where_sql = " WHERE (p.title LIKE %s ESCAPE '\\\\' OR p.content LIKE %s ESCAPE '\\\\')"
            params.extend([like_val, like_val])

    total_row = query_one(
        f"SELECT COUNT(*) AS cnt FROM posts p LEFT JOIN users u ON p.user_id = u.user_id{where_sql}",
        tuple(params),
    ) or {}
    total = int(total_row.get("cnt") or 0)

    offset = (page - 1) * size
    rows = query_all(
        f"""
        SELECT
            p.post_id,
            p.user_id,
            p.title,
            p.content,
            p.image_path,
            p.view_count,
            p.created_at,
            p.updated_at,
            COALESCE(u.login_id, '') AS login_id,
            COALESCE(u.nickname, u.login_id, '') AS author
        FROM posts p
        LEFT JOIN users u ON p.user_id = u.user_id
        {where_sql}
        ORDER BY p.created_at DESC, p.post_id DESC
        LIMIT %s OFFSET %s
        """,
        tuple(params + [size, offset]),
    )

    items = []
    for row in rows:
        created_at = row.get("created_at")
        updated_at = row.get("updated_at")
        items.append(
            {
                "id": int(row["post_id"]),
                "post_id": int(row["post_id"]),
                "user_id": int(row["user_id"]),
                "login_id": row.get("login_id") or "",
                "title": row.get("title") or "",
                "content": row.get("content") or "",
                "image_path": row.get("image_path") or "",
                "author": row.get("author") or "",
                "views": int(row.get("view_count") or 0),
                "view_count": int(row.get("view_count") or 0),
                "created_at": (
                    created_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(created_at, "isoformat")
                    else str(created_at or "")
                ),
                "updated_at": (
                    updated_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(updated_at, "isoformat")
                    else str(updated_at or "")
                ),
            }
        )

    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size,
    }

@router.get("/posts/{post_id}", summary="게시글 상세 조회")
def get_post(post_id: int):
    if post_id < 1:
        raise HTTPException(status_code=400, detail="게시글 ID는 1 이상의 정수여야 합니다.")

    row = query_one(
        """
        SELECT
            p.post_id,
            p.user_id,
            p.title,
            p.content,
            p.image_path,
            p.view_count,
            p.created_at,
            p.updated_at,
            COALESCE(u.nickname, u.login_id, '') AS author
        FROM posts p
        LEFT JOIN users u ON p.user_id = u.user_id
        WHERE p.post_id = %s
        """,
        (post_id,),
    )
    if row is None:
        raise HTTPException(status_code=404, detail="해당 게시글을 찾을 수 없습니다.")

    next_views = int(row.get("view_count") or 0) + 1
    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE posts SET view_count = view_count + 1 WHERE post_id = %s",
                    (post_id,),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    created_at = row.get("created_at")
    updated_at = row.get("updated_at")

    return {
        "id": int(row["post_id"]),
        "post_id": int(row["post_id"]),
        "user_id": int(row["user_id"]),
        "title": row.get("title") or "",
        "content": row.get("content") or "",
        "image_path": row.get("image_path") or "",
        "author": row.get("author") or "",
        "views": next_views,
        "view_count": next_views,
        "created_at": (
            created_at.isoformat(sep=" ", timespec="seconds")
            if hasattr(created_at, "isoformat")
            else str(created_at or "")
        ),
        "updated_at": (
            updated_at.isoformat(sep=" ", timespec="seconds")
            if hasattr(updated_at, "isoformat")
            else str(updated_at or "")
        ),
    }

@router.post("/posts", summary="게시글 작성")
def create_post(body: PostCreateRequest, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    title = (body.title or "").strip()
    content = (body.content or "").strip()
    image_path = _validate_post_image_path(body.image_path or "")

    if not title or len(title) > 255:
        raise HTTPException(
            status_code=422,
            detail="제목은 1자 이상 255자 이하로 입력해 주세요.",
        )
    if not content or len(content) > 20000:
        raise HTTPException(
            status_code=422,
            detail="내용은 1자 이상 20000자 이하로 입력해 주세요.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO posts (user_id, title, content, image_path)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (user_id, title, content, image_path),
                )
                new_id = int(cursor.lastrowid)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    author = user.get("nickname") or user.get("login_id") or ""
    return {
        "ok": True,
        "id": new_id,
        "post_id": new_id,
        "user_id": user_id,
        "author": author,
        "title": title,
        "content": content,
        "image_path": image_path or "",
    }

@router.put("/posts/{post_id}", summary="게시글 수정")
def update_post(post_id: int, body: PostUpdateRequest, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    if post_id < 1:
        raise HTTPException(status_code=400, detail="게시글 ID는 1 이상의 정수여야 합니다.")

    existing = query_one(
        "SELECT post_id, user_id FROM posts WHERE post_id = %s",
        (post_id,),
    )
    if existing is None:
        raise HTTPException(status_code=404, detail="해당 게시글을 찾을 수 없습니다.")

    if int(existing["user_id"]) != user_id:
        raise HTTPException(status_code=403, detail="본인이 작성한 게시글만 수정할 수 있습니다.")

    title = (body.title or "").strip()
    content = (body.content or "").strip()
    image_path = _validate_post_image_path(body.image_path or "")

    if not title or len(title) > 255:
        raise HTTPException(
            status_code=422,
            detail="제목은 1자 이상 255자 이하로 입력해 주세요.",
        )
    if not content or len(content) > 20000:
        raise HTTPException(
            status_code=422,
            detail="내용은 1자 이상 20000자 이하로 입력해 주세요.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE posts
                    SET title = %s,
                        content = %s,
                        image_path = %s,
                        updated_at = CURRENT_TIMESTAMP()
                    WHERE post_id = %s
                    """,
                    (title, content, image_path, post_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "id": post_id,
        "post_id": post_id,
        "title": title,
        "content": content,
        "image_path": image_path or "",
    }

@router.delete("/posts/{post_id}", summary="게시글 삭제")
def delete_post(post_id: int, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    if post_id < 1:
        raise HTTPException(status_code=400, detail="게시글 ID는 1 이상의 정수여야 합니다.")

    existing = query_one(
        "SELECT post_id, user_id FROM posts WHERE post_id = %s",
        (post_id,),
    )
    if existing is None:
        raise HTTPException(status_code=404, detail="해당 게시글을 찾을 수 없습니다.")

    is_admin = str(user.get("role") or "").strip().lower() == "admin"
    if int(existing["user_id"]) != user_id and not is_admin:
        raise HTTPException(status_code=403, detail="본인이 작성한 게시글만 삭제할 수 있습니다.")

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM posts WHERE post_id = %s",
                    (post_id,),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "id": post_id,
        "post_id": post_id,
        "deleted": True,
    }