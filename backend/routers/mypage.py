"""
====================================================================
[마이페이지 API] 담당 파일: backend/routers/mypage.py
====================================================================
내 정보, 찜한 영화, 볼 영화(워치리스트), 관심 인물 기능을 구현하는 곳입니다.
"""
from fastapi import APIRouter
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/mypage", tags=["04. 마이페이지 (MyPage)"])


@router.get("/profile", summary="내 프로필 조회")
def get_profile():
    return not_ready("backend/routers/mypage.py", "내 프로필 조회")


@router.get("/favorites", summary="찜한 영화 목록")
def get_favorites():
    return not_ready("backend/routers/mypage.py", "찜한 영화 목록")


@router.get("/watchlist", summary="볼 영화(워치리스트) 목록")
def get_watchlist():
    return not_ready("backend/routers/mypage.py", "볼 영화 목록")


@router.get("/favorite-people", summary="관심 인물 목록")
def get_favorite_people():
    return not_ready("backend/routers/mypage.py", "관심 인물 목록")
