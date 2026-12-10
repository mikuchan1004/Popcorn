"""
====================================================================
[자유게시판 API] 담당 파일: backend/routers/board.py
====================================================================
팀에서 직접 설계·구현하는 게시판 영역의 시작 뼈대입니다.
URL이나 필드는 팀 회의 결과에 맞게 자유롭게 바꾸셔도 됩니다.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/board", tags=["03. 게시판 (Board)"])


class PostCreateRequest(BaseModel):
    title: str
    content: str


class PostUpdateRequest(BaseModel):
    title: str
    content: str


@router.get("/posts", summary="게시글 목록 조회")
def list_posts(page: int = 1, size: int = 20):
    """
    [구현 예시]
    from backend.db import query_all
    posts = query_all("SELECT id, title, author, created_at, views FROM posts ORDER BY id DESC LIMIT ? OFFSET ?", (size, (page - 1) * size))
    return {"items": posts, "page": page, "size": size}
    """
    return not_ready("backend/routers/board.py", "게시글 목록 조회")


@router.get("/posts/{post_id}", summary="게시글 상세 조회")
def get_post(post_id: int):
    return not_ready("backend/routers/board.py", "게시글 상세 조회")


@router.post("/posts", summary="게시글 작성")
def create_post(body: PostCreateRequest):
    return not_ready("backend/routers/board.py", "게시글 작성")


@router.put("/posts/{post_id}", summary="게시글 수정")
def update_post(post_id: int, body: PostUpdateRequest):
    return not_ready("backend/routers/board.py", "게시글 수정")


@router.delete("/posts/{post_id}", summary="게시글 삭제")
def delete_post(post_id: int):
    return not_ready("backend/routers/board.py", "게시글 삭제")
