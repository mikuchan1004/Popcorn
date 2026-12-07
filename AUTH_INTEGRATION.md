# POPCORN v1.0.22 — 회원 UI 및 인증 연동 안내

## 설치/실행
- 통합판: 기존 방식대로 `python main.py` (기본 8000). `/`는 로그인.
- 일반 HTML 페이지는 비로그인 상태에서도 열 수 있다. 최초 접속은 로그인 화면이며 일반 페이지 직접 열람은 개발용으로 유지한다. 로그인 화면의 둘러보기 버튼은 제거했다. 관리자 HTML은 서버에서 인증 및 역할을 확인한다. 팀 회원 인증 미연동 시 로그인/회원가입/중복확인/탈퇴/로그아웃 성공을 만들지 않는다.
- 개발용 UI 검토: 통합판 `.env`에 `POPCORN_ENABLE_REVIEW=1`을 추가하고 재실행, `/test` 접속. Windows CMD에서 `set POPCORN_ENABLE_REVIEW=1` 후 `python main.py`도 가능. 통합판 기본값 0. 실제 서비스에서는 반드시 0으로 유지. 검토 iframe의 헤더 확인은 개발 편의용이며 인증 수단이 아니다. 신뢰된 로컬 환경에서만 사용.
- UI 미리보기판: `python main.py` (기본 8001), `/test`에서 검토 가능. 실제 회원 인증이나 외부 API가 없는 검토 전용. 일반 서비스 HTML 열람 가능. 관리자 페이지는 검토 모드에서만 열람 가능.
- 프런트엔드판: HTML/CSS/JS 소스용. 파일을 직접 열면 서버 접근 제한을 보장할 수 없고 실제 회원 인증/카탈로그 검색은 서버가 필요하다.

## 백엔드 담당자 연결 계약
`routers/auth_bridge.py`는 연동 접점만 제공한다. DB/회원 계정/세션 구현은 없다. 팀 구현을 `app.state.popcorn_auth = <팀 adapter>`에 등록한다. 함수는 sync 또는 async 가능하나 blocking 작업은 async 이벤트 루프를 막지 않도록 구현한다. 기존 팀 API가 있다면 `frontend/auth-ui.js`의 `call()` 경로와 데이터 매핑 또는 브리지 메서드를 조정한다. 기존 코드 덮어쓰기 금지. `data-backend-owned`는 팀이 직접 처리하는 폼에 붙이면 본 버전의 폼 이벤트를 건너뛴다.

| 메서드 | 요청 | 응답/책임 |
|---|---|---|
| `session(request)` | 쿠키 검증 | 서버가 검증한 `{authenticated: true, user_id: ..., role: 'member' 또는 'admin'}` 또는 미인증 `None`. 클라이언트 입력이나 로컬스토리지를 신뢰하지 않는다. |
| `login(request, payload)` | `{username,password}` | 검증 성공 시 `{authenticated:true}`와 서버 발급 세션 쿠키(예: JSONResponse.set_cookie); 실패 401. |
| `check_id(request,payload)` | `{username}` | `{available:true/false}`. 회원가입 시 DB unique 제약으로 재검사 필요. |
| `signup(request,payload)` | `{name,email,username,password,nickname,terms,favorite_movie_ids,favorite_person_ids}` | `{ok:true}`는 실제 저장 후에만 반환. 실패 409/422 등. 선택 ID는 KMRD 존재 여부 재검사. |
| `withdraw(request,payload)` | `{username,password}` | 로그인한 user_id에 한해서 재인증 후 실제 탈퇴 처리 및 세션 폐기/쿠키 만료, 성공 `{ok:true}`. 다른 사용자 ID 요청 거부. |
| `logout(request)` | 서버 세션 | 서버 세션 폐기 및 쿠키 만료 후 `{ok:true}`. |

