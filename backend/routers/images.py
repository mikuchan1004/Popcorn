"""
====================================================================
[이미지 중계 API] 담당 파일: backend/routers/images.py
====================================================================
프런트엔드(01-data-api.js)가 외부 포스터/프로필 이미지를 안전하게
불러올 때 호출하는 `/api/images/proxy` 엔드포인트입니다.
"""
import base64
import binascii
import re
import uuid
from pathlib import Path
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request as UrlRequest, build_opener

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel

from backend.config import BASE_DIR
from backend.db import query_one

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
    "upload.wikimedia.org",
}
ALLOWED_PROXY_CONTENT_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/gif",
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
    if parsed.port not in (None, 80, 443):
        raise HTTPException(
            status_code=400,
            detail="허용되지 않은 이미지 포트입니다.",
        )
    return cleaned


class _SafeRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_image_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_SAFE_OPENER = build_opener(_SafeRedirectHandler())


@router.get("/proxy", summary="외부 포스터·프로필 이미지 중계")
def proxy_image(url: str = Query(..., description="허용된 외부 이미지 URL")):
    target_url = _validate_image_url(url)
    req = UrlRequest(
        target_url,
        headers={
            "User-Agent": "POPCORN-Image-Proxy/1.0",
            "Accept": "image/jpeg,image/png,image/webp,image/gif,*/*;q=0.5",
        },
    )
    try:
        with _SAFE_OPENER.open(req, timeout=FETCH_TIMEOUT_SEC) as resp:
            content_type = (resp.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if content_type not in ALLOWED_PROXY_CONTENT_TYPES:
                raise HTTPException(status_code=502, detail="지원되는 이미지 형식이 아닙니다.")
            data = resp.read(MAX_IMAGE_BYTES + 1)
            if len(data) > MAX_IMAGE_BYTES:
                raise HTTPException(status_code=413, detail="이미지 크기가 너무 큽니다.")
            if not _detect_image_ext(data):
                raise HTTPException(status_code=502, detail="유효한 이미지 데이터가 아닙니다.")
            return Response(
                content=data,
                media_type=content_type,
                headers={
                    "Cache-Control": "public, max-age=86400",
                    "X-Content-Type-Options": "nosniff",
                },
            )
    except HTTPException:
        raise
    except HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"외부 이미지 서버 오류 ({exc.code})")
    except (URLError, TimeoutError, OSError):
        raise HTTPException(status_code=502, detail="외부 이미지를 불러오지 못했습니다.")


UPLOAD_ROOT = Path(BASE_DIR) / "static" / "uploads"
DATA_URL_RE = re.compile(r"^data:image/(jpeg|jpg|png|webp|gif);base64,([A-Za-z0-9+/=\s]+)$", re.IGNORECASE)


class ImageUploadRequest(BaseModel):
    purpose: str = "post"
    filename: str = ""
    data_url: str = ""
    movie_id: Optional[int] = None


def _detect_image_ext(raw: bytes) -> str:
    """파일 바이트 헤더(매직 바이트)로 실제 이미지 포맷을 판별합니다."""
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    return ""


def _decode_and_validate_image(data_url: str) -> tuple[bytes, str]:
    text = (data_url or "").strip()
    max_text_len = ((MAX_IMAGE_BYTES * 4) // 3) + 2048
    if len(text) > max_text_len:
        raise HTTPException(status_code=413, detail="이미지 크기는 5MB 이하여야 합니다.")
    match = DATA_URL_RE.fullmatch(text)
    if not match:
        raise HTTPException(
            status_code=400,
            detail="지원되는 이미지 형식(JPG, PNG, WEBP, GIF)이 아닙니다.",
        )
    b64_part = re.sub(r"\s+", "", match.group(2))
    # base64 디코딩 전 대략적 크기 상한 검사
    if len(b64_part) > ((MAX_IMAGE_BYTES * 4) // 3 + 16):
        raise HTTPException(status_code=413, detail="이미지 크기는 5MB 이하여야 합니다.")
    try:
        raw = base64.b64decode(b64_part, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail="올바른 이미지 데이터가 아닙니다.")
    if not raw:
        raise HTTPException(status_code=400, detail="빈 이미지 파일입니다.")
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="이미지 크기는 5MB 이하여야 합니다.")
    ext = _detect_image_ext(raw)
    if not ext:
        raise HTTPException(status_code=400, detail="유효한 이미지 파일(JPG/PNG/WEBP/GIF)이 아닙니다.")
    return raw, ext


@router.post("/upload", summary="포스터·게시판 이미지 첨부 업로드")
def upload_image(body: ImageUploadRequest, request: Request):
    """관리자 영화 포스터(poster) 또는 자유게시판 첨부 이미지(post)를 안전하게 저장합니다."""
    from backend.routers.admin import require_admin
    from backend.routers.auth import get_current_user

    purpose = (body.purpose or "").strip().lower()
    if purpose == "poster":
        require_admin(request)
        if body.movie_id is None or int(body.movie_id) < 1:
            raise HTTPException(status_code=422, detail="포스터를 연결할 영화 ID(movie_id)가 필요합니다.")
        movie_id = int(body.movie_id)
        if query_one("SELECT movie_id FROM movies WHERE movie_id = %s", (movie_id,)) is None:
            raise HTTPException(status_code=404, detail="포스터를 연결할 영화를 찾을 수 없습니다.")
    elif purpose == "post":
        get_current_user(request)
        movie_id = None
    else:
        raise HTTPException(status_code=400, detail="purpose는 'poster' 또는 'post'만 지원합니다.")

    raw, ext = _decode_and_validate_image(body.data_url)

    if purpose == "poster":
        target_dir = UPLOAD_ROOT / "posters"
        target_dir.mkdir(parents=True, exist_ok=True)
        for old_ext in ("jpg", "jpeg", "png", "webp", "gif"):
            old_file = target_dir / f"movie_{movie_id}.{old_ext}"
            if old_file.is_file():
                old_file.unlink()
        filename = f"movie_{movie_id}.{ext}"
        (target_dir / filename).write_bytes(raw)
        try:
            from backend.routers import catalog
            catalog._artwork_cache.pop(str(movie_id), None)
        except Exception:
            pass
        return {
            "ok": True,
            "url": f"/assets/uploads/posters/{filename}",
            "filename": filename,
        }

    target_dir = UPLOAD_ROOT / "posts"
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{ext}"
    (target_dir / filename).write_bytes(raw)
    return {
        "ok": True,
        "url": f"/assets/uploads/posts/{filename}",
        "filename": filename,
    }