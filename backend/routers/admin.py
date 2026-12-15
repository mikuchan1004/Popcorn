"""
====================================================================
[관리자 API] 담당 파일: backend/routers/admin.py
====================================================================
관리자 대시보드, 영화 등록/수정, 회원 관리, 문의 답변 기능을 구현하는 곳입니다.
[주의] 실제 구현 시 반드시 로그인 세션과 관리자(admin) 권한을 먼저 검사하세요!
"""
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from backend.config import BASE_DIR
from backend.db import get_db_connection,  query_all, query_one
from backend.routers.auth import get_current_user

router = APIRouter(prefix="/api/admin", tags=["06. 관리자 (Admin)"])


def require_admin(request: Request) -> dict:
    user = get_current_user(request)
    role = str(user.get("role") or "").strip().lower()
    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="관리자 권한이 필요한 요청입니다.",
        )
    return user


@router.get("/summary", summary="관리자 대시보드 요약")
def admin_summary(request: Request):
    require_admin(request)

    users_row = query_one(
        """
        SELECT
            COUNT(*) AS total_users,
            SUM(CASE WHEN user_status_id = 3 THEN 1 ELSE 0 END) AS suspended_users
        FROM users
        """
    ) or {}
    inquiries_row = query_one(
        """
        SELECT
            COUNT(*) AS total_inquiries,
            SUM(
                CASE
                    WHEN inquiry_status_id <> 2 AND (answer IS NULL OR TRIM(answer) = '')
                    THEN 1 ELSE 0
                END
            ) AS pending_inquiries
        FROM inquiries
        """
    ) or {}
    notices_row = query_one("SELECT COUNT(*) AS total_notices FROM notices") or {}
    posts_row = query_one("SELECT COUNT(*) AS total_posts FROM posts") or {}

    return {
        "total_users": int(users_row.get("total_users") or 0),
        "suspended_users": int(users_row.get("suspended_users") or 0),
        "total_inquiries": int(inquiries_row.get("total_inquiries") or 0),
        "pending_inquiries": int(inquiries_row.get("pending_inquiries") or 0),
        "total_notices": int(notices_row.get("total_notices") or 0),
        "total_posts": int(posts_row.get("total_posts") or 0),
    }


STATUS_FILTER_MAP = {
    "1": 1,
    "active": 1,
    "normal": 1,
    "정상": 1,
    "2": 2,
    "warned": 2,
    "warning": 2,
    "경고": 2,
    "3": 3,
    "suspended": 3,
    "정지": 3,
}


