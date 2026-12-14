# P.O.P.C.O.R.N (팝콘) 프로젝트 인수인계서

> **작성일:** 2026-12-14  
> **대상 저장소:** `https://github.com/mikuchan1004/Popcorn.git` (`main` 브랜치)  
> **현재 앱 버전:** `1.0.22` (`POPCORN 백엔드 개발 서버`)

이 문서는 **P.O.P.C.O.R.N(팝콘)** 웹 서비스의 전체 구조, 실행 방법, 백엔드 API, 데이터베이스, 프론트엔드 템플릿, 운영·보안 주의사항을 정리한 인수인계서입니다. 처음 프로젝트를 넘겨받는 분도 단계별로 따라 하며 바로 개발과 유지보수를 이어갈 수 있도록 구성했습니다.

---

## 1. 프로젝트 개요 및 팀 정보

### 1.1 서비스 소개
- **서비스명:** P.O.P.C.O.R.N (팝콘)  
  *Preference + Opinion + Prediction + Cinema + Observation + Rating + Navigation*
- **핵심 목적:** 사용자의 취향과 영화 데이터를 분석하여 한국 및 해외 영화 중 적합한 작품을 추천하고, 영화/인물 탐색·커뮤니티·마이페이지·고객센터·관리자 기능을 제공하는 종합 영화 웹 서비스
- **팀 슬로건:** *"영화를 몰라도 팝콘은 준비됐다!"*

### 1.2 팀 구성
| 구분 | 이름 | 비고 |
| :--- | :--- | :--- |
| 팀장 | 김상우 | - |
| 팀원 | 최영욱, 황재성 | 조규혁(조기취업으로 제외) |

### 1.3 핵심 기술 스택
| 영역 | 사용 기술 | 버전/비고 |
| :--- | :--- | :--- |
| **백엔드 프레임워크** | Python + FastAPI + Uvicorn | `fastapi>=0.115,<1`, `uvicorn>=0.30,<1` |
| **템플릿 엔진** | Jinja2 | `Jinja2>=3.1,<4` (`autoescape` 활성화) |
| **프론트엔드** | HTML5, CSS3, Vanilla JavaScript | ES Module 미사용(전역 스크립트 순서 로드 방식) |
| **데이터베이스** | MariaDB / MySQL (`PyMySQL>=1.1,<2`) 및 SQLite3 | `.env`의 `DB_TYPE` 설정으로 전환 가능 |
| **환경 설정** | `python-dotenv>=1.0,<2` | 루트 `.env` 파일 자동 로드 |
| **외부 연동 API** | OMDb, TMDB, YouTube Data API | 영화 정보, 포스터/프로필 이미지, 예고편 조회 |

---

## 2. 프로젝트 폴더·파일 구조 및 담당 파일 안내

