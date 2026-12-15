"""
====================================================================
[회원 인증 API] 담당 파일: backend/routers/auth.py
====================================================================
프론트엔드 `static/js/auth-ui.js`가 호출하는 주소들을 미리 맞춰 두었습니다.
[수정 방법]
1. 각 함수 안의 `return not_ready(...)` 줄을 지우고,
2. 주석에 적힌 [요청값]을 받아 DB 조회/저장 후 [응답 형식]에 맞게 dict를 반환하세요.
3. 비밀번호는 절대 평문으로 저장하지 말고 해시(bcrypt/argon2 등)로 암호화하세요.
"""
import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from typing import Any, Dict, List, Optional
import pymysql
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel
from backend.config import COOKIE_SECURE, SECRET_KEY
from backend.db import execute_write, get_db_connection, query_all, query_one
from backend.routers.common import not_ready

SESSION_COOKIE_NAME = "popcorn_session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 24 * 7  # 7일


def _password_fingerprint(password_hash: str) -> str:
    """비밀번호 변경 시 기존 세션·재설정 토큰 무효화를 위한 해시 지문"""
    return hashlib.sha256((password_hash or "").encode("utf-8")).hexdigest()[:16]


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + padding).encode("ascii"))


def create_session_token(
    user_id: int,
    role: str,
    nickname: str,
    pw_fp: str = "",
    max_age: int = SESSION_MAX_AGE_SECONDS,
) -> str:
    """사용자 세션 정보를 HMAC-SHA256으로 서명한 토큰 생성"""
    payload = {
        "uid": int(user_id),
        "role": role or "member",
        "nickname": nickname or "",
        "pw_fp": pw_fp or "",
        "exp": int(time.time()) + int(max_age),
    }
    payload_b64 = _b64url_encode(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )
    sig = hmac.new(
        SECRET_KEY.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{payload_b64}.{_b64url_encode(sig)}"


def verify_session_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    """서명 및 만료 시각을 검증하고 유효하면 세션 페이로드 dict 반환"""
    if not token or not isinstance(token, str) or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return None
    payload_b64, sig_b64 = parts
    expected_sig = hmac.new(
        SECRET_KEY.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    try:
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(actual_sig, expected_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception:
        return None

    if not isinstance(payload, dict):
        return None
    exp = payload.get("exp")
    uid = payload.get("uid")
    if not isinstance(uid, int) or uid <= 0:
        return None
    if not isinstance(exp, (int, float)) or exp < time.time():
        return None
    return payload


def set_session_cookie(
    response: Response,
    user_id: int,
    role: str,
    nickname: str,
    pw_fp: str = "",
) -> None:
    token = create_session_token(
        user_id=user_id,
        role=role,
        nickname=nickname,
        pw_fp=pw_fp,
    )
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        samesite="lax",
        secure=COOKIE_SECURE,
    )


RESET_TOKEN_MAX_AGE_SECONDS = 600  # 10분
_FIND_PW_RATE_LIMIT = 10
_FIND_PW_RATE_WINDOW_SEC = 300
_find_pw_attempts: Dict[str, List[float]] = {}
_find_pw_lock = threading.Lock()


def _check_find_pw_rate_limit(client_ip: str) -> None:
    now = time.time()
    key = (client_ip or "unknown").strip() or "unknown"
    with _find_pw_lock:
        recent = [ts for ts in _find_pw_attempts.get(key, []) if now - ts < _FIND_PW_RATE_WINDOW_SEC]
        if len(recent) >= _FIND_PW_RATE_LIMIT:
            _find_pw_attempts[key] = recent
            raise HTTPException(
                status_code=429,
                detail="요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.",
            )
        recent.append(now)
        _find_pw_attempts[key] = recent
        if len(_find_pw_attempts) > 5000:
            stale = [
                k for k, vals in _find_pw_attempts.items()
                if not vals or (now - vals[-1] >= _FIND_PW_RATE_WINDOW_SEC)
            ]
            for k in stale:
                _find_pw_attempts.pop(k, None)


def create_reset_token(
    user_id: int,
    username: str,
    pw_fp: str = "",
    max_age: int = RESET_TOKEN_MAX_AGE_SECONDS,
) -> str:
    """비밀번호 재설정 본인 확인용 단기 서명 토큰 생성"""
    payload = {
        "purpose": "password_reset",
        "uid": int(user_id),
        "username": username or "",
        "pw_fp": pw_fp or "",
        "exp": int(time.time()) + int(max_age),
    }
    payload_b64 = _b64url_encode(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )
    sig = hmac.new(
        SECRET_KEY.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{payload_b64}.{_b64url_encode(sig)}"


def verify_reset_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    """비밀번호 재설정 토큰의 서명·용도·만료 시각 검증"""
    if not token or not isinstance(token, str) or "." not in token:
        return None
    parts = token.split(".", 1)
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return None
    payload_b64, sig_b64 = parts
    expected_sig = hmac.new(
        SECRET_KEY.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    try:
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(actual_sig, expected_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception:
        return None

    if not isinstance(payload, dict) or payload.get("purpose") != "password_reset":
        return None
    uid = payload.get("uid")
    exp = payload.get("exp")
    if not isinstance(uid, int) or uid <= 0:
        return None
    if not isinstance(exp, (int, float)) or exp < time.time():
        return None
    return payload


def _mask_login_id(login_id: str) -> str:
    """아이디 일부를 마스킹해 안전하게 반환 (예: pop****)"""
    text = (login_id or "").strip()
    if len(text) <= 2:
        return (text[:1] + "*") if text else ""
    if len(text) <= 4:
        return text[:2] + ("*" * (len(text) - 2))
    return text[:3] + ("*" * (len(text) - 3))

router = APIRouter(prefix="/api/auth", tags=["01. 회원 인증 (Auth)"])

# 프런트엔드(auth-ui.js)와 동일한 아이디 규칙: 영문·숫자·밑줄 4~20자
LOGIN_ID_PATTERN = re.compile(r"^[A-Za-z0-9_]{4,20}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def _parse_positive_int_ids(raw_ids: List[str]) -> List[int]:
    """문자열 ID 목록에서 유효한 양의 정수만 중복 없이 추출"""
    result: List[int] = []
    seen = set()
    for raw in raw_ids or []:
        text = str(raw).strip()
        if text.isascii() and text.isdigit():
            num = int(text)
            if num > 0 and num not in seen:
                seen.add(num)
                result.append(num)
    return result

# 비밀번호 해시 설정 (PBKDF2-HMAC-SHA256, 추가 설치 불필요)
PBKDF2_ALGORITHM = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 600_000


def is_valid_password(password: str) -> bool:
    """프런트엔드(auth-ui.js)와 동일한 비밀번호 규칙 검사"""
    if not isinstance(password, str):
        return False
    return (
        8 <= len(password) <= 20
        and bool(re.search(r"[A-Za-z]", password))
        and bool(re.search(r"\d", password))
        and bool(re.search(r"[^A-Za-z0-9\s]", password))
        and not bool(re.search(r"\s", password))
    )


def hash_password(password: str) -> str:
    """비밀번호를 랜덤 salt와 함께 단방향 해시 문자열로 변환"""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return f"{PBKDF2_ALGORITHM}${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """입력 비밀번호가 저장된 해시와 일치하는지 안전하게 검증"""
    if not password or not stored_hash:
        return False
    try:
        algorithm, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if algorithm != PBKDF2_ALGORITHM:
            return False
        iterations = int(iter_str)
    except (ValueError, TypeError):
        return False

    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    return hmac.compare_digest(dk.hex(), expected_hex)


# --- 프론트엔드에서 보내는 데이터 형식 (필요 시 필드 추가/수정) ---
class CheckIdRequest(BaseModel):
    username: str = ""


class LoginRequest(BaseModel):
    username: str = ""
    password: str = ""


class SignupRequest(BaseModel):
    name: str = ""
    email: str = ""
    username: str = ""
    password: str = ""
    nickname: str = ""
    terms: bool = False
    favorite_movie_ids: List[str] = []
    favorite_person_ids: List[str] = []


class WithdrawRequest(BaseModel):
    username: str = ""
    password: str = ""


class FindIdRequest(BaseModel):
    name: str = ""
    email: str = ""


class FindPasswordRequest(BaseModel):
    name: str = ""
    email: str = ""
    username: str = ""


class ResetPasswordRequest(BaseModel):
    reset_token: str = ""
    new_password: str = ""


# --- API 목록 ---
@router.post("/check-id", summary="아이디 중복 확인")
def check_id(body: CheckIdRequest):
    """
    [목표 응답 예시]
    return {"available": True}   # 사용 가능할 때
    return {"available": False}  # 이미 존재하는 아이디일 때
    """
    raw_username = body.username or ""

    if not LOGIN_ID_PATTERN.fullmatch(raw_username):
        raise HTTPException(
            status_code=422,
            detail="아이디는 영문·숫자·밑줄 4~20자로 입력해 주세요.",
        )

    existing = query_one(
        "SELECT user_id FROM users WHERE login_id = %s",
        (raw_username,),
    )
    return {"available": existing is None}


@router.post("/login", summary="로그인")
def login(body: LoginRequest, response: Response):
    """
    [목표 응답 예시]
    return {"authenticated": True, "role": "member", "nickname": "홍길동"}
    """
    username = (body.username or "").strip()
    password = body.password or ""

    if not username or not password or len(username) > 128 or len(password) > 1024:
        raise HTTPException(
            status_code=422,
            detail="아이디와 비밀번호를 올바르게 입력해 주세요.",
        )

    user = query_one(
        """
        SELECT
            user_id,
            login_id,
            password_hash,
            nickname,
            role,
            user_status_id
        FROM users
        WHERE login_id = %s
        """,
        (username,),
    )

    if user is None or not verify_password(password, user.get("password_hash") or ""):
        raise HTTPException(
            status_code=401,
            detail="아이디 또는 비밀번호가 일치하지 않습니다.",
        )

    # user_status_id: 1=정상, 2=경고, 3=정지
    if int(user.get("user_status_id") or 0) == 3:
        raise HTTPException(
            status_code=403,
            detail="이용이 정지된 계정입니다.",
        )

    role = user.get("role") or "member"
    nickname = user.get("nickname") or ""
    set_session_cookie(
        response=response,
        user_id=int(user["user_id"]),
        role=role,
        nickname=nickname,
        pw_fp=_password_fingerprint(user.get("password_hash") or ""),
    )

    return {
        "authenticated": True,
        "role": role,
        "nickname": nickname,
    }

@router.post("/signup", summary="회원가입")
def signup(body: SignupRequest):
    """
    [목표 응답 예시]
    return {"ok": True, "message": "회원가입이 완료되었습니다."}
    """
    name = (body.name or "").strip()
    email = (body.email or "").strip()
    username = (body.username or "").strip()
    password = body.password or ""
    nickname = (body.nickname or "").strip()

    # 1. 입력값 필수·길이·형식 검증
    if not name or len(name) > 50:
        raise HTTPException(status_code=422, detail="이름을 1~50자로 입력해 주세요.")
    if not email or len(email) > 255 or not EMAIL_PATTERN.fullmatch(email):
        raise HTTPException(status_code=422, detail="올바른 이메일 주소를 입력해 주세요.")
    if not LOGIN_ID_PATTERN.fullmatch(username):
        raise HTTPException(status_code=422, detail="아이디는 영문·숫자·밑줄 4~20자로 입력해 주세요.")
    if not is_valid_password(password):
        raise HTTPException(status_code=422, detail="비밀번호 생성 조건을 확인해 주세요.")
    if not nickname or len(nickname) > 50:
        raise HTTPException(status_code=422, detail="닉네임을 1~50자로 입력해 주세요.")
    if body.terms is not True:
        raise HTTPException(status_code=422, detail="필수 약관에 동의해 주세요.")

    fav_movie_ids = _parse_positive_int_ids(body.favorite_movie_ids)
    fav_person_ids = _parse_positive_int_ids(body.favorite_person_ids)
    if len(fav_movie_ids) > 100 or len(fav_person_ids) > 100:
        raise HTTPException(
            status_code=422,
            detail="초기 관심 영화·인물은 각각 최대 100개까지 선택할 수 있습니다.",
        )
    password_hash = hash_password(password)

    # 2. 하나의 트랜잭션으로 회원 + 관심 영화 + 관심 인물 저장
    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                # 아이디 중복 확인
                cursor.execute(
                    "SELECT user_id FROM users WHERE login_id = %s",
                    (username,),
                )
                if cursor.fetchone() is not None:
                    raise HTTPException(status_code=409, detail="이미 사용 중인 아이디입니다.")

                # users 테이블 INSERT (user_status_id=1: 정상 회원)
                cursor.execute(
                    """
                    INSERT INTO users (
                        login_id,
                        password_hash,
                        name,
                        email,
                        nickname,
                        role,
                        user_status_id,
                        warning_count,
                        terms_agreed_at,
                        created_at
                    )
                    VALUES (%s, %s, %s, %s, %s, 'member', 1, 0, NOW(), NOW())
                    """,
                    (username, password_hash, name, email, nickname),
                )
                new_user_id = int(cursor.lastrowid)

                # 관심 영화 저장 (실제 존재하는 movie_id만 선별)
                if fav_movie_ids:
                    placeholders = ", ".join(["%s"] * len(fav_movie_ids))
                    cursor.execute(
                        f"SELECT movie_id FROM movies WHERE movie_id IN ({placeholders})",
                        tuple(fav_movie_ids),
                    )
                    valid_movie_ids = [int(r["movie_id"]) for r in cursor.fetchall()]
                    for mid in valid_movie_ids:
                        cursor.execute(
                            """
                            INSERT INTO user_movies (
                                user_id, movie_id, is_favorite, is_watchlist, created_at
                            )
                            VALUES (%s, %s, 1, 0, NOW())
                            """,
                            (new_user_id, mid),
                        )

                # 관심 인물 저장 (실제 존재하는 people_id만 선별)
                if fav_person_ids:
                    placeholders = ", ".join(["%s"] * len(fav_person_ids))
                    cursor.execute(
                        f"SELECT people_id FROM people WHERE people_id IN ({placeholders})",
                        tuple(fav_person_ids),
                    )
                    valid_person_ids = [int(r["people_id"]) for r in cursor.fetchall()]
                    for pid in valid_person_ids:
                        cursor.execute(
                            """
                            INSERT INTO favorite_people (user_id, people_id, created_at)
                            VALUES (%s, %s, NOW())
                            """,
                            (new_user_id, pid),
                        )

            conn.commit()
        except HTTPException:
            conn.rollback()
            raise
        except pymysql.err.IntegrityError as exc:
            conn.rollback()
            if exc.args and exc.args[0] == 1062:
                err_msg = str(exc.args[1] if len(exc.args) > 1 else "").lower()
                if "email" in err_msg:
                    raise HTTPException(status_code=409, detail="이미 사용 중인 이메일입니다.")
                if "nickname" in err_msg:
                    raise HTTPException(status_code=409, detail="이미 사용 중인 닉네임입니다.")
                raise HTTPException(status_code=409, detail="이미 사용 중인 아이디입니다.")
            raise
        except Exception:
            conn.rollback()
            raise

    return {"ok": True, "message": "회원가입이 완료되었습니다."}

@router.post("/logout", summary="로그아웃")
def logout(response: Response):
    """
    [목표 응답 예시]
    return {"ok": True}
    """
    clear_session_cookie(response)
    return {"ok": True}


@router.post("/withdraw", summary="회원 탈퇴")
def withdraw(body: WithdrawRequest, request: Request, response: Response):
    """
    [목표 응답 예시]
    return {"ok": True}
    """
    current_user = get_current_user(request)
    username = (body.username or "").strip()
    password = body.password or ""

    if not username or not password or len(username) > 128 or len(password) > 1024:
        raise HTTPException(
            status_code=422,
            detail="아이디와 비밀번호를 올바르게 입력해 주세요.",
        )

    if username != str(current_user.get("login_id") or ""):
        raise HTTPException(
            status_code=403,
            detail="본인 계정만 탈퇴할 수 있습니다.",
        )

    user = query_one(
        """
        SELECT
            user_id,
            login_id,
            password_hash,
            role,
            user_status_id
        FROM users
        WHERE login_id = %s
        """,
        (username,),
    )

    if user is None or not verify_password(password, user.get("password_hash") or ""):
        raise HTTPException(
            status_code=401,
            detail="아이디 또는 비밀번호가 일치하지 않습니다.",
        )

    if int(user.get("user_status_id") or 0) == 3:
        raise HTTPException(
            status_code=403,
            detail="이용이 정지된 계정은 탈퇴할 수 없습니다.",
        )

    if (user.get("role") or "").lower() == "admin":
        raise HTTPException(
            status_code=403,
            detail="관리자 계정은 탈퇴할 수 없습니다.",
        )

    target_user_id = int(user["user_id"])

    with get_db_connection() as conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE inquiries SET admin_id = NULL WHERE admin_id = %s",
                    (target_user_id,),
                )
                # 하위 참조 테이블 순서대로 삭제 후 users 삭제
                for child_sql in (
                    "DELETE FROM user_movies WHERE user_id = %s",
                    "DELETE FROM favorite_people WHERE user_id = %s",
                    "DELETE FROM ratings WHERE user_id = %s",
                    "DELETE FROM recommended_movies WHERE user_id = %s",
                    "DELETE FROM inquiries WHERE user_id = %s",
                    "DELETE FROM posts WHERE user_id = %s",
                ):
                    cursor.execute(child_sql, (target_user_id,))

                cursor.execute(
                    "DELETE FROM users WHERE user_id = %s",
                    (target_user_id,),
                )
            conn.commit()
        except HTTPException:
            conn.rollback()
            raise
        except Exception:
            conn.rollback()
            raise

    clear_session_cookie(response)
    return {"ok": True}

def get_current_user(request: Request) -> Dict[str, Any]:
    """요청 쿠키에서 현재 로그인한 정상 회원 정보를 조회합니다. (미로그인 401, 정지 회원 403)"""
    token = request.cookies.get(SESSION_COOKIE_NAME, "")
    payload = verify_session_token(token)
    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="로그인이 필요합니다.",
        )

    user = query_one(
        """
        SELECT
            user_id,
            login_id,
            password_hash,
            name,
            email,
            nickname,
            profile_image,
            role,
            user_status_id,
            warning_count,
            created_at
        FROM users
        WHERE user_id = %s
        """,
        (payload["uid"],),
    )
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="유효하지 않은 로그인 세션입니다.",
        )

    token_fp = str(payload.get("pw_fp") or "")
    if token_fp:
        current_fp = _password_fingerprint(user.get("password_hash") or "")
        if not hmac.compare_digest(token_fp, current_fp):
            raise HTTPException(
                status_code=401,
                detail="비밀번호가 변경되어 다시 로그인해 주세요.",
            )

    if int(user.get("user_status_id") or 0) == 3:
        raise HTTPException(
            status_code=403,
            detail="이용이 정지된 계정입니다.",
        )

    user.pop("password_hash", None)
    return user

@router.get("/session", summary="현재 로그인 세션 확인")
def session(request: Request, response: Response):
    """
    [목표 응답 예시]
    return {"authenticated": False, "role": None}
    """
    token = request.cookies.get(SESSION_COOKIE_NAME)
    payload = verify_session_token(token)
    if payload is None:
        return {"authenticated": False, "role": None}

    user_id = int(payload["uid"])
    user = query_one(
        """
        SELECT
            user_id,
            password_hash,
            nickname,
            role,
            user_status_id
        FROM users
        WHERE user_id = %s
        """,
        (user_id,),
    )

    if user is None or int(user.get("user_status_id") or 0) == 3:
        clear_session_cookie(response)
        return {"authenticated": False, "role": None}

    token_fp = str(payload.get("pw_fp") or "")
    if token_fp:
        current_fp = _password_fingerprint(user.get("password_hash") or "")
        if not hmac.compare_digest(token_fp, current_fp):
            clear_session_cookie(response)
            return {"authenticated": False, "role": None}

    return {
        "authenticated": True,
        "role": user.get("role") or payload.get("role") or "member",
        "nickname": user.get("nickname") or payload.get("nickname") or "",
    }


@router.post("/find-id", summary="아이디 찾기")
def find_id(body: FindIdRequest):
    """이름과 이메일로 일치하는 회원의 마스킹된 아이디를 조회합니다."""
    name = (body.name or "").strip()
    email = (body.email or "").strip()

    if not name or len(name) > 50:
        raise HTTPException(status_code=422, detail="이름을 올바르게 입력해 주세요.")
    if not email or len(email) > 255 or not EMAIL_PATTERN.fullmatch(email):
        raise HTTPException(status_code=422, detail="올바른 이메일 주소를 입력해 주세요.")

    rows = query_all(
        """
        SELECT user_id, login_id, user_status_id
        FROM users
        WHERE name = %s AND LOWER(email) = LOWER(%s)
        ORDER BY user_id ASC
        """,
        (name, email),
    )

    active_ids = [
        str(r["login_id"])
        for r in rows
        if r.get("login_id") and int(r.get("user_status_id") or 0) != 3
    ]
    if not active_ids:
        raise HTTPException(
            status_code=404,
            detail="일치하는 회원 정보를 찾을 수 없습니다.",
        )

    masked_list = [_mask_login_id(uid) for uid in active_ids]
    return {
        "ok": True,
        "masked_username": masked_list[0],
        "masked_usernames": masked_list,
        "message": "일치하는 아이디를 찾았습니다.",
    }


@router.post("/find-password", summary="비밀번호 찾기 본인 확인")
def find_password(body: FindPasswordRequest, request: Request):
    """이름·이메일·아이디가 일치하는 회원인지 확인하고 비밀번호 재설정 토큰을 발급합니다."""
    client_ip = request.client.host if request.client else "unknown"
    _check_find_pw_rate_limit(client_ip)

    name = (body.name or "").strip()
    email = (body.email or "").strip()
    username = (body.username or "").strip()

    if not name or len(name) > 50:
        raise HTTPException(status_code=422, detail="이름을 올바르게 입력해 주세요.")
    if not email or len(email) > 255 or not EMAIL_PATTERN.fullmatch(email):
        raise HTTPException(status_code=422, detail="올바른 이메일 주소를 입력해 주세요.")
    if not username or not LOGIN_ID_PATTERN.fullmatch(username):
        raise HTTPException(status_code=422, detail="아이디를 올바르게 입력해 주세요.")

    user = query_one(
        """
        SELECT user_id, login_id, user_status_id, role, password_hash
        FROM users
        WHERE login_id = %s AND name = %s AND LOWER(email) = LOWER(%s)
        """,
        (username, name, email),
    )
    if user is None:
        raise HTTPException(
            status_code=404,
            detail="일치하는 회원 정보를 찾을 수 없습니다.",
        )
    if str(user.get("role") or "").strip().lower() == "admin":
        raise HTTPException(
            status_code=403,
            detail="관리자 계정은 비밀번호 찾기로 재설정할 수 없습니다.",
        )
    if int(user.get("user_status_id") or 0) == 3:
        raise HTTPException(
            status_code=403,
            detail="이용이 정지된 계정입니다.",
        )

    reset_token = create_reset_token(
        user_id=int(user["user_id"]),
        username=str(user["login_id"]),
        pw_fp=_password_fingerprint(user.get("password_hash") or ""),
    )
    return {
        "ok": True,
        "verified": True,
        "reset_token": reset_token,
        "message": "본인 확인이 완료되었습니다. 새 비밀번호를 설정해 주세요.",
    }


@router.post("/reset-password", summary="비밀번호 재설정")
def reset_password(body: ResetPasswordRequest):
    """본인 확인 토큰을 검증한 뒤 새 비밀번호 해시로 변경합니다."""
    payload = verify_reset_token(body.reset_token)
    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="재설정 인증이 만료되었거나 올바르지 않습니다. 다시 시도해 주세요.",
        )

    new_password = body.new_password or ""
    if not is_valid_password(new_password):
        raise HTTPException(
            status_code=422,
            detail="비밀번호는 영문·숫자·특수문자를 포함한 8~20자(공백 제외)로 입력해 주세요.",
        )

    user = query_one(
        """
        SELECT user_id, login_id, role, user_status_id, password_hash
        FROM users
        WHERE user_id = %s AND login_id = %s
        """,
        (int(payload["uid"]), str(payload["username"])),
    )
    if user is None or int(user.get("user_status_id") or 0) == 3:
        raise HTTPException(
            status_code=404,
            detail="회원 정보를 찾을 수 없거나 변경할 수 없는 계정입니다.",
        )
    if str(user.get("role") or "").strip().lower() == "admin":
        raise HTTPException(
            status_code=403,
            detail="관리자 계정은 비밀번호 찾기로 재설정할 수 없습니다.",
        )

    token_fp = str(payload.get("pw_fp") or "")
    current_fp = _password_fingerprint(user.get("password_hash") or "")
    if not token_fp or not hmac.compare_digest(token_fp, current_fp):
        raise HTTPException(
            status_code=401,
            detail="이미 사용되었거나 만료된 재설정 토큰입니다. 다시 인증해 주세요.",
        )

    new_hash = hash_password(new_password)
    affected = execute_write(
        """
        UPDATE users
        SET password_hash = %s
        WHERE user_id = %s AND login_id = %s AND password_hash = %s AND user_status_id != 3
        """,
        (new_hash, int(payload["uid"]), str(payload["username"]), user.get("password_hash") or ""),
    )
    if affected < 1:
        raise HTTPException(
            status_code=409,
            detail="비밀번호가 이미 변경되었거나 처리할 수 없습니다. 다시 시도해 주세요.",
        )

    return {
        "ok": True,
        "message": "비밀번호가 성공적으로 변경되었습니다. 새 비밀번호로 로그인해 주세요.",
    }