@router.get("/users", summary="회원 목록 조회")
def admin_users(
    request: Request,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    q: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
):
    require_admin(request)

    raw_page = page.default if hasattr(page, "default") else page
    raw_size = size.default if hasattr(size, "default") else size
    raw_q = q.default if hasattr(q, "default") else q
    raw_status = status.default if hasattr(status, "default") else status

    page_num = max(1, int(raw_page or 1))
    size_num = min(100, max(1, int(raw_size or 20)))
    keyword = (raw_q or "").strip()
    status_key = (raw_status or "").strip().lower()

    conditions = []
    params = []

    if status_key and status_key not in ("all", "전체"):
        mapped_status_id = STATUS_FILTER_MAP.get(status_key)
        if mapped_status_id is None:
            raise HTTPException(
                status_code=422,
                detail="지원하지 않는 회원 상태 필터입니다.",
            )
        conditions.append("u.user_status_id = %s")
        params.append(mapped_status_id)

    if keyword:
        escaped = (
            keyword.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        like_val = f"%{escaped}%"
        conditions.append(
            "(u.login_id LIKE %s ESCAPE '\\\\' OR u.name LIKE %s ESCAPE '\\\\' "
            "OR u.nickname LIKE %s ESCAPE '\\\\' OR u.email LIKE %s ESCAPE '\\\\')"
        )
        params.extend([like_val, like_val, like_val, like_val])

    where_sql = (" WHERE " + " AND ".join(conditions)) if conditions else ""

    total_row = query_one(
        f"SELECT COUNT(*) AS cnt FROM users u{where_sql}",
        tuple(params),
    ) or {}
    total = int(total_row.get("cnt") or 0)

    offset = (page_num - 1) * size_num
    rows = query_all(
        f"""
        SELECT
            u.user_id,
            u.login_id,
            u.name,
            u.email,
            u.nickname,
            u.role,
            u.user_status_id,
            COALESCE(us.status_name, '') AS status_name,
            u.warning_count,
            u.created_at
        FROM users u
        LEFT JOIN user_status us ON u.user_status_id = us.user_status_id
        {where_sql}
        ORDER BY u.user_id DESC
        LIMIT %s OFFSET %s
        """,
        tuple(params + [size_num, offset]),
    )

    items = []
    for row in rows:
        created_at = row.get("created_at")
        items.append(
            {
                "user_id": int(row["user_id"]),
                "username": row.get("login_id") or "",
                "login_id": row.get("login_id") or "",
                "name": row.get("name") or "",
                "email": row.get("email") or "",
                "nickname": row.get("nickname") or "",
                "role": row.get("role") or "member",
                "user_status_id": int(row.get("user_status_id") or 1),
                "status_name": row.get("status_name") or "",
                "warning_count": int(row.get("warning_count") or 0),
                "created_at": (
                    created_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(created_at, "isoformat")
                    else str(created_at or "")
                ),
            }
        )

    return {
        "items": items,
        "total": total,
        "page": page_num,
        "size": size_num,
    }

INQUIRY_STATUS_FILTER_MAP = {
    "1": 1,
    "pending": 1,
    "waiting": 1,
    "답변 대기": 1,
    "미답변": 1,
    "2": 2,
    "answered": 2,
    "done": 2,
    "답변 완료": 2,
    "완료": 2,
}


@router.get("/inquiries", summary="전체 문의 목록 조회")
def admin_inquiries(
    request: Request,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    q: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
):
    require_admin(request)

    raw_page = page.default if hasattr(page, "default") else page
    raw_size = size.default if hasattr(size, "default") else size
    raw_q = q.default if hasattr(q, "default") else q
    raw_status = status.default if hasattr(status, "default") else status

    page_num = max(1, int(raw_page or 1))
    size_num = min(100, max(1, int(raw_size or 20)))
    keyword = (raw_q or "").strip()
    status_key = (raw_status or "").strip().lower()

    conditions = []
    params = []

    if status_key and status_key not in ("all", "전체"):
        if status_key == "pending":
            conditions.append("i.inquiry_status_id <> 2 AND (i.answer IS NULL OR TRIM(i.answer) = '')")
        else:
            mapped_status_id = INQUIRY_STATUS_FILTER_MAP.get(status_key)
            if mapped_status_id is None:
                raise HTTPException(
                    status_code=422,
                    detail="지원하지 않는 문의 상태 필터입니다.",
                )
            conditions.append("i.inquiry_status_id = %s")
            params.append(mapped_status_id)

    if keyword:
        escaped = (
            keyword.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        like_val = f"%{escaped}%"
        conditions.append(
            "(i.title LIKE %s ESCAPE '\\\\' OR i.content LIKE %s ESCAPE '\\\\' "
            "OR i.category LIKE %s ESCAPE '\\\\' OR u.login_id LIKE %s ESCAPE '\\\\' "
            "OR u.nickname LIKE %s ESCAPE '\\\\')"
        )
        params.extend([like_val, like_val, like_val, like_val, like_val])

    where_sql = (" WHERE " + " AND ".join(conditions)) if conditions else ""

    total_row = query_one(
        f"""
        SELECT COUNT(*) AS cnt
        FROM inquiries i
        LEFT JOIN users u ON i.user_id = u.user_id
        {where_sql}
        """,
        tuple(params),
    ) or {}
    total = int(total_row.get("cnt") or 0)

    pending_row = query_one(
        """
        SELECT
            SUM(
                CASE
                    WHEN inquiry_status_id <> 2 AND (answer IS NULL OR TRIM(answer) = '')
                    THEN 1 ELSE 0
                END
            ) AS pending_count
        FROM inquiries
        """
    ) or {}
    pending_count = int(pending_row.get("pending_count") or 0)

    offset = (page_num - 1) * size_num
    rows = query_all(
        f"""
        SELECT
            i.inquiry_id,
            i.user_id,
            COALESCE(u.login_id, '') AS username,
            COALESCE(u.nickname, u.login_id, '') AS nickname,
            i.category,
            i.title,
            i.content,
            i.answer,
            i.admin_id,
            i.inquiry_status_id,
            COALESCE(s.status_name, '답변 대기') AS status_name,
            i.created_at,
            i.answered_at
        FROM inquiries i
        LEFT JOIN users u ON i.user_id = u.user_id
        LEFT JOIN inquiry_status s ON i.inquiry_status_id = s.inquiry_status_id
        {where_sql}
        ORDER BY i.created_at DESC, i.inquiry_id DESC
        LIMIT %s OFFSET %s
        """,
        tuple(params + [size_num, offset]),
    )

    items = []
    for row in rows:
        created_at = row.get("created_at")
        answered_at = row.get("answered_at")
        items.append(
            {
                "id": int(row["inquiry_id"]),
                "inquiry_id": int(row["inquiry_id"]),
                "user_id": int(row["user_id"]),
                "username": row.get("username") or "",
                "nickname": row.get("nickname") or "",
                "category": row.get("category") or "",
                "title": row.get("title") or "",
                "content": row.get("content") or "",
                "answer": row.get("answer") or "",
                "admin_id": int(row["admin_id"]) if row.get("admin_id") is not None else None,
                "inquiry_status_id": int(row.get("inquiry_status_id") or 1),
                "status_name": row.get("status_name") or "답변 대기",
                "created_at": (
                    created_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(created_at, "isoformat")
                    else str(created_at or "")
                ),
                "answered_at": (
                    answered_at.isoformat(sep=" ", timespec="seconds")
                    if hasattr(answered_at, "isoformat") and answered_at is not None
                    else ""
                ),
            }
        )

    return {
        "items": items,
        "total": total,
        "pending_count": pending_count,
        "page": page_num,
        "size": size_num,
    }

class InquiryAnswerRequest(BaseModel):
    answer: str


@router.get("/inquiries/{inquiry_id}", summary="1:1 문의 단건 조회")
def get_admin_inquiry(inquiry_id: int, request: Request):
    require_admin(request)

    if inquiry_id < 1:
        raise HTTPException(
            status_code=400,
            detail="문의 ID는 1 이상의 정수여야 합니다.",
        )

    row = query_one(
        """
        SELECT
            i.inquiry_id,
            i.user_id,
            COALESCE(u.login_id, '') AS username,
            COALESCE(u.nickname, u.login_id, '') AS nickname,
            i.category,
            i.title,
            i.content,
            i.answer,
            i.admin_id,
            i.inquiry_status_id,
            COALESCE(s.status_name, '답변 대기') AS status_name,
            i.created_at,
            i.answered_at
        FROM inquiries i
        LEFT JOIN users u ON i.user_id = u.user_id
        LEFT JOIN inquiry_status s ON i.inquiry_status_id = s.inquiry_status_id
        WHERE i.inquiry_id = %s
        """,
        (inquiry_id,),
    )
    if row is None:
        raise HTTPException(
            status_code=404,
            detail="해당 문의를 찾을 수 없습니다.",
        )

    created_at = row.get("created_at")
    answered_at = row.get("answered_at")
    return {
        "ok": True,
        "id": int(row["inquiry_id"]),
        "inquiry_id": int(row["inquiry_id"]),
        "user_id": int(row["user_id"]),
        "username": row.get("username") or "",
        "nickname": row.get("nickname") or "",
        "category": row.get("category") or "",
        "title": row.get("title") or "",
        "content": row.get("content") or "",
        "answer": row.get("answer") or "",
        "admin_id": int(row["admin_id"]) if row.get("admin_id") is not None else None,
        "inquiry_status_id": int(row.get("inquiry_status_id") or 1),
        "status_name": row.get("status_name") or "답변 대기",
        "created_at": (
            created_at.isoformat(sep=" ", timespec="seconds")
            if hasattr(created_at, "isoformat")
            else str(created_at or "")
        ),
        "answered_at": (
            answered_at.isoformat(sep=" ", timespec="seconds")
            if hasattr(answered_at, "isoformat") and answered_at is not None
            else ""
        ),
    }


@router.post("/inquiries/{inquiry_id}/answer", summary="1:1 문의 답변 등록/수정")
def answer_inquiry(inquiry_id: int, body: InquiryAnswerRequest, request: Request):
    admin_user = require_admin(request)
    admin_id = int(admin_user["user_id"])

    if inquiry_id < 1:
        raise HTTPException(
            status_code=400,
            detail="문의 ID는 1 이상의 정수여야 합니다.",
        )

    answer_text = (body.answer or "").strip()
    if not answer_text or len(answer_text) > 10000:
        raise HTTPException(
            status_code=422,
            detail="답변 내용은 1자 이상 10000자 이하로 입력해 주세요.",
        )

    existing = query_one(
        "SELECT inquiry_id FROM inquiries WHERE inquiry_id = %s",
        (inquiry_id,),
    )
    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="해당 문의를 찾을 수 없습니다.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE inquiries
                    SET
                        answer = %s,
                        admin_id = %s,
                        inquiry_status_id = 2,
                        answered_at = CURRENT_TIMESTAMP()
                    WHERE inquiry_id = %s
                    """,
                    (answer_text, admin_id, inquiry_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "id": inquiry_id,
        "inquiry_id": inquiry_id,
        "admin_id": admin_id,
        "answer": answer_text,
        "inquiry_status_id": 2,
        "status_name": "답변 완료",
    }


@router.delete("/inquiries/{inquiry_id}", summary="1:1 문의 삭제")
def delete_admin_inquiry(inquiry_id: int, request: Request):
    require_admin(request)

    if inquiry_id < 1:
        raise HTTPException(
            status_code=400,
            detail="문의 ID는 1 이상의 정수여야 합니다.",
        )

    existing = query_one(
        "SELECT inquiry_id FROM inquiries WHERE inquiry_id = %s",
        (inquiry_id,),
    )
    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="해당 문의를 찾을 수 없습니다.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM inquiries WHERE inquiry_id = %s",
                    (inquiry_id,),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "id": inquiry_id,
        "inquiry_id": inquiry_id,
        "deleted": True,
    }

class UserStatusUpdateRequest(BaseModel):
    action: str


@router.post("/users/{user_id}/status", summary="회원 경고·상태·권한 관리")
def update_user_status(user_id: int, body: UserStatusUpdateRequest, request: Request):
    admin_user = require_admin(request)
    actor_id = int(admin_user["user_id"])

    if user_id < 1:
        raise HTTPException(
            status_code=400,
            detail="회원 ID는 1 이상의 정수여야 합니다.",
        )

    action = (body.action or "").strip().lower()
    allowed_actions = {
        "warn",
        "unwarn",
        "suspend",
        "unsuspend",
        "promote_admin",
        "demote_member",
    }
    if action not in allowed_actions:
        raise HTTPException(
            status_code=422,
            detail="지원하지 않는 회원 관리 액션입니다.",
        )

    if action in ("suspend", "demote_member", "warn") and actor_id == user_id:
        raise HTTPException(
            status_code=400,
            detail="자기 자신의 계정에 경고·정지·권한 해제를 적용할 수 없습니다.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT user_id, login_id, role, user_status_id, warning_count
                    FROM users
                    WHERE user_id = %s
                    FOR UPDATE
                    """,
                    (user_id,),
                )
                target = cursor.fetchone()
                if target is None:
                    raise HTTPException(
                        status_code=404,
                        detail="해당 회원을 찾을 수 없습니다.",
                    )

                role = str(target.get("role") or "member").strip().lower()
                status_id = int(target.get("user_status_id") or 1)
                warning_count = max(0, int(target.get("warning_count") or 0))
                was_active_admin = role == "admin" and status_id != 3

                if action == "warn":
                    warning_count += 1
                    if warning_count >= 10:
                        status_id = 3
                    elif status_id != 3:
                        status_id = 2
                elif action == "unwarn":
                    warning_count = max(0, warning_count - 1)
                    if warning_count == 0 and status_id == 2:
                        status_id = 1
                elif action == "suspend":
                    status_id = 3
                elif action == "unsuspend":
                    status_id = 2 if warning_count > 0 else 1
                elif action == "promote_admin":
                    role = "admin"
                elif action == "demote_member":
                    role = "member"

                will_be_active_admin = role == "admin" and status_id != 3
                if was_active_admin and not will_be_active_admin:
                    cursor.execute(
                        """
                        SELECT COUNT(*) AS cnt
                        FROM users
                        WHERE LOWER(role) = 'admin' AND user_status_id != 3 AND user_id != %s
                        """,
                        (user_id,),
                    )
                    other_admins = int((cursor.fetchone() or {}).get("cnt") or 0)
                    if other_admins < 1:
                        raise HTTPException(
                            status_code=400,
                            detail="마지막 활성 관리자 계정은 정지하거나 권한을 해제할 수 없습니다.",
                        )

                cursor.execute(
                    """
                    UPDATE users
                    SET
                        role = %s,
                        user_status_id = %s,
                        warning_count = %s
                    WHERE user_id = %s
                    """,
                    (role, status_id, warning_count, user_id),
                )
            conn.commit()
        except HTTPException:
            conn.rollback()
            raise
        except Exception:
            conn.rollback()
            raise

    status_row = query_one(
        "SELECT status_name FROM user_status WHERE user_status_id = %s",
        (status_id,),
    ) or {}

    return {
        "ok": True,
        "user_id": user_id,
        "role": role,
        "user_status_id": status_id,
        "status_name": status_row.get("status_name") or "",
        "warning_count": warning_count,
    }

class NoticeCreateRequest(BaseModel):
    title: str
    content: str


@router.post("/notices", summary="공지사항 등록")
def create_admin_notice(body: NoticeCreateRequest, request: Request):
    admin_user = require_admin(request)
    admin_id = int(admin_user["user_id"])

    title = (body.title or "").strip()
    content = (body.content or "").strip()

    if not title or len(title) > 255:
        raise HTTPException(
            status_code=422,
            detail="공지 제목은 1자 이상 255자 이하로 입력해 주세요.",
        )
    if not content or len(content) > 20000:
        raise HTTPException(
            status_code=422,
            detail="공지 내용은 1자 이상 20000자 이하로 입력해 주세요.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO notices (user_id, title, content, view_count)
                    VALUES (%s, %s, %s, 0)
                    """,
                    (admin_id, title, content),
                )
                notice_id = int(cursor.lastrowid)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "id": notice_id,
        "notice_id": notice_id,
        "user_id": admin_id,
        "title": title,
        "content": content,
    }


@router.get("/notices/{notice_id}", summary="공지사항 단건 조회")
def get_admin_notice(notice_id: int, request: Request):
    require_admin(request)

    if notice_id < 1:
        raise HTTPException(
            status_code=400,
            detail="공지 ID는 1 이상의 정수여야 합니다.",
        )

    row = query_one(
        """
        SELECT
            notice_id,
            user_id,
            title,
            content,
            view_count,
            created_at,
            updated_at
        FROM notices
        WHERE notice_id = %s
        """,
        (notice_id,),
    )
    if row is None:
        raise HTTPException(
            status_code=404,
            detail="해당 공지사항을 찾을 수 없습니다.",
        )

    created_at = row.get("created_at")
    updated_at = row.get("updated_at")
    return {
        "ok": True,
        "id": int(row["notice_id"]),
        "notice_id": int(row["notice_id"]),
        "user_id": int(row["user_id"]),
        "title": row.get("title") or "",
        "content": row.get("content") or "",
        "view_count": int(row.get("view_count") or 0),
        "created_at": (
            created_at.isoformat(sep=" ", timespec="seconds")
            if hasattr(created_at, "isoformat")
            else str(created_at or "")
        ),
        "updated_at": (
            updated_at.isoformat(sep=" ", timespec="seconds")
            if hasattr(updated_at, "isoformat") and updated_at is not None
            else ""
        ),
    }


@router.put("/notices/{notice_id}", summary="공지사항 수정")
def update_admin_notice(notice_id: int, body: NoticeCreateRequest, request: Request):
    require_admin(request)

    if notice_id < 1:
        raise HTTPException(
            status_code=400,
            detail="공지 ID는 1 이상의 정수여야 합니다.",
        )

    title = (body.title or "").strip()
    content = (body.content or "").strip()

    if not title or len(title) > 255:
        raise HTTPException(
            status_code=422,
            detail="공지 제목은 1자 이상 255자 이하로 입력해 주세요.",
        )
    if not content or len(content) > 20000:
        raise HTTPException(
            status_code=422,
            detail="공지 내용은 1자 이상 20000자 이하로 입력해 주세요.",
        )

    existing = query_one(
        "SELECT notice_id FROM notices WHERE notice_id = %s",
        (notice_id,),
    )
    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="해당 공지사항을 찾을 수 없습니다.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE notices
                    SET
                        title = %s,
                        content = %s,
                        updated_at = CURRENT_TIMESTAMP()
                    WHERE notice_id = %s
                    """,
                    (title, content, notice_id),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "id": notice_id,
        "notice_id": notice_id,
        "title": title,
        "content": content,
    }


@router.delete("/notices/{notice_id}", summary="공지사항 삭제")
def delete_admin_notice(notice_id: int, request: Request):
    require_admin(request)

    if notice_id < 1:
        raise HTTPException(
            status_code=400,
            detail="공지 ID는 1 이상의 정수여야 합니다.",
        )

    existing = query_one(
        "SELECT notice_id FROM notices WHERE notice_id = %s",
        (notice_id,),
    )
    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="해당 공지사항을 찾을 수 없습니다.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM notices WHERE notice_id = %s",
                    (notice_id,),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "id": notice_id,
        "notice_id": notice_id,
        "deleted": True,
    }

