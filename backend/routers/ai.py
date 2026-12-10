"""
====================================================================
[AI 영화 추천 API] 담당 파일: backend/routers/ai.py
====================================================================
AI 추천 화면(ai.html, recommendations.html)과 연결할 추천 로직을 작성하는 곳입니다.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/ai", tags=["07. AI 추천 (AI)"])


class RecommendRequest(BaseModel):
    prompt: str = ""


@router.post("/recommend", summary="AI 영화 추천 요청")
def recommend(body: RecommendRequest):
    return not_ready("backend/routers/ai.py", "AI 영화 추천")
