"""
====================================================================
[관리자 API] 담당 파일: backend/routers/admin.py
====================================================================
관리자 대시보드, 영화 등록/수정, 회원 관리, 문의 답변 기능을 구현하는 곳입니다.
[주의] 실제 구현 시 반드시 로그인 세션과 관리자(admin) 권한을 먼저 검사하세요!
"""
from fastapi import APIRouter
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/admin", tags=["06. 관리자 (Admin)"])


@router.get("/summary", summary="관리자 대시보드 요약")
def admin_summary():
    return not_ready("backend/routers/admin.py", "관리자 대시보드 요약")


@router.get("/users", summary="회원 목록 조회")
def admin_users():
    return not_ready("backend/routers/admin.py", "회원 목록 조회")


@router.get("/inquiries", summary="전체 문의 목록 조회")
def admin_inquiries():
    return not_ready("backend/routers/admin.py", "전체 문의 목록")