class AdminMovieRequest(BaseModel):
    title: str
    original_title: Optional[str] = ""
    genres: Optional[str] = ""
    year: Optional[str] = ""
    release_date: Optional[str] = ""
    countries: Optional[str] = ""
    grade: Optional[str] = ""


def _split_csv_or_slash(raw: Optional[str]) -> list[str]:
    text = str(raw or "").replace(",", "/")
    result: list[str] = []
    for part in text.split("/"):
        item = part.strip()
        if item and item not in result:
            result.append(item)
    return result


from datetime import date as _date

def _parse_release_date(raw_date: Optional[str]) -> Optional[str]:
    text = str(raw_date or "").strip()
    if not text:
        return None
    try:
        return _date.fromisoformat(text).isoformat()
    except ValueError:
        raise HTTPException(status_code=422, detail="상영일은 YYYY-MM-DD 형식으로 입력해 주세요.")

def _parse_movie_year(raw_year: Optional[str], raw_date: Optional[str]) -> Optional[int]:
    y_text = str(raw_year or "").strip()
    if not y_text and raw_date:
        d_text = str(raw_date).strip()
        if len(d_text) >= 4 and d_text[:4].isdigit():
            y_text = d_text[:4]
    if not y_text:
        return None
    if not y_text.isdigit():
        raise HTTPException(status_code=422, detail="제작년도는 숫자로 입력해 주세요.")
    val = int(y_text)
    if val < 1880 or val > 2100:
        raise HTTPException(status_code=422, detail="제작년도는 1880~2100 사이로 입력해 주세요.")
    return val


