"""
====================================================================
[서버 상태 확인 API] /api/health
====================================================================
프론트엔드(01-data-api.js, 09-start.js, test-tool.js)가 서버와
OMDb / TMDB / YouTube API 키 등록 여부를 확인할 때 호출하는 주소입니다.
"""
from fastapi import APIRouter
from backend.config import (
    APP_VERSION,
    BACKEND_CONNECTED,
    BASE_DIR,
    OMDB_API_KEY,
    TMDB_API_KEY,
    YOUTUBE_API_KEY,
)

router = APIRouter(prefix="/api", tags=["00. 서버 상태 (Health)"])


@router.get("/health", summary="서버 및 API 키 등록 상태 확인")
def health():
    env_exists = (BASE_DIR / ".env").is_file()
    env_txt_detected = (BASE_DIR / ".env.txt").is_file()
    providers = {
        "OMDb": {"configured": bool(OMDB_API_KEY)},
        "TMDB": {"configured": bool(TMDB_API_KEY)},
        "YouTube": {"configured": bool(YOUTUBE_API_KEY)},
    }
    return {
        "version": APP_VERSION,
        "providers": providers,
        "credentials_configured": any(p["configured"] for p in providers.values()),
        "env_file_exists": env_exists,
        "env_txt_detected": env_txt_detected,
        "backend_connected": BACKEND_CONNECTED,
    }