### 2.1 전체 디렉터리 구조
```text
f:\Popcorn\
├── main.py                      # FastAPI 앱 진입점 (API 라우터, HTML 페이지, 정적 파일 교통정리)
├── render_pages.py              # Jinja2 공통 렌더러 (pages.json, common_scripts.json 로드)
├── build_preview.py             # DB·백엔드 없이 Live Server용 정적 미리보기(preview/) 생성 스크립트
├── pages.json                   # 전체 53개 HTML 페이지의 템플릿 경로·screen_id·제목 매핑
├── common_scripts.json          # 공통 JS 파일 로드 순서 정의
├── requirements.txt             # Python 필수 패키지 목록
├── .env                         # DB 접속 정보, 외부 API 키, 서버 설정 (Git 커밋 금지)
├── README.md                    # 팀 및 프로젝트 기본 소개
├── BACKEND_START_GUIDE_KR.md    # VS Code 전용 비전공자용 백엔드 시작 가이드
├── HANDOVER.md                  # 현재 인수인계 문서
│
├── backend/                     # 백엔드 핵심 패키지
│   ├── config.py                # .env 로드 및 서버·DB·API 키 설정값 관리
│   ├── db.py                    # MariaDB/SQLite 연결 및 query_all / query_one / execute_write 도우미
│   └── routers/                 # 도메인별 API 라우터 9개 + 공통 응답 도우미
│       ├── health.py            # 서버·DB·외부 API 연결 진단 (/api/health, /api/providers/check)
│       ├── auth.py              # 로그인, 회원가입, 세션 쿠키, 아이디/비밀번호 찾기, 탈퇴
│       ├── catalog.py           # 홈 목록, 검색/장르 필터, 영화 상세, 인물 필모, 포스터, 예고편
│       ├── board.py             # 자유게시판 CRUD
│       ├── mypage.py            # 프로필, 찜(favorites), 볼 영화(watchlist), 관심 인물, 별점
│       ├── support.py           # 공지사항, FAQ, 1:1 문의
│       ├── admin.py             # 관리자 대시보드, 회원/문의/공지/영화 DB 관리
│       ├── ai.py                # AI 영화 추천 요청 및 추천·채팅 이력 조회
│       ├── images.py            # 외부 이미지 중계(/proxy) 및 이미지 첨부 업로드(/upload)
│       └── common.py            # 공통 응답 유틸리티(not_ready 등)
│
├── database/
│   ├── popcorn.db               # 로컬 SQLite 데이터베이스 파일
│   └── schema_example.sql       # 참고용 테이블 설계 초안 (자동 실행되지 않음)
│
├── templates/                   # Jinja2 원본 HTML 템플릿 (화면 수정 시 여기를 수정)
│   ├── base.html                # 공통 레이아웃 틀
│   ├── components/              # head, header-normal, header-admin, footer, scripts
│   ├── pages/                   # 9개 도메인(home, auth, movies, people, board, mypage, support, ai, admin)
│   └── tools/                   # 검토/테스트 도구 페이지 (page-list.html, test.html)
│
├── static/                      # 정적 리소스 (/assets 경로로 서빙됨)
│   ├── style.css                # 전체 스타일시트
│   ├── genres/                  # 장르 이미지 리소스 (webp)
│   ├── uploads/                 # 게시판·포스터 업로드 이미지 저장 위치
│   └── js/                      # 공통 스크립트(01~09) + 도메인별 UI 스크립트(*-ui.js)
│
├── preview/                     # build_preview.py로 생성된 정적 미리보기 HTML (직접 수정 금지)
├── preview_support/             # 정적 미리보기용 더미 데이터 (preview-data.js)
├── docs/                        # 기존 개발·연동 가이드 및 API 명세 문서
└── tests/                       # 프로젝트 무결성 검증 스크립트 (verify_project.py 등)
```

### 2.2 기능별 수정 파일 빠른 안내표
| 수정하려는 기능 | 백엔드 파일 | 프론트엔드 템플릿 / JS |
| :--- | :--- | :--- |
| 서버 포트, DB 종류, 관리자 개발 모드 설정 | `backend/config.py`, `.env` | - |
| DB 연결 및 공통 쿼리 함수 | `backend/db.py` | - |
| 로그인, 회원가입, 아이디/비번 찾기, 탈퇴 | `backend/routers/auth.py` | `templates/pages/auth/`, `static/js/auth-ui.js` |
| 메인 홈, 검색, 영화 상세, 인물 필모, 예고편 | `backend/routers/catalog.py` | `templates/pages/home/`, `movies/`, `people/`, `static/js/04-movie-person.js` |
| 자유게시판 (목록, 상세, 작성, 수정, 삭제) | `backend/routers/board.py` | `templates/pages/board/`, `static/js/board-ui.js` |
| 마이페이지 (프로필, 찜, 볼 영화, 관심 인물, 별점) | `backend/routers/mypage.py` | `templates/pages/mypage/`, `static/js/mypage-ui.js` |
| 고객센터 (공지사항, FAQ, 1:1 문의) | `backend/routers/support.py` | `templates/pages/support/`, `static/js/support-ui.js` |
| 관리자 (대시보드, 회원, 문의, 공지, 영화 DB) | `backend/routers/admin.py` | `templates/pages/admin/`, `static/js/admin-ui.js` |
| AI 영화 추천 및 채팅 이력 | `backend/routers/ai.py` | `templates/pages/ai/`, `static/js/ai-ui.js` |
| 외부 포스터 중계 및 이미지 업로드 | `backend/routers/images.py` | `static/js/01-data-api.js`, `static/js/board-ui.js`, `static/js/admin-ui.js` |
| 서버/외부 API 연결 진단 | `backend/routers/health.py` | - |

