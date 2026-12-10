# POPCORN 백엔드 시작 가이드 (VS Code 전용 · 비전공자용)

배치파일(`.bat`) 없이 **VS Code 안에서 바로 설치·실행·디버깅·테스트**할 수 있도록 `.vscode/` 설정까지 모두 맞춰 둔 버전입니다.
기존 프론트엔드(`templates/`, `static/`, `preview/`, `docs/`)는 단 한 줄도 건드리지 않고 그대로 보존되어 있습니다.

---

## 1단계. VS Code에서 폴더 열기 & 추천 확장 설치

1. 압축을 푼 뒤 VS Code를 열고 **`파일(File)` → `폴더 열기(Open Folder)`**로 **`POPCORN_Backend_VSCode`** 폴더를 엽니다.
2. 오른쪽 아래에 **"이 작업 영역에 권장되는 확장을 설치하시겠습니까?"** 알림이 뜨면 **`설치`**를 누릅니다.
   - `Python` (파이썬 실행·디버깅용)
   - `Live Server` (정적 미리보기 확인용)

---

## 2단계. 처음 딱 한 번만 라이브러리 설치하기

VS Code 안에서 아래 두 방법 중 편한 것을 골라 실행하세요.

### 방법 A: VS Code 작업 메뉴로 클릭 실행 (추천)
1. 키보드에서 **`Ctrl + Shift + P`**를 누릅니다.
2. **`Tasks: Run Task`** (또는 한글판 **`작업: 작업 실행`**)을 입력하고 엔터를 누릅니다.
3. **`1. 최초 설치 (.venv 생성 및 라이브러리 설치)`**를 클릭합니다.

### 방법 B: VS Code 터미널에 직접 입력
VS Code 상단 메뉴 **`터미널` → `새 터미널`** (단축키 ``Ctrl + ` ``)을 열고 아래 3줄을 복사해 붙여넣으세요.

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

> (선택) `.env.example` 파일을 복사해 이름을 **`.env`**로 바꾸고 DB 정보나 API 키를 적어두세요.

---

## 3단계. 백엔드 서버 켜고 API 테스트하기

VS Code에서 아래 중 아무 방법이나 쓰면 서버가 켜집니다!

- **방법 1 (단축키):** **`Ctrl + Shift + B`**를 누르면 바로 백엔드 서버가 실행됩니다.
- **방법 2 (디버깅 실행):** 키보드 **`F5`**를 누르면 중단점(Breakpoint)을 찍으며 디버깅 모드로 서버가 실행됩니다.
- **방법 3 (터미널):** `.\.venv\Scripts\python.exe main.py` 입력 후 엔터.

서버가 켜지면 브라우저에서 아래 두 주소를 열어보세요.
- **웹사이트 화면:** `http://127.0.0.1:8000/`
- **API 테스트창(Swagger):** `http://127.0.0.1:8000/docs`
  - 프론트엔드 코드를 건드리지 않고도 버튼 클릭(`Try it out` → `Execute`)만으로 내가 고친 백엔드 API를 바로 테스트할 수 있습니다.
  - 파이썬 파일을 수정하고 저장(`Ctrl + S`)하면 서버가 자동으로 재시작됩니다.
  - 서버를 끌 때는 터미널 창을 클릭하고 **`Ctrl + C`**를 누르세요.

---

## 4단계. 어디를 수정하면 되나요? (파일 안내표)

기능별로 파일이 나눠져 있어서 본인이 맡은 파일 **딱 하나만** 열어서 수정하시면 됩니다.

| 하고 싶은 작업 | 열어야 할 파일 |
| :--- | :--- |
| 서버 포트, DB 주소, 관리자 임시 열기 등 설정 | `backend/config.py` 또는 `.env` |
| 데이터베이스(SQLite/MySQL) 연결 함수 | `backend/db.py` |
| 로그인, 회원가입, 아이디 중복확인, 탈퇴 | `backend/routers/auth.py` |
| 영화 목록, 검색, 영화 상세, 인물 필모그래피 | `backend/routers/catalog.py` |
| 자유게시판 글 목록, 상세, 작성, 수정, 삭제 | `backend/routers/board.py` |
| 마이페이지 (내 정보, 찜, 볼 영화, 관심 인물) | `backend/routers/mypage.py` |
| 고객센터 (공지사항, FAQ, 1:1 문의) | `backend/routers/support.py` |
| 관리자 기능 (대시보드, 회원/문의 관리) | `backend/routers/admin.py` |
| AI 영화 추천 | `backend/routers/ai.py` |
| 서버 상태 확인 (`/api/health`) | `backend/routers/health.py` |
| 참고용 DB 테이블 구조(SQL) | `database/schema_example.sql` |

---

## 5단계. 그 외 VS Code 작업 목록 (`Ctrl + Shift + P` → `Tasks: Run Task`)

- **`3. 정적 미리보기(preview/) 갱신`**: `templates/`나 `static/`을 수정한 뒤 Live Server용 미리보기를 갱신할 때 실행합니다.
- **`4. 프로젝트 무결성 검증 (verify_project.py)`**: 파일 링크나 원본 CSS가 깨지지 않았는지 자동 검사할 때 실행합니다.

---

## 6단계. 꼭 지켜야 할 안전 규칙 4가지

1. **원본 프론트엔드 보호:** 화면을 수정할 때는 `preview/`가 아니라 `templates/` 또는 `static/`을 수정한 뒤 미리보기 갱신 작업을 실행하세요.
2. **비밀번호·API 키 보호:** `.env` 파일에만 적고, 코드에 직접 적거나 GitHub에 올리지 마세요.
3. **기존 DB 데이터 보호:** 테이블을 만들 때는 항상 `CREATE TABLE IF NOT EXISTS`를 사용하고, `DROP`이나 `DELETE`는 신중하게 실행하세요.
4. **SQL 보안:** SQL 문장에 변수를 `+`나 `f"..."`로 직접 이어 붙이지 말고, `query_all("SELECT ... WHERE id = ?", (post_id,))`처럼 물음표(`?`) 바인딩을 사용하세요.