def _sync_movie_genres_and_countries(cursor, movie_id: int, genres_list: list[str], countries_list: list[str]) -> None:
    cursor.execute("DELETE FROM movie_genres WHERE movie_id = %s", (movie_id,))
    seen_genre_names: set[str] = set()
    seen_genre_ids: set[int] = set()
    for raw_g in genres_list:
        g_name = raw_g[:50].strip()
        g_key = g_name.lower()
        if not g_name or g_key in seen_genre_names:
            continue
        seen_genre_names.add(g_key)
        cursor.execute("SELECT genre_id FROM genres WHERE genre_name = %s", (g_name,))
        g_row = cursor.fetchone()
        if g_row:
            genre_id = int(g_row["genre_id"])
        else:
            cursor.execute("INSERT INTO genres (genre_name) VALUES (%s)", (g_name,))
            genre_id = int(cursor.lastrowid)
        if genre_id in seen_genre_ids:
            continue
        seen_genre_ids.add(genre_id)
        cursor.execute(
            "INSERT INTO movie_genres (movie_id, genre_id) VALUES (%s, %s)",
            (movie_id, genre_id),
        )

    cursor.execute("DELETE FROM movie_countries WHERE movie_id = %s", (movie_id,))
    seen_countries: set[str] = set()
    for raw_c in countries_list:
        c_name = raw_c[:100].strip()
        c_key = c_name.lower()
        if not c_name or c_key in seen_countries:
            continue
        seen_countries.add(c_key)
        cursor.execute(
            "INSERT INTO movie_countries (movie_id, country) VALUES (%s, %s)",
            (movie_id, c_name),
        )