---

## 3. 개발 환경 세팅 및 서버 실행 가이드

### 3.1 사전 준비
1. **Python 3.x** 설치 (Windows 환경 기준)
2. **VS Code** 권장 확장 설치:
   - `Python` (실행 및 디버깅용)
   - `Live Server` (`preview/` 정적 미리보기 확인용)

### 3.2 최초 설치 (Windows PowerShell 기준)
프로젝트 루트(`f:\Popcorn`)에서 아래 순서대로 실행합니다. (이미 `.venv` 또는 `venv` 가상환경이 구성되어 있다면 활성화 후 패키지 설치만 확인하세요.)

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3.3 `.env` 환경 변수 설정 안내
`backend/config.py`가 프로젝트 루트의 `.env` 파일을 자동으로 불러옵니다. 실제 비밀번호와 API 키는 절대 코드나 문서에 직접 적지 말고 `.env`에만 보관해야 합니다.

| 분류 | 환경 변수명 | 설명 | 기본값 / 참고 |
| :--- | :--- | :--- | :--- |
| **외부 API** | `OMDB_API_KEY` | OMDb 영화 데이터 API 키 | 미입력 시 OMDb 연동 비활성 |
| **외부 API** | `TMDB_API_KEY` | TMDB 영화·인물·이미지 API 키 | 포스터/인물/예고편 매칭에 사용 |
| **외부 API** | `TMDB_READ_ACCESS_TOKEN` | TMDB 읽기 액세스 토큰 | `.env` 내 보관 |
| **외부 API** | `YOUTUBE_API_KEY` | YouTube 예고편 검색 API 키 | 예고편 후보 조회에 사용 |
| **서버 설정** | `SERVER_HOST` | 바인딩 호스트 주소 | `127.0.0.1` |
| **서버 설정** | `SERVER_PORT` | 서버 실행 포트 | `8000` |
| **서버 설정** | `ALLOW_ADMIN_DEV` | 로컬 개발 시 관리자 페이지 임시 접근 허용 | 기본 `false` (**실서비스 반드시 `false`**) |
| **서버 설정** | `BACKEND_CONNECTED` | `/api/health` 응답에 표시되는 연결 완료 플래그 | `false` / `true` |
| **보안** | `SECRET_KEY` | 세션 쿠키(`popcorn_session`) HMAC 서명 키 | 실서비스 배포 시 반드시 강력한 랜덤 문자열로 변경 |
| **DB 설정** | `DB_TYPE` | 사용할 DB 종류 (`sqlite` 또는 `mariadb` / `mysql`) | `sqlite` |
| **DB 설정** | `SQLITE_DB_PATH` | SQLite 사용 시 DB 파일 경로 | `database/popcorn.db` |
| **DB 설정** | `DB_HOST` | MariaDB/MySQL 서버 호스트 | `127.0.0.1` |
| **DB 설정** | `DB_PORT` | MariaDB/MySQL 포트 | `3306` |
| **DB 설정** | `DB_USER` | MariaDB/MySQL 사용자 계정 | - |
| **DB 설정** | `DB_PASSWORD` | MariaDB/MySQL 비밀번호 | - |
| **DB 설정** | `DB_NAME` | MariaDB/MySQL 데이터베이스명 | `popcorn` |

