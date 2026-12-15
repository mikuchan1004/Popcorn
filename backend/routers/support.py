"""
====================================================================
[고객센터 API] 담당 파일: backend/routers/support.py
====================================================================
공지사항, FAQ, 1:1 문의, 건의사항 기능을 구현하는 곳입니다.
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from backend.db import get_db_connection, query_all, query_one
from backend.routers.auth import get_current_user

router = APIRouter(prefix="/api/support", tags=["05. 고객센터 (Support)"])

class InquiryRequest(BaseModel):
    title: str
    content: str
    category: Optional[str] = "일반문의"

@router.get("/notices", summary="공지사항 목록")
def list_notices(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    q: Optional[str] = Query(default=None),
):
    raw_page = page.default if hasattr(page, "default") else page
    raw_size = size.default if hasattr(size, "default") else size
    raw_q = q.default if hasattr(q, "default") else q

    page_num = max(1, int(raw_page or 1))
    size_num = min(100, max(1, int(raw_size or 20)))
    keyword = (raw_q or "").strip()

    where_sql = ""
    params = []

    if keyword:
        escaped = (
            keyword.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        like_val = f"%{escaped}%"
        where_sql = " WHERE (n.title LIKE %s ESCAPE '\\\\' OR n.content LIKE %s ESCAPE '\\\\')"
        params.extend([like_val, like_val])

    total_row = query_one(
        f"SELECT COUNT(*) AS cnt FROM notices n{where_sql}",
        tuple(params),
    ) or {}
    total = int(total_row.get("cnt") or 0)

    offset = (page_num - 1) * size_num
    rows = query_all(
        f"""
        SELECT
            n.notice_id,
            n.user_id,
            n.title,
            n.content,
            n.view_count,
            n.created_at,
            n.updated_at,
            COALESCE(u.login_id, '') AS login_id,
            COALESCE(u.nickname, u.login_id, '') AS author
        FROM notices n
        LEFT JOIN users u ON n.user_id = u.user_id
        {where_sql}
        ORDER BY n.created_at DESC, n.notice_id DESC
        LIMIT %s OFFSET %s
        """,
        tuple(params + [size_num, offset]),
    )

    items = []
    for row in rows:
        created_at = row.get("created_at")
        updated_at = row.get("updated_at")
        items.append(
            {
                "id": int(row["notice_id"]),
                "notice_id": int(row["notice_id"]),
                "user_id": int(row["user_id"]),
                "login_id": row.get("login_id") or "",
                "title": row.get("title") or "",
                "content": row.get("content") or "",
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
        "page": page_num,
        "size": size_num,
    }

DEFAULT_FAQ_ITEMS = [
    {
        "id": 1,
        "category": "계정·로그인",
        "question": "회원가입과 로그인은 어떻게 하나요?",
        "answer": "상단 메뉴의 로그인 또는 회원가입 화면에서 아이디·이메일·비밀번호를 입력해 가입하고 로그인할 수 있습니다.",
    },
    {
        "id": 2,
        "category": "영화·인물 탐색",
        "question": "영화나 인물 검색은 어떻게 이용하나요?",
        "answer": "검색 화면에서 제목이나 인물명을 입력하고, 영화·인물 구분 및 복수 장르 필터를 조합해 원하는 작품을 찾을 수 있습니다.",
    },
    {
        "id": 3,
        "category": "마이페이지",
        "question": "찜한 영화, 볼 영화, 관심 인물, 별점은 어디서 관리하나요?",
        "answer": "로그인 후 마이페이지에서 찜한 영화, 볼 영화(워치리스트), 관심 인물 목록과 등록한 별점을 조회·수정·삭제할 수 있습니다.",
    },
    {
        "id": 4,
        "category": "게시판·문의",
        "question": "게시글 수정·삭제나 1:1 문의는 어떻게 남기나요?",
        "answer": "로그인 상태에서 게시판에서 본인이 작성한 글을 수정·삭제할 수 있으며, 고객센터 1:1 문의를 통해 질문이나 건의사항을 남길 수 있습니다.",
    },
]


@router.get("/faq", summary="자주 묻는 질문(FAQ) 목록")
def list_faq(
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
):
    raw_category = category.default if hasattr(category, "default") else category
    raw_q = q.default if hasattr(q, "default") else q

    cat_filter = (raw_category or "").strip()
    keyword = (raw_q or "").strip().lower()

    filtered = []
    for item in DEFAULT_FAQ_ITEMS:
        if cat_filter and cat_filter != "전체" and item["category"] != cat_filter:
            continue
        if keyword and keyword not in item["question"].lower() and keyword not in item["answer"].lower():
            continue
        filtered.append(item)

    return {
        "items": filtered,
        "total": len(filtered),
    }

@router.get("/inquiries", summary="내 문의 내역")
def list_inquiries(
    request: Request,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=50, ge=1, le=100),
):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    total_row = query_one(
        "SELECT COUNT(*) AS cnt FROM inquiries WHERE user_id = %s",
        (user_id,),
    ) or {}
    total = int(total_row.get("cnt") or 0)
    offset = (page - 1) * size

    rows = query_all(
        """
        SELECT
            i.inquiry_id,
            i.user_id,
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
        LEFT JOIN inquiry_status s ON i.inquiry_status_id = s.inquiry_status_id
        WHERE i.user_id = %s
        ORDER BY i.created_at DESC, i.inquiry_id DESC
        LIMIT %s OFFSET %s
        """,
        (user_id, size, offset),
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

    return {"items": items, "total": total, "page": page, "size": size}

@router.post("/inquiries", summary="1:1 문의 등록")
def create_inquiry(body: InquiryRequest, request: Request):
    user = get_current_user(request)
    user_id = int(user["user_id"])

    category = (body.category or "일반문의").strip() or "일반문의"
    title = (body.title or "").strip()
    content = (body.content or "").strip()

    if len(category) > 30:
        raise HTTPException(
            status_code=422,
            detail="문의 유형은 30자 이하로 입력해 주세요.",
        )
    if not title or len(title) > 255:
        raise HTTPException(
            status_code=422,
            detail="제목은 1자 이상 255자 이하로 입력해 주세요.",
        )
    if not content or len(content) > 10000:
        raise HTTPException(
            status_code=422,
            detail="문의 내용은 1자 이상 10000자 이하로 입력해 주세요.",
        )

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO inquiries (
                        user_id,
                        category,
                        title,
                        content,
                        inquiry_status_id
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (user_id, category, title, content, 1),
                )
                new_id = int(cursor.lastrowid)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    return {
        "ok": True,
        "id": new_id,
        "inquiry_id": new_id,
        "user_id": user_id,
        "category": category,
        "title": title,
        "content": content,
        "inquiry_status_id": 1,
        "status_name": "답변 대기",
    }