@router.get("/movies/{movie_id}", summary="관리자 영화 단건 조회")
def get_admin_movie(movie_id: int, request: Request):
    require_admin(request)
    if movie_id < 1:
        raise HTTPException(status_code=400, detail="영화 ID는 1 이상의 정수여야 합니다.")

    row = query_one(
        "SELECT movie_id, title, title_eng, year, release_date, grade, rating_country FROM movies WHERE movie_id = %s",
        (movie_id,),
    )
    if row is None:
        raise HTTPException(status_code=404, detail="해당 영화를 찾을 수 없습니다.")

    g_rows = query_all(
        """
        SELECT g.genre_name
        FROM movie_genres mg
        JOIN genres g ON g.genre_id = mg.genre_id
        WHERE mg.movie_id = %s
        ORDER BY g.genre_name ASC
        """,
        (movie_id,),
    )
    c_rows = query_all(
        "SELECT country FROM movie_countries WHERE movie_id = %s ORDER BY movie_country_id ASC",
        (movie_id,),
    )
    return {
        "ok": True,
        "movie_id": int(row["movie_id"]),
        "kmrd_movie_id": str(row["movie_id"]),
        "title": row.get("title") or "",
        "original_title": row.get("title_eng") or "",
        "year": str(row["year"]) if row.get("year") is not None else "",
        "release_date": row["release_date"].isoformat() if hasattr(row.get("release_date"), "isoformat") else str(row.get("release_date") or ""),
        "grade": row.get("grade") or "",
        "genres": [r["genre_name"] for r in g_rows],
        "countries": [r["country"] for r in c_rows],
    }