### 3.4 서버 실행 및 확인
```powershell
.\.venv\Scripts\python.exe main.py
```
또는 VS Code에서 `Ctrl + Shift + B`(작업 실행) / `F5`(디버깅 실행)로 시작할 수 있습니다. `reload=True`가 켜져 있어 Python 파일을 수정하고 저장하면 서버가 자동으로 재시작됩니다.

- **메인 웹사이트:** `http://127.0.0.1:8000/` (자동으로 `/assets/index.html`로 이동)
- **Swagger API 문서·테스트창:** `http://127.0.0.1:8000/docs`
- **UI 검토 도구:** `http://127.0.0.1:8000/test`

---

## 4. 시스템 아키텍처 및 동작 흐름

### 4.1 `main.py` 라우팅 우선순위
`main.py`는 아래 순서대로 요청을 처리하므로, **새로운 라우터를 추가할 때도 순서를 지켜야 합니다.**
1. **백엔드 API 라우터 등록 (9개):** `/api/health`, `/api/auth`, `/api/catalog`, `/api/board`, `/api/mypage`, `/api/support`, `/api/admin`, `/api/ai`, `/api/images`
2. **HTML 페이지 라우터:**
   - `/` → `/assets/index.html` 리다이렉트
   - `/test` → `/assets/test.html` 리다이렉트
   - `/assets/{name}.html` → `pages.json`에 등록된 페이지인지 확인 후 `render_page(filename)`으로 렌더링
   - **관리자 접근 제어:** `screen_id`가 `admin`으로 시작하는 페이지에 접근할 때 `ALLOW_ADMIN_DEV`가 `False`이면 `auth.get_current_user(request)`를 확인하고, `role`이 `"admin"`이 아니거나 비로그인 상태면 `/assets/forbidden.html`로 리다이렉트합니다.
3. **미등록 API Fallback:** `/api/{path:path}` 요청 중 위 9개 라우터에 해당하지 않으면 `503` JSON(`아직 등록되지 않은 백엔드 API입니다`)을 반환합니다.
4. **정적 파일 마운트:** `/assets` 경로에 `static/` 폴더를 연결합니다. (HTML 라우터 뒤에 위치해야 `.html` 요청이 먼저 처리됩니다.)

### 4.2 화면 렌더링 및 정적 미리보기
- **동적 서버 렌더링 (`render_pages.py`):** `pages.json`에서 템플릿과 제목을 찾고, `common_scripts.json`의 JS 목록을 주입해 Jinja2로 렌더링합니다. `autoescape`가 기본 활성화되어 있으므로 사용자 입력 데이터에 `|safe`를 함부로 붙이지 마세요.
- **정적 미리보기 생성 (`build_preview.py`):** `templates/` 또는 `static/`을 수정한 뒤 아래 명령을 실행하면 `preview/` 폴더에 백엔드 없이 열 수 있는 정적 HTML 53개와 리소스가 재생성됩니다.
  ```powershell
  .\.venv\Scripts\python.exe build_preview.py
  ```

### 4.3 인증 및 세션 구조 (`backend/routers/auth.py`)
- 로그인 성공 시 `popcorn_session` 쿠키가 발급됩니다. (만료 기간: 7일 = `60 * 60 * 24 * 7`초)
- 토큰은 `uid`, `role`, `nickname`, `exp`를 JSON 직렬화 후 Base64URL 인코딩하고, `SECRET_KEY` 기반 **HMAC-SHA256** 서명을 붙여 변조를 방지합니다.

---

## 5. 백엔드 API 전체 명세 (9개 라우터 · 51개 엔드포인트)

모든 API는 Swagger UI(`http://127.0.0.1:8000/docs`)에서 요청/응답 스키마를 직접 확인하고 테스트할 수 있습니다.