팀 인증은 안전한 비밀번호 해시, HttpOnly/SameSite/Secure 쿠키(HTTPS 환경), 서버 세션 만료·회전, 로그인 속도 제한, CSRF 방어, 권한 검사, 개인정보 보존 정책, 약관/개인정보 처리방침을 구현해야 한다. 브리지의 동일 Origin 검사는 기본 보조 수단이다. 프록시 뒤에서는 신뢰할 수 있는 Host/Origin 설정을 사용한다. 기존 KMRD 읽기 전용 공개 API는 회원가입 검색과 기존 팀 연동을 유지하기 위해 변경하지 않았다. 실제 비공개 회원/관리자 API는 팀이 각각 서버 권한 검사를 반드시 적용해야 한다. 검토 모드에서 개인 데이터 API를 노출하지 않는다. 팀에서 별도 인증 라우터를 이미 작성했다면 동일 경로 중복 등록을 피한다.

## 신규 검증 조건 (팀 정책 확정 전 임시)
- 아이디: 영문/숫자/밑줄 4~20자. 중복확인 뒤 변경하면 초기화.
- 비밀번호: 8~20자, 영문/숫자/특수문자 각각 포함, 공백 불가. 실제 로그인은 기존 비밀번호 정책을 강제하지 않고 비어있음/기본 형식만 검사한다. 팀 정책 확정 시 `auth-ui.js`와 `auth_bridge.py` 양쪽을 맞춰 변경한다.
- 회원가입 필수 입력 이름/이메일/아이디/비밀번호/비밀번호 확인/닉네임/동의. 실제 약관 내용은 팀에서 제공해야 한다. 영화/인물 선택은 선택사항이며 기존 KMRD 인물 검색은 배우 이외 제작진도 포함할 수 있다.
- 검토 모드에서만 중복확인 결과 및 인증 오류를 시연한다. 일반 화면은 실서버 결과만 사용한다. 비밀번호는 브라우저 저장소에 저장하지 않는다.

## UI 변경
- 로그인/회원가입/탈퇴 확인 팝업: 기존 색상, 모바일 최대 높이, 화면 블러, 배경 차단. 로그인 오류 시 아이디 유지. 영화·배우 선택은 회원가입 내부 팝업, 검색/페이지 이동, 선택 취소/완료, 기존 입력값 유지.
- 인물 참여 영화 역할 조회는 전체 확인 완료 또는 오류/85초 역할 조회 한도까지 중앙 로딩 팝업. 일반 화면 진행률은 숨김, UI 검토는 표시. 외부 API 응답에 따라 일부 참여작만 확인될 수 있다.
- 영화 상세 줄거리: 원문을 3줄로 접어서 표시하고 넘치면 더보기/접기. AI 재요약 아님. 화면 폭에 따라 표시 글자 수 다름.
- 일반 페이지의 일괄 로그인 차단 및 클라이언트 세션 재검사 제거. 관리자 페이지는 실제 서버 역할 확인 및 뒤로가기 복원/탭 재표시 시 세션 재검사. 비로그인 관리자 접근은 `/assets/login.html?warning=required`로 이동. 개인정보/회원 전용 쓰기 API에는 서버 인증 필수.

## 기존 팀 코드와 병합
v1.0.19 배포본 기준. 팀원이 이후 직접 작성한 파일은 제공되지 않아 자동 병합하지 않음. 주요 변경: `frontend/auth-ui.js`(신규), `frontend/style.css`, `frontend/kmrd-ui.js`, 각 HTML의 버전과 공통 스크립트 로드, login/signup/withdraw-confirm/mypage/admin 관련 마크업, `routers/auth_bridge.py`(신규), `main.py`, `core/config.py`, `.env.example`. 팀이 기존 로그인/회원가입 등을 직접 구현했다면 파일 전체 교체 대신 필요한 부분만 병합. 원본 CSV/ML/외부 API 조회 로직 자체는 유지.

## 검증 범위
v1.0.20 당시 자동 테스트(모의 서버 인증 포함) 91개 및 30 subtests 통과. v1.0.21 검증은 GUEST_ACCESS_UPDATE.md 참고. v1.0.22에서는 로그인 화면의 둘러보기 링크만 제거했다. 브라우저의 로컬 URL 접근은 실행 환경에서 차단되어 HTML/CSS/JS 직접 렌더링 + 모의 API 응답으로 390px/1280px 동작을 확인. 실제 외부 API 및 회원 DB 인증/탈퇴는 검증하지 않음.