@router.post("/movies", summary="관리자 영화 등록")
def create_admin_movie(body: AdminMovieRequest, request: Request):
    require_admin(request)

    title = (body.title or "").strip()
    if not title or len(title) > 255:
        raise HTTPException(status_code=422, detail="영화 제목(한국)은 1자 이상 255자 이하로 입력해 주세요.")

    title_eng = (body.original_title or "").strip()[:255] or None
    release_date_val = _parse_release_date(body.release_date)
    year_val = _parse_movie_year(body.year, body.release_date)
    grade = (body.grade or "").strip()[:50] or "UNKNOWN"
    genres_list = _split_csv_or_slash(body.genres)
    countries_list = _split_csv_or_slash(body.countries)

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT COALESCE(MAX(movie_id), 0) + 1 AS next_id FROM movies FOR UPDATE")
                next_id = int(cursor.fetchone()["next_id"])
                cursor.execute(
                    """
                    INSERT INTO movies (movie_id, title, title_eng, year, release_date, grade, rating_country)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (next_id, title, title_eng, year_val, release_date_val, grade, "KR"),
                )
                _sync_movie_genres_and_countries(cursor, next_id, genres_list, countries_list)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    try:
        from backend.routers import catalog
        catalog.invalidate_home_cache()
    except Exception:
        pass

    return {
        "ok": True,
        "movie_id": next_id,
        "kmrd_movie_id": str(next_id),
        "title": title,
    }


@router.put("/movies/{movie_id}", summary="관리자 영화 수정")
def update_admin_movie(movie_id: int, body: AdminMovieRequest, request: Request):
    require_admin(request)
    if movie_id < 1:
        raise HTTPException(status_code=400, detail="영화 ID는 1 이상의 정수여야 합니다.")

    existing = query_one("SELECT movie_id FROM movies WHERE movie_id = %s", (movie_id,))
    if existing is None:
        raise HTTPException(status_code=404, detail="해당 영화를 찾을 수 없습니다.")

    title = (body.title or "").strip()
    if not title or len(title) > 255:
        raise HTTPException(status_code=422, detail="영화 제목(한국)은 1자 이상 255자 이하로 입력해 주세요.")

    title_eng = (body.original_title or "").strip()[:255] or None
    release_date_val = _parse_release_date(body.release_date)
    year_val = _parse_movie_year(body.year, body.release_date)
    grade = (body.grade or "").strip()[:50] or "UNKNOWN"
    genres_list = _split_csv_or_slash(body.genres)
    countries_list = _split_csv_or_slash(body.countries)

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE movies
                    SET title = %s, title_eng = %s, year = %s, release_date = %s, grade = %s
                    WHERE movie_id = %s
                    """,
                    (title, title_eng, year_val, release_date_val, grade, movie_id),
                )
                _sync_movie_genres_and_countries(cursor, movie_id, genres_list, countries_list)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    try:
        from backend.routers import catalog
        catalog.invalidate_home_cache()
    except Exception:
        pass

    return {
        "ok": True,
        "movie_id": movie_id,
        "kmrd_movie_id": str(movie_id),
        "title": title,
    }