### 5.1 서버 상태 진단 (`backend/routers/health.py`, prefix: `/api`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `GET` | `/api/health` | 서버 상태, API 키 설정 여부, 실제 DB 연결 상태(`check_db_connection`) 확인 |
| `GET` | `/api/providers/check` | 외부 영화·영상 API(OMDb, TMDB, YouTube) 실제 연결 진단 |

### 5.2 회원 인증 (`backend/routers/auth.py`, prefix: `/api/auth`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `POST` | `/api/auth/check-id` | 아이디 중복 확인 |
| `POST` | `/api/auth/login` | 로그인 및 `popcorn_session` 세션 쿠키 발급 |
| `POST` | `/api/auth/signup` | 회원가입 (비밀번호 해시 저장) |
| `POST` | `/api/auth/logout` | 로그아웃 (세션 쿠키 삭제) |
| `POST` | `/api/auth/withdraw` | 회원 탈퇴 |
| `GET` | `/api/auth/session` | 현재 로그인 세션 상태 확인 |
| `POST` | `/api/auth/find-id` | 아이디 찾기 |
| `POST` | `/api/auth/find-password` | 비밀번호 찾기 본인 확인 |
| `POST` | `/api/auth/reset-password` | 비밀번호 재설정 |

### 5.3 영화·인물 카탈로그 (`backend/routers/catalog.py`, prefix: `/api/catalog`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `GET` | `/api/catalog/home` | 메인 홈 영화 목록 조회 |
| `GET` | `/api/catalog/search` | 영화·인물 검색 및 장르 필터 |
| `GET` | `/api/catalog/movie` | 영화 상세 정보 (출연진, 장르, 평점, 상영일/등급 등) |
| `GET` | `/api/catalog/artwork` | 영화 포스터/배경 이미지 조회 |
| `GET` | `/api/catalog/person-movies` | 인물 상세 및 참여작 목록 |
| `GET` | `/api/catalog/person-profile` | 인물 프로필 사진 조회 |
| `GET` | `/api/catalog/person-roles` | 인물 역할 추가 불러오기 |
| `GET` | `/api/catalog/trailers` | 예고편 후보 조회 (YouTube/TMDB 매칭) |

### 5.4 자유게시판 (`backend/routers/board.py`, prefix: `/api/board`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `GET` | `/api/board/posts` | 게시글 목록 조회 |
| `GET` | `/api/board/posts/{post_id}` | 게시글 상세 조회 (조회수 증가 포함) |
| `POST` | `/api/board/posts` | 게시글 작성 |
| `PUT` | `/api/board/posts/{post_id}` | 게시글 수정 (작성자 검증) |
| `DELETE` | `/api/board/posts/{post_id}` | 게시글 삭제 (작성자/권한 검증) |

### 5.5 마이페이지 (`backend/routers/mypage.py`, prefix: `/api/mypage`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `GET` | `/api/mypage/profile` | 내 프로필 조회 |
| `PATCH` | `/api/mypage/profile` | 내 프로필 수정 |
| `GET` | `/api/mypage/favorites` | 찜한 영화 목록 조회 |
| `POST` | `/api/mypage/favorites` | 찜한 영화 추가 |
| `DELETE` | `/api/mypage/favorites/{movie_id}` | 찜한 영화 해제 |
| `GET` | `/api/mypage/watchlist` | 볼 영화(워치리스트) 목록 조회 |
| `POST` | `/api/mypage/watchlist` | 볼 영화(워치리스트) 추가 |
| `DELETE` | `/api/mypage/watchlist/{movie_id}` | 볼 영화(워치리스트) 해제 |
| `GET` | `/api/mypage/favorite-people` | 관심 인물 목록 조회 |
| `POST` | `/api/mypage/favorite-people` | 관심 인물 추가 |
| `DELETE` | `/api/mypage/favorite-people/{person_id}` | 관심 인물 해제 |
| `GET` | `/api/mypage/ratings` | 내가 남긴 영화 별점 목록 조회 |
| `POST` | `/api/mypage/ratings` | 영화 별점 등록 및 수정 |
| `DELETE` | `/api/mypage/ratings/{movie_id}` | 영화 별점 삭제 |

