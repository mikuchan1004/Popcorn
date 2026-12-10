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
from typing import List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from backend.routers.common import not_ready

router = APIRouter(prefix="/api/auth", tags=["01. 회원 인증 (Auth)"])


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


# --- API 목록 ---
@router.post("/check-id", summary="아이디 중복 확인")
def check_id(body: CheckIdRequest):
    """
    [목표 응답 예시]
    return {"available": True}   # 사용 가능할 때
    return {"available": False}  # 이미 존재하는 아이디일 때
    """
    return not_ready("backend/routers/auth.py", "아이디 중복 확인")


@router.post("/login", summary="로그인")
def login(body: LoginRequest):
    """
    [목표 응답 예시]
    return {"authenticated": True, "role": "user", "nickname": "홍길동"}
    """
    return not_ready("backend/routers/auth.py", "로그인")


@router.post("/signup", summary="회원가입")
def signup(body: SignupRequest):
    """
    [목표 응답 예시]
    return {"ok": True, "message": "회원가입이 완료되었습니다."}
    """
    return not_ready("backend/routers/auth.py", "회원가입")


@router.post("/logout", summary="로그아웃")
def logout():
    """
    [목표 응답 예시]
    return {"ok": True}
    """
    return not_ready("backend/routers/auth.py", "로그아웃")


@router.post("/withdraw", summary="회원 탈퇴")
def withdraw(body: WithdrawRequest):
    """
    [목표 응답 예시]
    return {"ok": True}
    """
    return not_ready("backend/routers/auth.py", "회원 탈퇴")


@router.get("/session", summary="현재 로그인 세션 확인")
def session():
    """
    [목표 응답 예시]
    return {"authenticated": False, "role": None}
    """
    return not_ready("backend/routers/auth.py", "세션 확인")