@router.delete("/movies/{movie_id}", summary="관리자 영화 삭제")
def delete_admin_movie(movie_id: int, request: Request):
    require_admin(request)
    if movie_id < 1:
        raise HTTPException(status_code=400, detail="영화 ID는 1 이상의 정수여야 합니다.")

    existing = query_one("SELECT movie_id FROM movies WHERE movie_id = %s", (movie_id,))
    if existing is None:
        raise HTTPException(status_code=404, detail="해당 영화를 찾을 수 없습니다.")

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                for tbl in (
                    "movie_genres",
                    "movie_countries",
                    "castings",
                    "user_movies",
                    "ratings",
                    "recommended_movies",
                    "kmrd_ratings",
                ):
                    cursor.execute(f"DELETE FROM {tbl} WHERE movie_id = %s", (movie_id,))
                cursor.execute("DELETE FROM movies WHERE movie_id = %s", (movie_id,))
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    posters_dir = Path(BASE_DIR) / "static" / "uploads" / "posters"
    for ext in ("jpg", "jpeg", "png", "webp", "gif"):
        poster_file = posters_dir / f"movie_{movie_id}.{ext}"
        try:
            if poster_file.is_file():
                poster_file.unlink()
        except OSError:
            pass
    try:
        from backend.routers import catalog
        catalog._artwork_cache.pop(str(movie_id), None)
        catalog.invalidate_home_cache()
    except Exception:
        pass

    return {
        "ok": True,
        "movie_id": movie_id,
        "deleted": True,
    }