### 5.6 고객센터 (`backend/routers/support.py`, prefix: `/api/support`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `GET` | `/api/support/notices` | 공지사항 목록 조회 |
| `GET` | `/api/support/faq` | 자주 묻는 질문(FAQ) 목록 조회 |
| `GET` | `/api/support/inquiries` | 내 1:1 문의 내역 조회 |
| `POST` | `/api/support/inquiries` | 1:1 문의 등록 |

### 5.7 관리자 (`backend/routers/admin.py`, prefix: `/api/admin`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `GET` | `/api/admin/summary` | 관리자 대시보드 요약 통계 |
| `GET` | `/api/admin/users` | 전체 회원 목록 조회 |
| `POST` | `/api/admin/users/{user_id}/status` | 회원 경고·상태·권한 관리 |
| `GET` | `/api/admin/inquiries` | 전체 고객 문의 목록 조회 |
| `POST` | `/api/admin/inquiries/{inquiry_id}/answer` | 1:1 문의 답변 등록/수정 |
| `POST` | `/api/admin/notices` | 공지사항 등록 |
| `DELETE` | `/api/admin/notices/{notice_id}` | 공지사항 삭제 |
| `GET` | `/api/admin/movies/{movie_id}` | 관리자 영화 단건 조회 |
| `POST` | `/api/admin/movies` | 관리자 영화 DB 등록 |
| `PUT` | `/api/admin/movies/{movie_id}` | 관리자 영화 DB 수정 |
| `DELETE` | `/api/admin/movies/{movie_id}` | 관리자 영화 DB 삭제 |

### 5.8 AI 영화 추천 (`backend/routers/ai.py`, prefix: `/api/ai`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `POST` | `/api/ai/recommend` | 사용자 프롬프트에서 장르 키워드·토큰을 추출해 DB 평점 기반 추천(최대 6편). 로그인 시 추천 영화 및 채팅 내역을 DB에 저장 |
| `GET` | `/api/ai/history` | 내 AI 추천 영화 이력 조회 |
| `GET` | `/api/ai/chats` | 내 AI 채팅 내역 조회 |

### 5.9 이미지 중계·업로드 (`backend/routers/images.py`, prefix: `/api/images`)
| 메서드 | 경로 | 기능 요약 |
| :--- | :--- | :--- |
| `GET` | `/api/images/proxy` | 허용 도메인 화이트리스트(`image.tmdb.org`, `m.media-amazon.com`, `i.ytimg.com` 등)에 한해 외부 이미지를 5MB 이하로 중계(24시간 캐시) |
| `POST` | `/api/images/upload` | Base64 이미지 데이터(jpeg/png/webp/gif)를 디코딩해 `static/uploads/` 하위에 저장 |

---

## 6. 데이터베이스(DB) 구조 및 연결 방식

### 6.1 연결 방식 (`backend/db.py`)
- `DB_TYPE`이 `mariadb` 또는 `mysql`이면 `PyMySQL`(`utf8mb4`, `DictCursor`, `connect_timeout=5`, `autocommit=False`)으로 접속하고, 그 외(기본 `sqlite`)에는 `database/popcorn.db`에 연결합니다.
- 제공 헬퍼 함수:
  - `query_all(sql, params)`: 다건 조회 (`List[Dict]`)
  - `query_one(sql, params)`: 단건 조회 (`Optional[Dict]`)
  - `execute_write(sql, params)`: `INSERT/UPDATE/DELETE` 실행 후 자동 `commit()`, 예외 발생 시 자동 `rollback()`

### 6.2 백엔드 코드에서 사용하는 주요 테이블 현황
실제 라우터 코드(`backend/routers/*.py`)에서 조회·수정하는 테이블은 다음과 같습니다.

