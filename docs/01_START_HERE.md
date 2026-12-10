# 01. 개발 흐름을 이해하면서 시작하기

## STEP 01 — 파일 역할부터 구분

`templates`는 화면을 만들 원본, `static`은 CSS/JS/이미지, `preview`는 브라우저 확인용 결과, `main.py`는 HTTP 요청을 받는 Python 서버입니다.

```
POPCORN_Jinja2_Frontend/
├── templates/
│   ├── base.html             # 공통 구조
│   ├── components/           # head, header, footer, scripts
│   ├── pages/                # 홈, 인증, 영화, 인물, 게시판 등
│   └── tools/                # 검토 페이지
├── static/
│   ├── style.css             # 원본과 완전히 동일
│   ├── genres/               # 원본 이미지 30개
│   └── js/                   # 기능별 코드
├── preview_support/          # 검토 전용 API 예시
├── preview/                  # 자동 생성된 HTML 53개 + 리소스
├── render_pages.py           # Jinja2 공통 렌더러
├── build_preview.py          # 정적 HTML 생성
└── main.py                   # 개발 서버
```

## STEP 02 — Jinja2 문법

`{% extends 'base.html' %}`: base.html을 기본 틀로 사용합니다. 페이지마다 똑같이 header/footer를 적을 필요가 없습니다.
`{% block content %}` / `{% endblock %}`: 부모 템플릿에서 지정된 위치에 자식 페이지 본문을 끼웁니다.
`{% include 'components/footer.html' %}`: 공통 파일의 내용을 해당 위치에 붙입니다.
`{{ page_title }}`: Python이 전달한 값을 화면에 출력합니다.
`{% if ... %}` / `{% else %}`: 조건에 따라 필요한 HTML만 출력합니다. 헤더의 관리자 분기 및 메뉴 강조에 사용했습니다.
`{% for script in common_scripts %}`: 목록의 항목을 한 번씩 반복합니다. 공통 JS 로드 순서에 사용했습니다.
`{# 주석 #}`: Jinja2 처리 전에만 보이는 개발자용 주석입니다. HTML 응답에는 포함되지 않습니다.

### 브라우저에서 일어나는 순서

Python이 Jinja2를 읽어 완성 HTML을 만듭니다 → 브라우저가 HTML과 CSS를 읽습니다 → JS가 이벤트를 연결합니다 → 필요하면 API를 요청합니다 → JSON이 도착하면 JS가 영화 데이터를 화면에 표시합니다.

현재 영화 화면은 기존 JS 동작을 보존하기 위해 초기 HTML과 API 기반 렌더링을 함께 사용합니다. 영화 화면의 본문 전체를 Jinja 반복문으로 바꾸지는 않았습니다. 실제 서버 데이터가 준비된 이후 한 화면씩 전환하는 것이 안전합니다.

## STEP 03 — 실제 백엔드 작업 예시 (자유게시판)

목표: 게시글을 DB에서 조회해서 화면의 표에 표시합니다. 실제 DB 쿼리는 작성하지 않은 상태입니다.

1. `templates/pages/board/board.html`에서 `<tbody>` 검색. 기존 `data-review-only` 예시 행은 검토용입니다.
2. 팀 백엔드에서 게시글의 ID, 제목, 작성자, 날짜, 조회수를 조회합니다. 실제 테이블명/컬럼은 팀 DB에서 확인합니다.
3. `main.py`의 일반 페이지 route보다 구체적인 `/assets/board.html` route를 먼저 등록하거나 기존 route에서 게시판 처리를 분리합니다.
4. `render_page('board.html', posts=posts)`로 전달합니다.
5. 기존 `tbody`에 다음처럼 실제 데이터를 반복 출력합니다. 아래는 학습 예시이며 원본 UI에 임의 삽입하지 않았습니다.

