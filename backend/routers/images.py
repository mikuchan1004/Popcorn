"""
====================================================================
[이미지 중계 API] 담당 파일: backend/routers/images.py
====================================================================
프런트엔드(01-data-api.js)가 외부 포스터/프로필 이미지를 안전하게
불러올 때 호출하는 `/api/images/proxy` 엔드포인트입니다.
"""
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request as UrlRequest, urlopen

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

router = APIRouter(prefix="/api/images", tags=["08. 이미지 중계 (Images)"])

ALLOWED_IMAGE_HOSTS = {
    "image.tmdb.org",
    "m.media-amazon.com",
    "images-na.ssl-images-amazon.com",
    "ia.media-imdb.com",
    "images-amazon.com",
    "images-eu.ssl-images-amazon.com",
    "images.imdb.com",
    "i.ytimg.com",
    "img.youtube.com",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5MB
FETCH_TIMEOUT_SEC = 8


def _validate_image_url(raw_url: str) -> str:
    cleaned = (raw_url or "").strip()
    parsed = urlparse(cleaned)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or host not in ALLOWED_IMAGE_HOSTS:
        raise HTTPException(
            status_code=400,
            detail="허용되지 않은 이미지 주소입니다.",
        )
    return cleaned


@router.get("/proxy", summary="외부 포스터·프로필 이미지 중계")
def proxy_image(url: str = Query(..., description="허용된 외부 이미지 URL")):
    target_url = _validate_image_url(url)
    req = UrlRequest(
        target_url,
        headers={
            "User-Agent": "POPCORN-Image-Proxy/1.0",
            "Accept": "image/*,*/*;q=0.8",
        },
    )
    try:
        with urlopen(req, timeout=FETCH_TIMEOUT_SEC) as resp:
            content_type = (resp.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if not content_type.startswith("image/"):
                raise HTTPException(status_code=502, detail="이미지 응답이 아닙니다.")
            data = resp.read(MAX_IMAGE_BYTES + 1)
            if len(data) > MAX_IMAGE_BYTES:
                raise HTTPException(status_code=413, detail="이미지 크기가 너무 큽니다.")
            return Response(
                content=data,
                media_type=content_type,
                headers={"Cache-Control": "public, max-age=86400"},
            )
    except HTTPException:
        raise
    except HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"외부 이미지 서버 오류 ({exc.code})")
    except (URLError, TimeoutError, OSError):
        raise HTTPException(status_code=502, detail="외부 이미지를 불러오지 못했습니다.")