| 도메인 | 참조 테이블명 |
| :--- | :--- |
| **회원 및 상태** | `users`, `user_status` |
| **영화·인물·카탈로그** | `movies`, `genres`, `movie_genres`, `movie_countries`, `people`, `castings`, `kmrd_ratings` |
| **마이페이지 활동** | `user_movies`, `favorite_people`, `ratings` |
| **게시판·고객센터** | `posts`, `notices`, `inquiries`, `inquiry_status` |
| **AI 추천·채팅** | `ai_chat_history`, `recommended_movies` |

> **참고:** `database/schema_example.sql`은 초기 설계 참고용 초안(`users`, `posts`, `inquiries`)이며 자동으로 실행되지 않습니다. 실제 운영/개발 DB(MariaDB 또는 `database/popcorn.db`)에 이미 데이터가 저장되어 있으므로 테이블 구조를 임의로 변경하거나 초기화(`DROP`, `TRUNCATE`, 무단 `DELETE`)하지 마세요.

### 6.3 DB 작성 필수 보안 규칙
- SQL 문자열에 Python 변수를 `+`나 `f-string`으로 직접 결합하지 말고, 반드시 파라미터 바인딩(`%s` 또는 SQLite `?`)을 사용하세요.

---

## 7. 프론트엔드 화면(HTML) 및 스크립트(JS) 구성

### 7.1 페이지 그룹 분류 (`templates/pages/` 및 `pages.json`, 총 53개)
| 그룹(`group`) | 페이지 수 | 주요 화면 |
| :--- | :---: | :--- |
| `home` | 2 | 메인(`index.html`), 로딩(`loading.html`) |
| `auth` | 10 | 로그인, 회원가입, 아이디/비밀번호 찾기, 회원 탈퇴, 접근 오류(`forbidden.html` 등) |
| `movies` | 7 | 검색, 검색 결과, 전체 장르, 장르별 영화, 영화 상세, 기본정보, 출연/제작진 |
| `people` | 2 | 인물 검색 결과(`person-results.html`), 인물 참여 영화(`person-films.html`) |
| `board` | 6 | 자유게시판 목록, 글 상세, 내 글 상세, 작성, 수정, 입력 오류 |
| `mypage` | 7 | 마이페이지, 계정 정보, 찜한 영화, 볼 영화, 좋아하는 배우, 영화/배우 선택 팝업 |
| `support` | 6 | 고객지원, 공지사항, FAQ, 문의 작성, 문의 내역, 건의사항 |
| `ai` | 2 | AI 추천 채팅(`ai.html`), 추천 채팅 리스트(`recommendations.html`) |
| `admin` | 9 | 관리자 대시보드, 회원 관리, 문의 관리/답변 팝업, 공지 관리/상세, 영화 DB 관리/추가/수정 |
| `tools` | 2 | 페이지 목록(`page-list.html`), UI 테스트 도구(`test.html`) |

### 7.2 JavaScript 로드 구조 (`common_scripts.json` & `templates/components/scripts.html`)
공통 스크립트는 아래 순서로 로드되며, **순서를 바꾸면 전역 객체 초기화가 깨질 수 있습니다.**
1. `kmrd-ui.js` (검토/로딩 도구 및 KMRD 화면 연결)
2. `01-data-api.js` (API 요청 헬퍼, 포스터/인물 캐시)
3. `02-ui-components.js` (공통 헤더·카드·폼·테이블 조각)
4. `03-profile.js` (사용자 프로필 및 상태 관리)
5. `04-movie-person.js` (영화 상세·인물·참여작 렌더링)
6. `05-legacy-pages.js` (기존 레거시 화면 호환 함수)
7. `06-navigation.js` (페이지 판별, 링크 이동, 공통 검색 이벤트)
8. `07-responsive.js` (PC/모바일 반응형 동작)
9. `08-popup.js` (팝업 스크롤/포커스 제어)
10. `09-start.js` (`installKMRD` 및 전체 화면 초기화)
11. 도메인별 UI 스크립트: `ai-ui.js`, `mypage-ui.js`, `board-ui.js`, `support-ui.js`, `admin-ui.js` (및 `auth-ui.js`, `review-events.js`, `test-tool.js`)