```jinja2
{% if posts is defined %}
    {% for post in posts %}
        <tr>
            <td>{{ post.id }}</td>
            <td><a class="" href="{{ asset_base }}post-detail.html?id={{ post.id }}">{{ post.title }}</a></td>
            <td>{{ post.author }}</td>
            <td>{{ post.created_at }}</td>
            <td>{{ post.views }}</td>
        </tr>
    {% else %}
        <tr><td colspan="5">등록된 게시글이 없습니다.</td></tr>
    {% endfor %}
{% endif %}
```

기존 CSS class와 표의 열 개수를 유지합니다. `post.id`처럼 점으로 접근하는 이름은 Python이 전달한 dict 키와 맞아야 합니다. 사용자 작성 제목은 자동 이스케이프가 적용되므로 `|safe`를 붙이지 않습니다. 실제 데이터에는 `data-review-only`를 붙이지 않습니다.

### Jinja2 방식과 JavaScript 방식의 차이

- Jinja2: 요청 시 서버에서 HTML을 완성. 게시글 목록/상세처럼 페이지 진입 시 조회하는 기능에 적합합니다.
- JS fetch: 화면을 떠나지 않고 API로 JSON을 요청. 검색, 장르 필터, 관심목록, 동적 이미지에 적합합니다.
- 두 방법 모두 사용 가능합니다. 같은 영역을 둘 다 그리도록 구현하면 화면이 덮어써질 수 있습니다. 담당을 하나로 정합니다.

## STEP 04 — 공통 JavaScript 읽기

| 순서 | 파일 | 역할 |
|---|---|---|
| 먼저 | kmrd-ui.js | 검토/로딩 도구 선언, KMRD 화면 연결 함수 선언 |
| 01 | 01-data-api.js | 예시 데이터, API 요청, 포스터·인물 캐시 |
| 02 | 02-ui-components.js | 메뉴, 카드, 폼, 표, 공통 HTML 조각 |
| 03 | 03-profile.js | 사용자 프로필과 localStorage |
| 04 | 04-movie-person.js | 기존 영화 상세/인물/참여작 렌더러 |
| 05 | 05-legacy-pages.js | 기존 예시용 화면 함수. 실제 템플릿이 우선인 화면도 있음 |
| 06 | 06-navigation.js | 현재 페이지 파악, 링크 이동, 공통 클릭·검색 이벤트 |
| 07 | 07-responsive.js | PC/모바일 화면 동작 |
| 08 | 08-popup.js | 팝업 스크롤/포커스 제어 |
| 09 | 09-start.js | installKMRD 및 화면 초기화 |
| defer | auth-ui.js | DOM 생성 후 회원 관련 이벤트 |
| 검토 전용 | review-events.js | 가짜 UI 이벤트, 저장 기능 아님 |

공통 코드의 실행 순서를 변경하면 전역 변수나 함수가 초기화되지 않을 수 있습니다. 현재는 기존 기능 호환을 위해 ES module로 강제 변환하지 않았습니다. 기존 긴 JS 함수 중 일부는 그대로 유지했습니다.

## STEP 05 — 직접 작성할 때 확인할 것

- 주소(URL)와 메서드(GET/POST/PATCH/DELETE)를 먼저 정합니다.
- 요청에 필요한 값과 반환할 JSON/HTML을 정합니다.
- 서버는 로그인 세션, 관리자/작성자 권한을 검사합니다.
- SQL 값은 문자열 연결 대신 파라미터 바인딩을 사용합니다.
- 프런트엔드에서는 실패 응답을 처리하고, 실제 성공을 확인하기 전에 저장 성공을 표시하지 않습니다.
- 예시 데이터에 실제 사용자 비밀번호·API 키·DB 정보를 넣지 않습니다.

`data-backend-owned`는 일부 기존 JS 동작을 건너뛰게 하는 선택자입니다. 영화 `main`에 넣으면 기존 카탈로그 렌더러가 정지할 수 있으므로 팀이 해당 영역을 직접 렌더링할 때만 사용합니다. 권한 검사를 대신하는 속성이 아닙니다.
