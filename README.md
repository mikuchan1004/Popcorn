# POPCORN v1.0.22 — Jinja2 프런트엔드 재작업판

원본: `POPCORN_v1.0.22_HTML_CSS_pages_Annotated_Full(2).zip`.
기존 CSS 및 이미지 원본은 변경하지 않았습니다. 기존 UI 구조를 유지한 상태에서 Jinja2 공통 템플릿, 기능별 공통 JS, 별도의 Live Server 미리보기를 구성했습니다.
이 패키지는 실제 DB 및 백엔드를 **팀이 직접 작성하기 위한 학습용 프런트엔드**입니다. 실서비스 배포본이 아닙니다.

## 01. 화면만 확인 (Python/DB 필요 없음)

1. ZIP 압축을 풉니다.
2. VS Code → 파일 → 폴더 열기 → `POPCORN_Jinja2_Frontend` 폴더를 엽니다.
3. VS Code 확장 메뉴에서 **Live Server (Ritwick Dey)**를 설치합니다.
4. 탐색기에서 `preview/index.html`을 우클릭 → **Open with Live Server**.
5. 브라우저의 `http://127.0.0.1:5500/index.html`을 확인합니다. 포트는 설정 및 사용 가능 여부에 따라 달라질 수 있습니다.
6. 모든 페이지를 확인하려면 `preview/test.html` 또는 `preview/page-list.html`을 같은 방식으로 엽니다. test에서 PC/모바일 선택이 가능합니다.

`preview/`는 이미 생성되어 있습니다. `templates/`의 파일은 Jinja 문법이 있으므로 Live Server에서 직접 열지 않습니다.
`.vscode/settings.json`에서 Live Server root를 `/preview`로 설정했습니다. 상대 경로도 사용하므로 확장 설정이 달라도 preview 폴더를 기준으로 열면 리소스를 찾습니다.
미리보기 영화·인물은 가상의 예시입니다. 실제 포스터/예고편/로그인/저장/추천은 연동하지 않습니다. 실제 아이디나 비밀번호를 입력하지 마세요.

## 02. 코드를 수정하고 Live Server에 반영

VS Code 터미널 (PowerShell 또는 CMD)에서 프로젝트 폴더를 기준으로 실행합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build_preview.py
```

첫 줄과 설치는 처음 한 번만 하면 됩니다. 이후에는 `templates/` 또는 `static/`을 수정할 때마다 마지막 줄을 실행합니다. VS Code Live Server의 자동 새로고침 또는 F5로 확인합니다.
가상환경 활성화 없이 실행할 수 있으므로 PowerShell 실행 정책 변경이 필요하지 않습니다.

**중요:** `preview/`는 자동 생성 결과입니다. 직접 수정하면 다음 빌드에서 덮어써집니다.

## 03. Jinja2 + Python 개발 서버

앞에서 라이브러리를 설치했다면 다음을 실행합니다.

```powershell
.\.venv\Scripts\python.exe main.py
```

브라우저에서 `http://127.0.0.1:8000/`에 접속합니다. VS Code 터미널에서 Ctrl+C로 종료합니다.
이 서버는 템플릿을 렌더링하고 정적 파일을 제공하는 최소 실행 환경입니다. 실제 API는 `/api/health` 외에는 503을 반환하며, 영화 화면의 DB 결과는 표시되지 않습니다. 관리자 페이지는 실제 서버 인증이 없어서 차단되어 있습니다. 관리자 디자인은 미리보기로 확인하세요.

## 04. 수정할 파일 선택

| 하고 싶은 일 | 수정할 원본 |
|---|---|
| 페이지 본문 수정 | `templates/pages/<기능>/<페이지>.html` |
| 공통 헤더/메뉴 | `templates/components/header-normal.html`, `header-admin.html` |
| 공통 푸터 | `templates/components/footer.html` |
| 영화·인물 API 요청/출력 | `static/js/kmrd-ui.js`의 load(), paint() |
| 로그인/회원가입 | `static/js/auth-ui.js` |
| 링크/이벤트/검색 | `static/js/06-navigation.js` |
| 프로필 | `static/js/03-profile.js` |
| 팝업/반응형 | `static/js/07-responsive.js`, `08-popup.js` |
| 실제 서버 개발 | `main.py` 및 팀이 작성할 라우터 |
| 예시 영화/인물 | `preview_support/preview-data.js` (검토용만) |
| CSS | `static/style.css` — 이번 작업에서는 원본 보호 대상 |

## 05. 읽는 순서

- `docs/01_START_HERE.md`: Jinja2와 백엔드 흐름 학습
- `docs/02_PAGE_GUIDE.md`: 전체 53개 페이지별 담당 파일, 원본의 연결 안내와 후속 구현
- `docs/API_CONTRACT.md`: 원본 JS에서 확인한 API 규격 및 팀 구현 예시
- `docs/03_VALIDATION.md`: 검증 결과와 한계
- `docs/original/`: 원본에 포함되었던 5개 가이드. 경로/버전 설명 일부는 재작업 전 기준이므로 위 새 가이드를 우선합니다.

## 06. 협업 원칙

템플릿/JS 변경은 팀 브랜치에서 진행하고 preview는 다시 생성하세요. CSS, 클래스명, 기존 data-* 선택자를 변경하지 않습니다. 실제 API 키/DB 비밀번호는 서버 환경변수에만 저장하세요. Jinja2 자동 이스케이프를 유지하고 실제 DB/API 구현 시 인증·권한·CSRF·SQL 바인딩을 별도로 검증하세요.
