# 🍿 P.O.P.C.O.R.N (팝콘) 프로젝트 인수인계서

> **작성일:** 2026-12-14  
> **프로젝트 저장소:** `https://github.com/mikuchan1004/Popcorn.git` (`main` 브랜치)  
> **현재 앱 버전:** `1.0.22` (`POPCORN 백엔드 개발 서버`)

이 문서는 **프로그래밍이 익숙하지 않은 분(비전공자)**도 이 프로젝트를 처음 넘겨받았을 때 **"아, 이게 무슨 프로그램이고 어디를 어떻게 만지면 되는구나!"** 하고 바로 이해할 수 있도록 쉽게 풀어 쓴 인수인계서입니다.

---

## 1. 처음 보시는 분을 위한 3분 요약 & 쉬운 용어 사전

### 1.1 이 프로젝트는 무엇인가요?
- **서비스 이름:** **P.O.P.C.O.R.N (팝콘)**  
  (*Preference + Opinion + Prediction + Cinema + Observation + Rating + Navigation*)
- **한 줄 소개:** 사용자의 취향과 영화 데이터를 바탕으로 한국·해외 영화를 추천해 주고, 영화 검색·인물 정보·자유게시판·마이페이지·고객센터·관리자 기능까지 제공하는 **영화 종합 웹사이트**입니다.
- **팀 슬로건:** *"영화를 몰라도 팝콘은 준비됐다!"*
- **만든 팀원:** 팀장 **김상우** / 팀원 **최영욱, 황재성** *(조규혁은 조기취업으로 제외)*

