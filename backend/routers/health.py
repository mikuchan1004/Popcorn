"""
====================================================================
[서버 상태 확인 API] /api/health
====================================================================
프론트엔드(01-data-api.js, 09-start.js, test-tool.js)가 서버 상태,
OMDb / TMDB / YouTube API 키 등록 여부, 그리고 실제 DB 연결 상태를
확인할 때 호출하는 주소입니다.
"""
import json
import threading
import time
from typing import Any, Dict, List
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request as UrlRequest, urlopen

from fastapi import APIRouter, Request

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


def _probe_json(url: str, timeout: float = 4.0) -> tuple[bool, Dict[str, Any], str]:
    req = UrlRequest(
        url,
        headers={"User-Agent": "POPCORN-Health-Check/1.0", "Accept": "application/json"},
    )
    try:
        with urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read(1024 * 1024).decode("utf-8", errors="ignore"))
            return True, data if isinstance(data, dict) else {}, ""
    except HTTPError as exc:
        return False, {}, f"HTTP {exc.code}"
    except (json.JSONDecodeError, ValueError):
        return False, {}, "응답 파싱 오류"
    except (URLError, TimeoutError, OSError):
        return False, {}, "연결 실패"


_PROVIDERS_CACHE_TTL_SEC = 30.0
_providers_cache: Dict[str, Any] = {"expires_at": 0.0, "data": None}
_providers_lock = threading.Lock()


@router.get("/providers/check", summary="외부 영화·영상 API 실제 연결 진단")
def check_providers(request: Request):
    """검토 도구(test-tool.js)에서 TMDB·OMDb·YouTube 연결 상태를 진단할 때 호출합니다. (관리자 전용)"""
    from backend.routers.admin import require_admin

    require_admin(request)

    now = time.time()
    with _providers_lock:
        if _providers_cache["data"] is not None and _providers_cache["expires_at"] > now:
            return _providers_cache["data"]

    results: List[Dict[str, Any]] = []

    if not TMDB_API_KEY:
        results.append({"provider": "TMDB", "status": "미등록", "poster_available": False, "detail": "API 키 없음"})
    else:
        url = "https://api.themoviedb.org/3/configuration?" + urlencode({"api_key": TMDB_API_KEY})
        ok, data, err = _probe_json(url)
        results.append({
            "provider": "TMDB",
            "status": "연결 정상" if ok and "images" in data else "인증·연결 오류",
            "poster_available": bool(ok and "images" in data),
            "detail": "" if ok else err,
        })

    if not OMDB_API_KEY:
        results.append({"provider": "OMDb", "status": "미등록", "poster_available": False, "detail": "API 키 없음"})
    else:
        url = "https://www.omdbapi.com/?" + urlencode({"apikey": OMDB_API_KEY, "t": "Inception", "y": "2010"})
        ok, data, err = _probe_json(url)
        valid = bool(ok and str(data.get("Response", "")).lower() == "true")
        poster = str(data.get("Poster") or "").strip()
        results.append({
            "provider": "OMDb",
            "status": "연결 정상" if valid else "인증·연결 오류",
            "poster_available": bool(valid and poster.startswith("http") and poster.upper() != "N/A"),
            "detail": "" if valid else (str(data.get("Error") or err or "응답 오류")),
        })

    if not YOUTUBE_API_KEY:
        results.append({"provider": "YouTube", "status": "미등록", "poster_available": False, "detail": "API 키 없음"})
    else:
        url = "https://www.googleapis.com/youtube/v3/search?" + urlencode({
            "key": YOUTUBE_API_KEY,
            "part": "snippet",
            "q": "Inception trailer",
            "type": "video",
            "maxResults": "1",
        })
        ok, data, err = _probe_json(url)
        valid = bool(ok and "items" in data)
        results.append({
            "provider": "YouTube",
            "status": "연결 정상" if valid else "인증·연결 오류",
            "poster_available": False,
            "detail": "" if valid else err,
        })

    payload = {"providers": results}
    with _providers_lock:
        _providers_cache["data"] = payload
        _providers_cache["expires_at"] = time.time() + _PROVIDERS_CACHE_TTL_SEC
    return payload