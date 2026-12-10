"""
====================================================================
[고객센터 API] 담당 파일: backend/routers/support.py
====================================================================
공지사항, FAQ, 1:1 문의, 건의사항 기능을 구현하는 곳입니다.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/support", tags=["05. 고객센터 (Support)"])


class InquiryRequest(BaseModel):
    title: str
    content: str


@router.get("/notices", summary="공지사항 목록")
def list_notices():
    return not_ready("backend/routers/support.py", "공지사항 목록")


@router.get("/faq", summary="자주 묻는 질문(FAQ) 목록")
def list_faq():
    return not_ready("backend/routers/support.py", "FAQ 목록")


@router.get("/inquiries", summary="내 문의 내역")
def list_inquiries():
    return not_ready("backend/routers/support.py", "내 문의 내역")


@router.post("/inquiries", summary="1:1 문의 등록")
def create_inquiry(body: InquiryRequest):
    return not_ready("backend/routers/support.py", "1:1 문의 등록")