### 1.2 "나는 지금 무엇을 하고 싶나요?" 상황별 바로가기
| 지금 하고 싶은 일 | 먼저 읽을 곳 |
| :--- | :--- |
| 컴퓨터에 설치하고 **내 PC에서 웹사이트 켜보기** | 👉 [3장. 설치 및 서버 실행](#3-처음부터-따라-하는-설치-및-서버-실행) |
| **화면 글자, 버튼, 디자인**을 고치고 싶어요 | 👉 [2장. 파일 지도](#2-프로젝트-폴더파일-지도-어디를-열어야-하나요) & [7장. 화면과 동작 수정](#7-화면html과-동작js-수정할-때-꼭-알아둘-것) |
| 로그인, 게시판, AI 추천 등 **실제 기능(서버)**을 확인하고 싶어요 | 👉 [5장. 백엔드 기능 전체 목록](#5-백엔드-기능api-전체-목록-9개-파일--51개-기능) |
| **오류가 나거나 화면이 안 나와서** 막혔어요 | 👉 [9장. 자주 막히는 상황 해결집(Q&A)](#9-자주-막히는-상황-해결집-qa) |

### 1.3 개발 용어가 낯설다면? (식당 비유로 1분 이해)
| 용어 | 식당 비유 | 이 프로젝트에서 뜻하는 것 |
| :--- | :--- | :--- |
| **프론트엔드** (`templates/`, `static/`) | 손님이 앉아 보는 **홀·메뉴판·인테리어** | 브라우저 화면에 보이는 글자, 그림, 버튼, 색상 |
| **백엔드** (`backend/`, `main.py`) | 주문을 받아 요리하는 **주방** | 로그인 확인, 영화 검색, 글 저장 등 눈에 안 보이는 실제 처리 |
| **API** | 홀과 주방을 연결하는 **주문서** | 화면에서 "로그인해 줘", "영화 목록 줘" 하고 서버에 보내는 요청 |
| **라우터** (`backend/routers/`) | 한식·양식·디저트 **분야별 담당 셰프** | 회원 담당(`auth.py`), 영화 담당(`catalog.py`)처럼 기능별로 나눈 파일 |
| **데이터베이스(DB)** (`database/`) | 식재료를 보관하는 **냉장고·창고** | 회원 정보, 영화, 게시글, 별점 등이 영구적으로 저장되는 곳 |
| **`.env` 파일** | 가게 비밀번호와 열쇠를 넣어둔 **금고** | DB 비밀번호, 외부 API 키 등 남에게 보여주면 안 되는 비밀 설정 |
| **Jinja2 템플릿** | 빈 칸만 바꿔 찍어내는 **틀(인쇄판)** | 모든 페이지에 공통으로 들어가는 상단 메뉴·하단 안내를 한 번에 관리 |
| **가상환경 (`.venv`)** | 이 가게 요리만을 위한 **전용 도구함** | 내 PC의 다른 프로그램과 섞이지 않도록 필요한 도구만 따로 담아둔 폴더 |

---

## 2. 프로젝트 폴더·파일 지도 ("어디를 열어야 하나요?")

### 2.1 폴더 구조 한눈에 보기
```text
f:\Popcorn\
├── main.py                      # ⭐ 프로그램 시작 스위치 (전체 요청 교통정리)
├── render_pages.py              # 공통 틀(base.html)과 화면 내용을 합쳐주는 도구
├── build_preview.py             # 서버를 켜지 않고도 화면을 미리 볼 수 있게 파일을 만들어주는 도구
├── pages.json                   # 전체 53개 화면의 이름·제목·파일 위치 목록표
├── common_scripts.json          # 모든 화면에서 공통으로 불러오는 자바스크립트 순서표
├── requirements.txt             # 이 프로젝트 실행에 필요한 파이썬 도구 목록
├── .env                         # 🔒 DB 비밀번호·API 키 보관 금고 (외부 유출·Git 업로드 금지)
├── README.md                    # 프로젝트 기본 소개서
├── BACKEND_START_GUIDE_KR.md    # VS Code 클릭만으로 실행하는 비전공자용 시작 안내서
├── HANDOVER.md                  # 지금 보고 계신 인수인계서
│
├── backend/                     # [주방] 실제 서버 기능 코드 모음
│   ├── config.py                # 금고(.env)에서 설정값을 꺼내오는 파일
│   ├── db.py                    # 창고(DB: MariaDB 또는 SQLite)에 연결해 주는 도우미
│   └── routers/                 # 분야별 담당 기능 파일 9개
│       ├── health.py            # 서버·DB·외부 API가 살아있는지 확인
│       ├── auth.py              # 로그인, 회원가입, 아이디/비밀번호 찾기, 회원 탈퇴
│       ├── catalog.py           # 메인 화면 영화, 검색, 영화 상세, 인물 정보, 포스터, 예고편
│       ├── board.py             # 자유게시판 (목록, 상세, 글쓰기, 수정, 삭제)
│       ├── mypage.py            # 마이페이지 (내 정보, 찜한 영화, 볼 영화, 관심 인물, 별점)
│       ├── support.py           # 고객센터 (공지사항, FAQ, 1:1 문의)
│       ├── admin.py             # 관리자 (대시보드, 회원/문의/공지/영화 DB 관리)
│       ├── ai.py                # AI 영화 추천 및 대화 내역 저장/조회
│       ├── images.py            # 외부 포스터 이미지 가져오기 & 사진 첨부 업로드
│       └── common.py            # 공통 안내 메시지 도우미
│
├── database/
│   ├── popcorn.db               # 내 PC 연습용 SQLite 데이터베이스 파일
│   └── schema_example.sql       # 참고용 테이블 설계도 초안 (자동 실행 안 됨)
│
├── templates/                   # [홀 디자인 원본] 화면을 고칠 때는 반드시 여기를 수정!
│   ├── base.html                # 모든 화면의 뼈대 (머리말+본문+꼬리말 구조)
│   ├── components/              # 공통 조각 (상단 메뉴, 관리자 메뉴, 하단 정보 등)
│   ├── pages/                   # 53개 실제 화면 HTML (기능별 폴더 9개)
│   └── tools/                   # 화면 검토용 도구 페이지 (page-list.html, test.html)
│
├── static/                      # [꾸미기·동작 파일]
│   ├── style.css                # 색상, 글꼴, 여백 등 디자인 스타일
│   ├── genres/                  # 장르 대표 이미지들
│   ├── uploads/                 # 사용자가 게시판·관리자에서 올린 이미지 저장소
│   └── js/                      # 화면 버튼 클릭·API 호출을 담당하는 자바스크립트
│
├── preview/                     # ⚠️ 자동 생성된 미리보기 폴더 (여기를 직접 고치면 안 됨!)
├── preview_support/             # 미리보기용 임시 가짜 데이터
├── docs/                        # 기존 개발 가이드 및 API 문서 모음
└── tests/                       # 프로젝트가 깨진 곳은 없는지 검사하는 도구 (verify_project.py)
```

### 2.2 "이걸 고치고 싶어요!" 빠른 파일 안내표
| 하고 싶은 작업 | 열어야 할 백엔드(서버) 파일 | 열어야 할 프론트엔드(화면) 폴더 |
| :--- | :--- | :--- |
| 서버 포트, DB 연결, 관리자 임시 열기 설정 | `backend/config.py` 또는 `.env` | - |
| 로그인, 회원가입, 아이디/비밀번호 찾기, 탈퇴 | `backend/routers/auth.py` | `templates/pages/auth/`, `static/js/auth-ui.js` |
| 메인 홈, 영화 검색, 상세 정보, 인물, 예고편 | `backend/routers/catalog.py` | `templates/pages/home/`, `movies/`, `people/` |
| 자유게시판 글쓰기/수정/삭제/조회 | `backend/routers/board.py` | `templates/pages/board/`, `static/js/board-ui.js` |
| 마이페이지 (내 정보, 찜, 볼 영화, 관심 인물, 별점) | `backend/routers/mypage.py` | `templates/pages/mypage/`, `static/js/mypage-ui.js` |
| 고객센터 (공지사항, FAQ, 1:1 문의) | `backend/routers/support.py` | `templates/pages/support/`, `static/js/support-ui.js` |
| 관리자 페이지 (회원, 문의 답변, 공지, 영화 DB 관리) | `backend/routers/admin.py` | `templates/pages/admin/`, `static/js/admin-ui.js` |
| AI 영화 추천 및 채팅 기록 | `backend/routers/ai.py` | `templates/pages/ai/`, `static/js/ai-ui.js` |
| 포스터·프로필 이미지 중계 및 사진 업로드 | `backend/routers/images.py` | `static/js/01-data-api.js`, `board-ui.js`, `admin-ui.js` |

---

## 3. 처음부터 따라 하는 설치 및 서버 실행

> 💡 **팁:** VS Code를 쓰신다면 [BACKEND_START_GUIDE_KR.md](file:///f:/Popcorn/BACKEND_START_GUIDE_KR.md)에 나와 있는 것처럼 `Ctrl + Shift + P` → `Tasks: Run Task` 메뉴로 클릭만 해서도 실행할 수 있어요!

### 3.1 준비물
1. **Python 3** 설치 (Windows 환경 기준)
2. **VS Code** 설치 후 권장 확장 2개 설치:
   - `Python` (파이썬 실행·디버깅용)
   - `Live Server` (정적 미리보기 화면 확인용)

### 3.2 처음 딱 한 번만 하는 설치 (PowerShell 복사·붙여넣기)
VS Code 상단 메뉴 **`터미널` → `새 터미널`**을 열고 아래 3줄을 순서대로 실행합니다. (이미 `.venv` 폴더가 있다면 3번째 줄만 확인하시면 됩니다.)

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3.3 `.env` 금고 파일 설정 항목 안내
프로젝트 최상단에 있는 `.env` 파일에는 비밀번호와 외부 서비스 열쇠(API 키)가 들어 있습니다. **실제 값은 절대 문서나 채팅, GitHub에 올리지 마세요!** 각 항목의 뜻만 아래 표에서 확인하세요.

| 구분 | 항목 이름 | 무슨 역할인가요? |
| :--- | :--- | :--- |
| **외부 영화 정보** | `OMDB_API_KEY` | OMDb 사이트에서 영화 정보를 가져올 때 쓰는 열쇠 |
| **외부 영화 정보** | `TMDB_API_KEY` | TMDB에서 영화 포스터·줄거리·배우 사진을 가져오는 열쇠 |
| **외부 영화 정보** | `TMDB_READ_ACCESS_TOKEN` | TMDB 읽기 전용 인증 토큰 |
| **외부 영상** | `YOUTUBE_API_KEY` | YouTube에서 영화 예고편 영상을 검색하는 열쇠 |
| **서버 실행** | `SERVER_HOST` | 서버 주소 (보통 내 PC 전용인 `127.0.0.1`) |
| **서버 실행** | `SERVER_PORT` | 서버 문 번호 (기본 `8000`) |
| **관리자 테스트** | `ALLOW_ADMIN_DEV` | `true`면 로그인 없이도 관리자 화면 확인 가능 (**실제 운영 시 반드시 `false`**) |
| **상태 표시** | `BACKEND_CONNECTED` | `/api/health` 점검 화면에 연결 완료 여부를 표시 (`true` / `false`) |
| **보안 열쇠** | `SECRET_KEY` | 로그인 출입증(쿠키)을 위조하지 못하게 잠그는 비밀 키 |
| **데이터베이스** | `DB_TYPE` | `sqlite`(내 PC 파일) 또는 `mariadb` / `mysql`(공용 DB 서버) 선택 |
| **데이터베이스** | `SQLITE_DB_PATH` | SQLite 선택 시 파일 위치 (기본 `database/popcorn.db`) |
| **데이터베이스** | `DB_HOST` | MariaDB/MySQL 서버 주소 |
| **데이터베이스** | `DB_PORT` | MariaDB/MySQL 포트 번호 (기본 `3306`) |
| **데이터베이스** | `DB_USER` | DB 접속 아이디 |
| **데이터베이스** | `DB_PASSWORD` | DB 접속 비밀번호 |
| **데이터베이스** | `DB_NAME` | 사용할 데이터베이스 이름 (기본 `popcorn`) |

### 3.4 서버 켜고 확인하기
1. 터미널에 아래 명령어를 입력하거나, VS Code에서 **`Ctrl + Shift + B`** 또는 **`F5`**를 누릅니다.
   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```
2. 서버가 켜지면 인터넷 브라우저(크롬, 엣지 등)를 열고 아래 주소를 입력해 보세요.
   - **실제 웹사이트 화면:** `http://127.0.0.1:8000/`
   - **API 기능 테스트창(Swagger):** `http://127.0.0.1:8000/docs`  
     *(코드를 몰라도 버튼 클릭만으로 각 기능이 잘 작동하는지 시험해 볼 수 있습니다!)*
   - **UI 검토 도구:** `http://127.0.0.1:8000/test`
3. 서버를 끌 때는 터미널 창을 한 번 클릭한 뒤 **`Ctrl + C`**를 누르세요.

---

## 4. 이 웹사이트가 움직이는 원리 (쉽게 이해하는 구조)

### 4.1 브라우저에 주소를 입력하면 서버(`main.py`)가 하는 일
손님이 주소를 입력하고 들어오면 `main.py`는 아래 순서대로 길을 안내합니다.
1. **`/api/...`로 시작하는 기능 요청인가요?** → 9개의 담당 파일(`auth.py`, `catalog.py` 등)로 연결합니다.
2. **`/`나 `/assets/무엇.html` 같은 화면 요청인가요?** → `pages.json`에서 해당 화면을 찾아 조립해서 보여줍니다.
   - **관리자 출입 검사:** `admin`으로 시작하는 관리자 화면에 들어가려고 할 때, `ALLOW_ADMIN_DEV`가 `false`(기본 보안 상태)라면 **관리자(`role == "admin"`)로 로그인했는지 먼저 검사**합니다. 관리자가 아니면 접근 오류 화면(`/assets/forbidden.html`)으로 보냅니다.
3. **아직 만들지 않은 `/api/...` 주소인가요?** → `"아직 등록되지 않은 백엔드 API입니다"`라는 안내(503)를 돌려줍니다.
4. **CSS, 자바스크립트, 이미지 파일 요청인가요?** → `static/` 폴더에서 해당 파일을 꺼내 줍니다.

### 4.2 로그인 출입증 원리 (`backend/routers/auth.py`)
- 사용자가 로그인에 성공하면 서버는 브라우저에 **`popcorn_session`이라는 출입증(쿠키)**을 발급합니다.
- 이 출입증은 **7일 동안 유지**되며, 누가 몇 번 회원인지, 일반 회원인지 관리자인지 정보가 들어 있고, 서버의 비밀 키(`SECRET_KEY`)로 도장을 찍어두어(HMAC-SHA256 서명) 남이 임의로 관리자라고 고쳐 쓸 수 없습니다.

### 4.3 화면을 보는 두 가지 방법
1. **백엔드 서버로 보기 (`main.py` 실행):** 로그인, 게시판 글쓰기, AI 추천 등 **모든 실제 기능이 동작**합니다.
2. **백엔드 없이 디자인만 빠르게 미리보기 (`build_preview.py` 실행):**
   - `templates/`나 `static/`을 고친 뒤 아래 명령을 실행하면 `preview/` 폴더에 정적 HTML 53개가 새로 만들어집니다.
   - VS Code의 `Live Server`로 `preview/index.html`을 열면 서버를 켜지 않고도 화면 모양을 확인할 수 있습니다.
   ```powershell
   .\.venv\Scripts\python.exe build_preview.py
   ```

---

## 5. 백엔드 기능(API) 전체 목록 (9개 파일 · 51개 기능)

> 💡 **테스트 꿀팁:** 서버를 켠 뒤 `http://127.0.0.1:8000/docs`에 들어가면 아래 51개 기능이 모두 버튼으로 정리되어 있습니다. 원하는 기능을 펼치고 **`Try it out` → `Execute`**를 누르면 바로 결과를 볼 수 있어요!

### 5.1 서버·외부 연결 상태 확인 (`backend/routers/health.py`)
| 방식 | 주소 | 사용자가 보거나 확인하는 내용 |
| :--- | :--- | :--- |
| `GET` | `/api/health` | 서버가 켜져 있는지, API 키가 들어있는지, DB 연결이 정상인지 확인 |
| `GET` | `/api/providers/check` | OMDb·TMDB·YouTube 같은 외부 영화 API가 실제로 잘 응답하는지 진단 |

### 5.2 회원가입·로그인 (`backend/routers/auth.py`)
| 방식 | 주소 | 사용자가 어떤 버튼을 눌렀을 때 동작하나요? |
| :--- | :--- | :--- |
| `POST` | `/api/auth/check-id` | 회원가입 시 **"아이디 중복 확인"** 버튼 클릭 |
| `POST` | `/api/auth/login` | 아이디/비밀번호 입력 후 **"로그인"** 버튼 클릭 (출입증 발급) |
| `POST` | `/api/auth/signup` | 정보 입력 후 **"회원가입"** 완료 버튼 클릭 |
| `POST` | `/api/auth/logout` | **"로그아웃"** 버튼 클릭 (출입증 회수) |
| `POST` | `/api/auth/withdraw` | **"회원 탈퇴"** 진행 시 계정 처리 |
| `GET` | `/api/auth/session` | 페이지가 열릴 때 "지금 로그인된 상태인지" 확인 |
| `POST` | `/api/auth/find-id` | **"아이디 찾기"** 버튼 클릭 |
| `POST` | `/api/auth/find-password` | **"비밀번호 찾기"** 본인 확인 버튼 클릭 |
| `POST` | `/api/auth/reset-password` | 본인 확인 후 **"새 비밀번호로 변경"** 버튼 클릭 |

### 5.3 영화·배우 검색 및 상세 정보 (`backend/routers/catalog.py`)
| 방식 | 주소 | 사용자가 어떤 화면을 볼 때 동작하나요? |
| :--- | :--- | :--- |
| `GET` | `/api/catalog/home` | 메인 화면(`index.html`)에 영화 목록 띄우기 |
| `GET` | `/api/catalog/search` | 검색창에 영화/배우 이름을 입력하거나 장르를 클릭했을 때 |
| `GET` | `/api/catalog/movie` | 영화 한 편을 클릭해 줄거리·출연진·개봉일·상영등급 등 상세 보기 |
| `GET` | `/api/catalog/artwork` | 영화 포스터·배경 사진 불러오기 |
| `GET` | `/api/catalog/person-movies` | 배우/감독 이름을 클릭해 참여 작품 목록 보기 |
| `GET` | `/api/catalog/person-profile` | 배우/감독 프로필 사진 불러오기 |
| `GET` | `/api/catalog/person-roles` | 인물의 추가 역할 목록 더 불러오기 |
| `GET` | `/api/catalog/trailers` | 영화 상세 화면에서 예고편 영상 후보 불러오기 |

### 5.4 자유게시판 (`backend/routers/board.py`)
| 방식 | 주소 | 사용자가 어떤 버튼을 눌렀을 때 동작하나요? |
| :--- | :--- | :--- |
| `GET` | `/api/board/posts` | 자유게시판 목록 화면 열기 |
| `GET` | `/api/board/posts/{post_id}` | 게시글 제목 클릭해서 내용 보기 (조회수 +1) |
| `POST` | `/api/board/posts` | **"글 등록"** 버튼 눌러 새 글 올리기 |
| `PUT` | `/api/board/posts/{post_id}` | 내 글에서 **"수정 완료"** 버튼 누르기 |
| `DELETE` | `/api/board/posts/{post_id}` | 내 글에서 **"삭제"** 버튼 누르기 |

### 5.5 마이페이지 (`backend/routers/mypage.py`)
| 방식 | 주소 | 사용자가 어떤 버튼을 눌렀을 때 동작하나요? |
| :--- | :--- | :--- |
| `GET` | `/api/mypage/profile` | 마이페이지/계정 정보 화면에서 내 정보 보기 |
| `PATCH` | `/api/mypage/profile` | 닉네임 등 내 정보 **"수정 저장"** 버튼 클릭 |
| `GET` | `/api/mypage/favorites` | **"좋아하는 영화(찜)"** 목록 보기 |
| `POST` | `/api/mypage/favorites` | 영화를 **찜 목록에 추가** |
| `DELETE` | `/api/mypage/favorites/{movie_id}` | 찜한 영화를 **목록에서 빼기** |
| `GET` | `/api/mypage/watchlist` | **"볼 영화(관심 목록)"** 보기 |
| `POST` | `/api/mypage/watchlist` | 영화를 **볼 영화 목록에 추가** |
| `DELETE` | `/api/mypage/watchlist/{movie_id}` | 볼 영화 목록에서 **해제** |
| `GET` | `/api/mypage/favorite-people` | **"좋아하는 배우/인물"** 목록 보기 |
| `POST` | `/api/mypage/favorite-people` | 배우/인물을 **관심 인물에 추가** |
| `DELETE` | `/api/mypage/favorite-people/{person_id}` | 관심 인물에서 **해제** |
| `GET` | `/api/mypage/ratings` | 내가 매긴 **영화 별점 목록** 보기 |
| `POST` | `/api/mypage/ratings` | 영화 상세 화면에서 **별점 남기기/고치기** |
| `DELETE` | `/api/mypage/ratings/{movie_id}` | 내가 남긴 **별점 삭제** |

### 5.6 고객센터 (`backend/routers/support.py`)
| 방식 | 주소 | 사용자가 어떤 화면/버튼을 눌렀을 때 동작하나요? |
| :--- | :--- | :--- |
| `GET` | `/api/support/notices` | 공지사항 목록 보기 |
| `GET` | `/api/support/faq` | 자주 묻는 질문(FAQ) 목록 보기 |
| `GET` | `/api/support/inquiries` | 내가 보낸 1:1 문의 내역과 답변 확인하기 |
| `POST` | `/api/support/inquiries` | **"1:1 문의 등록"** 버튼 클릭 |

### 5.7 관리자 전용 (`backend/routers/admin.py`)
| 방식 | 주소 | 관리자가 어떤 버튼을 눌렀을 때 동작하나요? |
| :--- | :--- | :--- |
| `GET` | `/api/admin/summary` | 관리자 대시보드 상단 요약 숫자(회원·문의·게시글 등) 보기 |
| `GET` | `/api/admin/users` | 전체 회원 목록 조회 |
| `POST` | `/api/admin/users/{user_id}/status` | 회원 경고, 이용 상태 변경 또는 권한 변경 |
| `GET` | `/api/admin/inquiries` | 회원들이 남긴 전체 1:1 문의 목록 보기 |
| `POST` | `/api/admin/inquiries/{inquiry_id}/answer` | 1:1 문의에 **관리자 답변 등록/수정** |
| `POST` | `/api/admin/notices` | 새 **공지사항 등록** |
| `DELETE` | `/api/admin/notices/{notice_id}` | 기존 **공지사항 삭제** |
| `GET` | `/api/admin/movies/{movie_id}` | 관리자 화면에서 영화 1편 정보 불러오기 |
| `POST` | `/api/admin/movies` | 영화 DB에 **새 영화 등록** |
| `PUT` | `/api/admin/movies/{movie_id}` | 기존 영화 DB 정보(상영일, 상영등급 등) **수정** |
| `DELETE` | `/api/admin/movies/{movie_id}` | 기존 영화 DB 항목 **삭제** |

### 5.8 AI 영화 추천 (`backend/routers/ai.py`)
| 방식 | 주소 | 사용자가 어떤 버튼을 눌렀을 때 동작하나요? |
| :--- | :--- | :--- |
| `POST` | `/api/ai/recommend` | AI 채팅창에 원하는 분위기/장르를 적고 전송 시 DB 평점 기반 최대 6편 추천 (로그인 상태면 대화·추천 기록 DB 저장) |
| `GET` | `/api/ai/history` | 내가 지금까지 추천받았던 영화 목록 다시 보기 |
| `GET` | `/api/ai/chats` | 내 AI 채팅 대화 내역 다시 보기 |

### 5.9 이미지 중계·업로드 (`backend/routers/images.py`)
| 방식 | 주소 | 언제 동작하나요? |
| :--- | :--- | :--- |
| `GET` | `/api/images/proxy` | TMDB, IMDb, YouTube 등 허용된 사이트의 포스터·프로필 사진만 5MB 이하로 안전하게 대신 불러오기 (24시간 캐시) |
| `POST` | `/api/images/upload` | 게시판 글쓰기나 관리자 영화 등록에서 사진을 첨부할 때 `static/uploads/` 폴더에 파일로 저장 |

---

## 6. 데이터베이스(DB) 안내 (데이터가 저장되는 창고)

### 6.1 두 가지 DB를 자유롭게 골라 쓸 수 있어요 (`backend/db.py`)
- `.env` 파일의 `DB_TYPE` 값에 따라 자동으로 연결 대상이 바뀝니다.
  - `mariadb` 또는 `mysql`: 팀 공용 MariaDB/MySQL 서버에 연결 (`utf8mb4` 설정으로 한글·이모지 깨짐 방지)
  - `sqlite` (기본값): 내 PC 안의 `database/popcorn.db` 파일에 연결
- 백엔드 코드에서는 `query_all`(여러 줄 조회), `query_one`(한 줄 조회), `execute_write`(저장·수정·삭제, 오류 나면 자동 되돌리기) 세 가지 함수를 공통으로 사용합니다.

### 6.2 창고 안에 들어있는 데이터(테이블) 목록
| 분야 | 사용하는 테이블 이름 |
| :--- | :--- |
| **회원 및 상태** | `users`, `user_status` |
| **영화·인물 정보** | `movies`, `genres`, `movie_genres`, `movie_countries`, `people`, `castings`, `kmrd_ratings` |
| **내 활동 기록** | `user_movies`, `favorite_people`, `ratings` |
| **게시판·고객센터** | `posts`, `notices`, `inquiries`, `inquiry_status` |
| **AI 추천·채팅** | `ai_chat_history`, `recommended_movies` |

### 6.3 DB를 다룰 때 꼭 지켜야 할 약속 3가지
1. **기존 데이터 절대 보존:** 이미 저장된 회원, 영화, 게시글 데이터를 임의로 지우거나(`DROP`, `TRUNCATE`, 무단 `DELETE`) 초기화하지 마세요.
2. **참고 설계도 주의:** `database/schema_example.sql`은 초기 참고용 초안이며 자동으로 실행되지 않습니다.
3. **SQL 보안 규칙:** 검색어나 입력값을 SQL 문장에 `+`로 바로 이어 붙이지 말고, 반드시 `query_one("SELECT ... WHERE id = %s", (값,))`처럼 안전한 자리 표시자(`%s` 또는 `?`)를 사용하세요.

---

## 7. 화면(HTML)과 동작(JS) 수정할 때 꼭 알아둘 것

### 7.1 전체 화면은 총 53개입니다 (`templates/pages/` 및 `pages.json`)
| 구분 | 개수 | 어떤 화면들이 있나요? |
| :--- | :---: | :--- |
| **홈** (`home`) | 2 | 메인 화면(`index.html`), 로딩 화면(`loading.html`) |
| **회원** (`auth`) | 10 | 로그인, 회원가입, 아이디/비밀번호 찾기, 회원 탈퇴, 오류 안내(`forbidden.html` 등) |
| **영화** (`movies`) | 7 | 검색창, 검색 결과, 전체 장르, 장르별 목록, 영화 상세, 기본정보, 출연/제작진 |
| **인물** (`people`) | 2 | 인물 검색 결과, 인물 참여 영화 목록 |
| **게시판** (`board`) | 6 | 자유게시판 목록, 글 상세, 내 글 상세, 새 글 쓰기, 수정, 입력 오류 |
| **마이페이지** (`mypage`) | 7 | 마이페이지 홈, 계정 정보, 찜한 영화, 볼 영화, 좋아하는 배우, 영화/배우 선택 팝업 |
| **고객센터** (`support`) | 6 | 고객지원 홈, 공지사항, FAQ, 문의 쓰기, 문의 내역, 건의사항 |
| **AI 추천** (`ai`) | 2 | AI 추천 채팅(`ai.html`), 추천 채팅 리스트(`recommendations.html`) |
| **관리자** (`admin`) | 9 | 대시보드, 회원 관리, 문의 관리/답변 팝업, 공지 관리/상세, 영화 DB 관리/추가/수정 |
| **검토 도구** (`tools`) | 2 | 전체 페이지 목록(`page-list.html`), UI 테스트 도구(`test.html`) |

### 7.2 자바스크립트(`static/js/`) 불러오는 순서
화면이 동작할 때 아래 순서대로 파일이 읽힙니다. **순서를 바꾸면 앞 파일의 기능을 찾지 못해 화면이 멈출 수 있으니 유지하세요.**
1. `kmrd-ui.js` (화면 기본 연결 도구)
2. `01-data-api.js` ~ `09-start.js` (API 통신, 공통 버튼·카드, 검색, 반응형, 팝업, 시작 초기화)
3. 기능별 담당 파일: `ai-ui.js`, `mypage-ui.js`, `board-ui.js`, `support-ui.js`, `admin-ui.js` (및 `auth-ui.js`, `review-events.js`, `test-tool.js`)

### 7.3 화면 수정 시 가장 많이 하는 실수 주의!
- ⚠️ **`preview/` 폴더의 파일을 직접 수정하지 마세요!**  
  `preview/`는 `build_preview.py`가 자동으로 만들어 내는 결과물이라 다음에 다시 실행하면 수정한 내용이 싹 사라집니다.  
  **반드시 `templates/` 또는 `static/`을 수정한 뒤** `build_preview.py`를 실행해 주세요.

---

## 8. 점검 방법 및 최근 업데이트 기록

### 8.1 파일이나 링크가 깨지지 않았는지 자동 검사하기
```powershell
.\.venv\Scripts\python.exe tests\verify_project.py
```
서버를 켠 상태에서 아래 주소를 브라우저로 열면 서버·DB·외부 API 상태를 바로 확인할 수 있습니다.
- `http://127.0.0.1:8000/api/health`
- `http://127.0.0.1:8000/api/providers/check`

### 8.2 최근까지 완료된 주요 작업 (Git 기록 요약)
- `b7d36d7` 관리자 영화 상영일·상영등급 보완, 포스터·게시판 사진 업로드(`/api/images/upload`) 및 예고편 매칭 개선
- `bcbed93` 인증·외부 API 진단 기능(`/api/providers/check`) 추가, 영화 포스터·줄거리 매칭 개선 및 검증 도구 최신화
- `ba8aeb3`, `7c2b2f4`, `745d693` 관리자 영화 DB 등록·수정·삭제 기능 및 팝업 구현
- `f2cf48c`, `2768550` AI 추천 채팅 기록 및 추천 영화 DB 저장 연동
- `209f5aa`, `5472555`, `16ac367`, `bb1d1ae` 마이페이지 관심 영화·배우 사진 표시 및 별점/관심목록 DB 저장 연동

---

## 9. 자주 막히는 상황 해결집 (Q&A)

- **Q1. 관리자 페이지(`/assets/admin.html`)에 들어갔는데 "접근 오류" 화면으로 튕겨요!**  
  👉 정상 보안 동작입니다. 관리자 권한이 있는 계정으로 로그인하거나, 내 PC에서 화면만 급히 확인해야 할 때는 `.env` 파일의 `ALLOW_ADMIN_DEV=true`로 잠시 바꾼 뒤 서버를 다시 켜세요. *(단, 실제 배포할 때는 반드시 `false`로 되돌려야 합니다!)*

- **Q2. HTML 화면 문구를 고쳤는데 `Live Server`로 열면 예전 화면 그대로 나와요!**  
  👉 `templates/`를 고친 뒤 `preview/`를 갱신하지 않아서 그렇습니다. 터미널에서 `.\.venv\Scripts\python.exe build_preview.py`를 한 번 실행한 뒤 새로고침해 보세요. (참고: `main.py` 서버 주소 `http://127.0.0.1:8000/`은 `build_preview.py` 없이도 바로 반영됩니다.)

- **Q3. 영화 포스터나 예고편이 안 나와요!**  
  👉 `.env` 파일에 `TMDB_API_KEY`, `OMDB_API_KEY`, `YOUTUBE_API_KEY`가 제대로 입력되어 있는지 확인하고, 브라우저에서 `http://127.0.0.1:8000/api/providers/check`를 열어 어느 외부 API가 막혔는지 확인해 보세요.

- **Q4. `main.py`를 실행했는데 "모듈을 찾을 수 없다(`ModuleNotFoundError`)"고 떠요!**  
  👉 기본 파이썬이 아니라 가상환경(`.venv`) 파이썬으로 실행해야 합니다. [3.2 설치 명령](#32-처음-딱-한-번만-하는-설치-powershell-복사붙여넣기)을 실행한 뒤 `.\.venv\Scripts\python.exe main.py`로 실행해 보세요.

---

## 10. 운영·보안 필수 체크리스트 & 참고 문서

### 10.1 배포·공유 전 꼭 확인하세요
- [ ] **`.env` 파일 GitHub 업로드 금지:** 비밀번호와 API 키가 유출되지 않도록 `.gitignore` 설정을 유지하세요.
- [ ] **`ALLOW_ADMIN_DEV=false` 확인:** 실서비스에 올리기 전 관리자 임시 개방 옵션이 꺼져 있는지 반드시 확인하세요.
- [ ] **`SECRET_KEY` 변경:** 기본 예시 문구 대신 남이 추측할 수 없는 긴 문자열로 바꿔서 사용하세요.
- [ ] **데이터베이스 백업:** 큰 작업 전에는 반드시 DB 데이터를 백업해 두세요.

### 10.2 함께 보면 좋은 기존 문서
- [README.md](file:///f:/Popcorn/README.md) — 프로젝트 소개 및 팀원 안내
- [BACKEND_START_GUIDE_KR.md](file:///f:/Popcorn/BACKEND_START_GUIDE_KR.md) — VS Code 클릭으로 시작하는 비전공자용 백엔드 가이드
- [docs/01_START_HERE.md](file:///f:/Popcorn/docs/01_START_HERE.md) — 화면(Jinja2)과 자바스크립트 동작 원리
- [docs/02_PAGE_GUIDE.md](file:///f:/Popcorn/docs/02_PAGE_GUIDE.md) — 페이지별 상세 안내
- [docs/03_VALIDATION.md](file:///f:/Popcorn/docs/03_VALIDATION.md) — 프로젝트 검증 절차
- [docs/API_CONTRACT.md](file:///f:/Popcorn/docs/API_CONTRACT.md) — 초기 API 약속 명세