### 7.3 프론트엔드 수정 시 주의사항
- `preview/` 폴더의 HTML은 `build_preview.py`가 자동 생성하는 산출물입니다. **화면을 고칠 때는 반드시 `templates/` 또는 `static/`을 수정**한 뒤 `build_preview.py`를 실행하세요.

---

## 8. 검증·테스트 방법 및 최근 주요 변경 이력

### 8.1 프로젝트 무결성 검증
1. **정적 링크·템플릿 검증:**
   ```powershell
   .\.venv\Scripts\python.exe tests\verify_project.py
   ```
2. **서버·DB·외부 API 상태 확인:** 서버 실행 후 아래 URL을 호출합니다.
   - `http://127.0.0.1:8000/api/health`
   - `http://127.0.0.1:8000/api/providers/check`

### 8.2 최근 주요 개발·수정 이력 (Git 커밋 기준)
- `b7d36d7` 관리자 영화 상영일·상영등급 보완, 포스터·게시판 첨부파일 업로드(`/api/images/upload`) 및 예고편 매칭 개선
- `bcbed93` 인증·API 진단 라우터(`/api/providers/check`) 추가, 영화 포스터·줄거리 매칭 개선 및 검증 스크립트 최신화
- `8f520c2`, `58c68f9` `README.md` 팀원 소개 및 사이트 스크린샷 정리
- `ba8aeb3`, `7c2b2f4`, `745d693` 관리자 영화 DB 등록/수정/삭제 API 및 추가/수정 팝업 구현
- `f2cf48c`, `2768550` AI 추천 채팅 기록 및 추천 영화 DB 저장 연동
- `209f5aa`, `5472555`, `16ac367`, `bb1d1ae` 마이페이지 관심 영화·배우 프로필 이미지 표시 및 별점/관심목록 DB 저장 연동

---

## 9. 보안·운영 주의사항 및 참고 문서

### 9.1 운영 및 보안 체크리스트
- [ ] **`.env` 파일 Git 커밋 금지:** `.gitignore` 상태를 유지하고, API 키나 DB 비밀번호가 노출되지 않도록 주의하세요.
- [ ] **운영 배포 시 `ALLOW_ADMIN_DEV=false` 확인:** 개발 편의를 위해 `true`로 바꿨다면 배포 전 반드시 `false`로 되돌려야 관리자 페이지가 보호됩니다.
- [ ] **`SECRET_KEY` 교체:** 기본값(`dev-only-change-this-in-env`) 대신 충분히 긴 무작위 문자열을 `.env`에 설정하세요.
- [ ] **원본 데이터 백업:** 운영 DB 스키마 변경이나 대량 작업 전 반드시 백업을 수행하세요.

### 9.2 함께 읽어보면 좋은 기존 문서
- [README.md](file:///f:/Popcorn/README.md) — 프로젝트 소개 및 팀원 정보
- [BACKEND_START_GUIDE_KR.md](file:///f:/Popcorn/BACKEND_START_GUIDE_KR.md) — VS Code 기반 초보자용 시작 가이드
- [docs/01_START_HERE.md](file:///f:/Popcorn/docs/01_START_HERE.md) — Jinja2 템플릿 및 프론트엔드 구조 설명
- [docs/02_PAGE_GUIDE.md](file:///f:/Popcorn/docs/02_PAGE_GUIDE.md) — 화면별 구조 가이드
- [docs/03_VALIDATION.md](file:///f:/Popcorn/docs/03_VALIDATION.md) — 검증 절차 가이드
- [docs/API_CONTRACT.md](file:///f:/Popcorn/docs/API_CONTRACT.md) — 초기 API 계약 명세
