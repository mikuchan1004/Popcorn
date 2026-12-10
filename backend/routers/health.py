"""
====================================================================
[서버 상태 확인 API] /api/health
====================================================================
프론트엔드(01-data-api.js, 09-start.js, test-tool.js)가 서버 상태,
OMDb / TMDB / YouTube API 키 등록 여부, 그리고 실제 DB 연결 상태를
확인할 때 호출하는 주소입니다.
"""
from fastapi import APIRouter

from backend.config import (
    APP_VERSION,
    BASE_DIR,
    OMDB_API_KEY,
    TMDB_API_KEY,
    YOUTUBE_API_KEY,
)
from backend.db import check_db_connection

router = APIRouter(prefix="/api", tags=["00. 서버 상태 (Health)"])


@router.get("/health", summary="서버·API 키·실제 DB 연결 상태 확인")
def health():
    # 1. .env 파일 존재 여부 확인
    env_exists = (BASE_DIR / ".env").is_file()
    env_txt_detected = (BASE_DIR / ".env.txt").is_file()

    # 2. 외부 API 키 등록 여부 확인 (실제 키 값은 절대 노출하지 않음)
    providers = {
        "OMDb": {"configured": bool(OMDB_API_KEY)},
        "TMDB": {"configured": bool(TMDB_API_KEY)},
        "YouTube": {"configured": bool(YOUTUBE_API_KEY)},
    }

    # 3. 실제 MariaDB(또는 설정된 DB)에 읽기 전용 쿼리로 연결 확인
    db_result = check_db_connection()
    db_connected = bool(db_result.get("connected"))

    # 민감 정보(호스트·계정·비밀번호)는 제외하고 안전한 상태값만 정리
    safe_db_info = {
        "connected": db_connected,
        "db_type": db_result.get("db_type"),
        "db_name": db_result.get("db_name") if db_connected else None,
    }

    return {
        "version": APP_VERSION,
        "providers": providers,
        "credentials_configured": any(p["configured"] for p in providers.values()),
        "env_file_exists": env_exists,
        "env_txt_detected": env_txt_detected,
        "backend_connected": db_connected,
        "database": safe_db_info,
    }