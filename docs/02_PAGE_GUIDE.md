# 02. 전체 페이지별 백엔드 연결 학습 가이드

아래 역할·원본 수정 위치·DB 관련 메모는 첨부 ZIP의 HTML 상단 주석을 옮긴 것입니다. 테이블명은 원본 코드 작성자의 안내이며 실제 DB에서 검증된 스키마가 아닙니다. 작업 제안은 현재 재구성에 따른 권장 순서입니다.

공통: `templates/pages/`만 수정하고 `preview/`는 생성 결과로 사용합니다. UI 클래스와 CSS는 유지합니다.

## home

### index.html — 메인 홈페이지
- 원본 수정 파일: `templates/pages/home/index.html`
- 화면 역할: 인기 영화 TOP10, 장르 목록, 대표 영화
- 수정 위치: kmrd-ui.js의 installKMRD() 내부 paint() 및 card(), genreCards(); routers/home.py의 /api/catalog/home
- DB/백엔드: movies, movie_genres, genres, kmrd_ratings. 기존 조회 API 재사용.
- 후속 실습: 기존 load/paint 호출을 확인 → 조회 API 설계 → 실제 DB 데이터 전달 → 메인/로딩 동작 테스트

### loading.html — 메인 로딩
- 원본 수정 파일: `templates/pages/home/loading.html`
- 화면 역할: 메인 데이터 조회 중 표시하는 초기 화면
- 수정 위치: kmrd-ui.js의 popcornLoading, installKMRD()의 load(); style.css의 로딩 스타일
- DB/백엔드: 기존 조회 API 재사용. 로딩 종료는 성공·실패 모두 처리.
- 후속 실습: 기존 load/paint 호출을 확인 → 조회 API 설계 → 실제 DB 데이터 전달 → 메인/로딩 동작 테스트

## auth

### find-id.html — 아이디 찾기
- 원본 수정 파일: `templates/pages/auth/find-id.html`
- 화면 역할: 이름·이메일 입력과 계정 찾기 요청
- 수정 위치: data-form=find-id는 기존 검토 이벤트; 실제 조회는 팀 JS/라우터 추가
- DB/백엔드: users. 본인 확인과 계정 정보 노출 정책을 팀에서 확정.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### find-password.html — 비밀번호 찾기
- 원본 수정 파일: `templates/pages/auth/find-password.html`
- 화면 역할: 이름·이메일·아이디 입력 및 재설정 요청
- 수정 위치: data-form=find-password는 기존 검토 이벤트; 팀 인증 연동 필요
- DB/백엔드: users. 재설정 토큰·만료·본인 확인 정책은 팀 확정.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### forbidden.html — 관리자 접근 오류
- 원본 수정 파일: `templates/pages/auth/forbidden.html`
- 화면 역할: 403 권한 오류와 메인 이동
- 수정 위치: main의 오류 안내와 링크; 실제 권한 판단은 서버
- DB/백엔드: 권한 차단 자체를 HTML에서 해제하지 말 것.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### id-error.html — 아이디 찾기 오류 시안
- 원본 수정 파일: `templates/pages/auth/id-error.html`
- 화면 역할: 아이디 찾기 실패 팝업
- 수정 위치: 기존 오류 시안. 실제 결과 알림은 find-id.html의 팀 연동 코드
- DB/백엔드: users. 실제 본인 확인 결과 사용.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### login-error.html — 로그인 오류 시안
- 원본 수정 파일: `templates/pages/auth/login-error.html`
- 화면 역할: 로그인 오류 경고 팝업 디자인
- 수정 위치: 실제 login.html의 오류 처리는 auth-ui.js; 이 페이지는 기존 오류 화면 시안
- DB/백엔드: 실제 인증 결과는 서버에서 확인. 예시 오류 화면을 성공 처리로 사용 금지.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### login.html — 로그인
- 원본 수정 파일: `templates/pages/auth/login.html`
- 화면 역할: 아이디·비밀번호 입력, 오류 팝업, 계정 찾기
- 수정 위치: auth-ui.js의 data-auth-form=login 처리; AUTH_INTEGRATION.md
- DB/백엔드: users, user_status. 실제 인증·세션 구현은 팀 담당. 비밀번호 평문 저장 금지.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### password-error.html — 비밀번호 찾기 오류 시안
- 원본 수정 파일: `templates/pages/auth/password-error.html`
- 화면 역할: 계정 복구 실패 안내 팝업
- 수정 위치: 기존 오류 시안. 실제 오류는 팀 계정 복구 API와 연결
- DB/백엔드: users. 기존 비밀번호 반환 금지.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### signup.html — 회원가입
- 원본 수정 파일: `templates/pages/auth/signup.html`
- 화면 역할: 회원 정보 입력, 중복확인, 비밀번호 조건, 영화·배우 선택, 약관
- 수정 위치: auth-ui.js의 data-auth-form=signup 및 data-auth-pick 처리; AUTH_INTEGRATION.md
- DB/백엔드: users, user_movies, favorite_people. 회원 등록·중복확인은 팀 DB 연동 필요.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### withdraw-confirm.html — 회원탈퇴 본인 확인
- 원본 수정 파일: `templates/pages/auth/withdraw-confirm.html`
- 화면 역할: 아이디·비밀번호 입력, 최종 확인 팝업
- 수정 위치: auth-ui.js의 data-auth-form=withdraw-confirm 처리; AUTH_INTEGRATION.md
- DB/백엔드: users, user_status. 실제 탈퇴 및 세션 폐기는 팀 인증 구현.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

### withdraw.html — 회원탈퇴 안내
- 원본 수정 파일: `templates/pages/auth/withdraw.html`
- 화면 역할: 탈퇴 의사 확인 및 본인 확인 페이지 이동
- 수정 위치: 본문의 탈퇴·취소 링크; 최종 확인은 withdraw-confirm.html과 auth-ui.js
- DB/백엔드: users, user_status. 실제 삭제·보존 정책은 팀 확정.
- 후속 실습: form의 name/data-auth 속성 확인 → 서버 요청값과 검증 규칙 정리 → 세션/권한/오류 테스트

## movies

### credits.html — 출연·제작진 더보기
- 원본 수정 파일: `templates/pages/movies/credits.html`
- 화면 역할: 출연진·제작진 목록과 인물 이동
- 수정 위치: kmrd-ui.js의 paint() 중 credits 분기; routers/movies.py, people.py
- DB/백엔드: castings, people. KMRD 연결 인물만 표시.
- 후속 실습: URL 검색조건과 영화 ID 확인 → 해당 catalog GET 응답 구현 → 기존 paint 분기 확인 → 오류/빈 결과 검증

### detail.html — 영화 상세
- 원본 수정 파일: `templates/pages/movies/detail.html`
- 화면 역할: 포스터, 줄거리, 예고편, 출연진, 평점
- 수정 위치: kmrd-ui.js의 paint(), overviewMarkup(), updateOverviewButtons(), openTrailer(); routers/movies.py, trailers.py
- DB/백엔드: movies, castings, people, kmrd_ratings. 개인 평점·관심목록 저장은 팀 구현.
- 후속 실습: URL 검색조건과 영화 ID 확인 → 해당 catalog GET 응답 구현 → 기존 paint 분기 확인 → 오류/빈 결과 검증

### genre.html — 장르별 영화
- 원본 수정 파일: `templates/pages/movies/genre.html`
- 화면 역할: 최대 3개 장르 필터와 결과 목록
- 수정 위치: kmrd-ui.js의 readGenreState(), recordGenreState(), paint(), paging(); routers/search.py
- DB/백엔드: movie_genres, genres, movies. URL 필터 상태와 뒤로가기 유지.
- 후속 실습: URL 검색조건과 영화 ID 확인 → 해당 catalog GET 응답 구현 → 기존 paint 분기 확인 → 오류/빈 결과 검증

### genres.html — 전체 장르
- 원본 수정 파일: `templates/pages/movies/genres.html`
- 화면 역할: 26개 장르 카드 및 장르 이미지
- 수정 위치: kmrd-ui.js의 genreCards(), paint(); style.css의 장르 카드
- DB/백엔드: genres, movie_genres. 기존 장르 자산 유지.
- 후속 실습: URL 검색조건과 영화 ID 확인 → 해당 catalog GET 응답 구현 → 기존 paint 분기 확인 → 오류/빈 결과 검증

### movie-info.html — 영화 기본정보
- 원본 수정 파일: `templates/pages/movies/movie-info.html`
- 화면 역할: 영화 장르·국가·개봉년도·관람등급
- 수정 위치: kmrd-ui.js의 paint() 중 movie-info 분기 및 facts; routers/movies.py
- DB/백엔드: movies, movie_genres, movie_countries. 누락 데이터는 임의 생성 금지.
- 후속 실습: URL 검색조건과 영화 ID 확인 → 해당 catalog GET 응답 구현 → 기존 paint 분기 확인 → 오류/빈 결과 검증

### results.html — 영화 검색 결과
- 원본 수정 파일: `templates/pages/movies/results.html`
- 화면 역할: 검색어별 영화 카드와 페이지 이동
- 수정 위치: kmrd-ui.js의 paint(), card(), paging(), load(); routers/search.py의 /api/catalog/search
- DB/백엔드: movies. URL q와 페이지 번호 유지.
- 후속 실습: URL 검색조건과 영화 ID 확인 → 해당 catalog GET 응답 구현 → 기존 paint 분기 확인 → 오류/빈 결과 검증

### search.html — 검색 홈
- 원본 수정 파일: `templates/pages/movies/search.html`
- 화면 역할: 영화·인물 검색 입력과 탐색
- 수정 위치: kmrd-ui.js의 paint(), load(); 공통 data-form=search
- DB/백엔드: movies, people. 기존 검색 API 재사용.
- 후속 실습: URL 검색조건과 영화 ID 확인 → 해당 catalog GET 응답 구현 → 기존 paint 분기 확인 → 오류/빈 결과 검증

## people

### person-films.html — 인물 참여 영화
- 원본 수정 파일: `templates/pages/people/person-films.html`
- 화면 역할: 인물 정보, 역할별 참여 영화, 중앙 로딩 팝업
- 수정 위치: kmrd-ui.js의 paint(), verifyRoles(), load(), popcornLoading; routers/people.py
- DB/백엔드: people, castings, movies. 참여작은 KMRD 연결만, 외부 API는 역할 보조.
- 후속 실습: 인물 ID와 참여작 관계 확인 → 인물 조회 API 구현 → 역할/정렬/빈 목록 검증

### person-results.html — 인물 검색 결과
- 원본 수정 파일: `templates/pages/people/person-results.html`
- 화면 역할: 검색어별 인물 카드
- 수정 위치: kmrd-ui.js의 paint(), catalogPerson(), load(); routers/search.py
- DB/백엔드: people, castings. 실제 KMRD 인물 ID 유지.
- 후속 실습: 인물 ID와 참여작 관계 확인 → 인물 조회 API 구현 → 역할/정렬/빈 목록 검증

## board

### board.html — 자유게시판 목록
- 원본 수정 파일: `templates/pages/board/board.html`
- 화면 역할: 게시글 목록, 글쓰기, 검색, 페이지네이션
- 수정 위치: main의 table > tbody, 검색 form[data-form=demo]; 신규 게시판 라우터/JS는 팀 구현
- DB/백엔드: posts, users. 게시글 번호로 상세 이동; 실제 조회 행에 data-review-only 금지.
- 후속 실습: 표 또는 폼의 id/name 확인 → 게시글 조회/등록/수정/삭제 API 또는 Jinja route 구현 → 작성자 권한 및 오류 검증

### post-detail.html — 게시글 상세
- 원본 수정 파일: `templates/pages/board/post-detail.html`
- 화면 역할: 제목, 작성자·작성일·조회수, 내용
- 수정 위치: main 내부 form[data-form=post] 및 본문 panel; 조회 API로 실제 데이터 출력
- DB/백엔드: posts, users. 공지 상세와 공유 시 유형 및 ID 구분.
- 후속 실습: 표 또는 폼의 id/name 확인 → 게시글 조회/등록/수정/삭제 API 또는 Jinja route 구현 → 작성자 권한 및 오류 검증

### post-edit.html — 게시글 수정
- 원본 수정 파일: `templates/pages/board/post-edit.html`
- 화면 역할: 기존 제목·내용·첨부 조회 및 수정
- 수정 위치: form[data-form=post], 수정 버튼; URL 게시글 ID와 조회·수정 API 연결
- DB/백엔드: posts. 작성자 권한 확인, 기존 첨부 유지/교체 정책 필요.
- 후속 실습: 표 또는 폼의 id/name 확인 → 게시글 조회/등록/수정/삭제 API 또는 Jinja route 구현 → 작성자 권한 및 오류 검증

### post-error.html — 게시글 입력 오류 시안
- 원본 수정 파일: `templates/pages/board/post-error.html`
- 화면 역할: 필수 입력값 경고 팝업
- 수정 위치: overlay/modal의 경고 디자인; 실제 입력 검사는 post-new/edit 팀 JS 및 서버
- DB/백엔드: posts. 입력값 유지와 오류 응답 처리 필요.
- 후속 실습: 표 또는 폼의 id/name 확인 → 게시글 조회/등록/수정/삭제 API 또는 Jinja route 구현 → 작성자 권한 및 오류 검증

### post-new.html — 게시글 작성
- 원본 수정 파일: `templates/pages/board/post-new.html`
- 화면 역할: 제목·내용·이미지 첨부, 등록 버튼
- 수정 위치: form[data-form=post]의 입력과 제출; 신규 게시판 API 연결
- DB/백엔드: posts. 회원 ID는 세션에서 얻고 첨부 저장·검증은 팀 구현.
- 후속 실습: 표 또는 폼의 id/name 확인 → 게시글 조회/등록/수정/삭제 API 또는 Jinja route 구현 → 작성자 권한 및 오류 검증

### post-own.html — 내 글 상세
- 원본 수정 파일: `templates/pages/board/post-own.html`
- 화면 역할: 게시글 상세와 수정·삭제 버튼
- 수정 위치: main 내부 제목·본문과 삭제 data-action=demo, 수정 링크
- DB/백엔드: posts, users. 작성자 본인 또는 승인 권한 확인 후 삭제.
- 후속 실습: 표 또는 폼의 id/name 확인 → 게시글 조회/등록/수정/삭제 API 또는 Jinja route 구현 → 작성자 권한 및 오류 검증

## support

### faq.html — 자주 묻는 질문
- 원본 수정 파일: `templates/pages/support/faq.html`
- 화면 역할: FAQ 문답과 돌아가기
- 수정 위치: main의 section.panel 문답; 운영 안내에 맞춰 내용 수정
- DB/백엔드: 정적 문답은 DB 불필요. 동적 FAQ 운영은 팀 협의.
- 후속 실습: 목록과 입력 폼 확인 → 공지/문의 데이터 조회·등록·답변 처리 → 권한/상태/빈 목록 검증

### inquiry-list.html — 문의 내역
- 원본 수정 파일: `templates/pages/support/inquiry-list.html`
- 화면 역할: 본인 문의 제목·일자·답변 상태 목록
- 수정 위치: main의 tbody, pagination; 실제 회원별 문의 조회 API 연결
- DB/백엔드: inquiries, inquiry_status. 본인 데이터만 조회.
- 후속 실습: 목록과 입력 폼 확인 → 공지/문의 데이터 조회·등록·답변 처리 → 권한/상태/빈 목록 검증

### inquiry.html — 문의 작성
- 원본 수정 파일: `templates/pages/support/inquiry.html`
- 화면 역할: 문의 유형·제목·내용 입력
- 수정 위치: form[data-form=post]의 입력 및 제출; 실제 문의 API 연결
- DB/백엔드: inquiries, inquiry_status. 작성자와 상태는 서버에서 설정.
- 후속 실습: 목록과 입력 폼 확인 → 공지/문의 데이터 조회·등록·답변 처리 → 권한/상태/빈 목록 검증

### notices.html — 공지사항 목록
- 원본 수정 파일: `templates/pages/support/notices.html`
- 화면 역할: 공지 목록, 작성 및 상세 이동
- 수정 위치: main의 table > tbody, 글쓰기 링크; 신규 공지 라우터/JS 팀 구현
- DB/백엔드: notices, users. 쓰기 권한 서버에서 확인, 게시판과 공지 ID 구분.
- 후속 실습: 목록과 입력 폼 확인 → 공지/문의 데이터 조회·등록·답변 처리 → 권한/상태/빈 목록 검증

### suggestion.html — 건의사항 보내기
- 원본 수정 파일: `templates/pages/support/suggestion.html`
- 화면 역할: 건의 유형·제목·내용 입력
- 수정 위치: form[data-form=post]; 문의 API 재사용 여부 팀 확정
- DB/백엔드: inquiries, inquiry_status. 건의 분류 저장.
- 후속 실습: 목록과 입력 폼 확인 → 공지/문의 데이터 조회·등록·답변 처리 → 권한/상태/빈 목록 검증

### support.html — 고객지원
- 원본 수정 파일: `templates/pages/support/support.html`
- 화면 역할: FAQ, 문의 작성, 문의 내역 이동
- 수정 위치: main의 링크 카드; 메뉴 문구와 링크 수정
- DB/백엔드: 현재 메뉴는 정적 UI. 문의 데이터는 문의 페이지에서 연동.
- 후속 실습: 목록과 입력 폼 확인 → 공지/문의 데이터 조회·등록·답변 처리 → 권한/상태/빈 목록 검증

## mypage

### account.html — 계정 정보
- 원본 수정 파일: `templates/pages/mypage/account.html`
- 화면 역할: 프로필 이미지, 회원 정보, 비밀번호 변경
- 수정 위치: form[data-form=demo], 프로필 UI; 실제 회원 수정 API 연결 필요
- DB/백엔드: users. 비밀번호 변경은 본인 확인 및 서버 검증 필요.
- 후속 실습: 세션에서 회원 ID 확인 → 해당 회원의 자료만 조회/저장 → 기존 localStorage/예시 동작을 실제 처리로 대체

### add-movie.html — 영화 선택 팝업
- 원본 수정 파일: `templates/pages/mypage/add-movie.html`
- 화면 역할: 마이페이지용 영화 검색·추가 팝업
- 수정 위치: overlay/modal 내부 검색·카드·추가 버튼; 회원가입 팝업은 signup.html의 auth-ui.js
- DB/백엔드: user_movies, movies. 기존 검토용 추가 버튼은 실제 DB 저장이 아님.
- 후속 실습: 세션에서 회원 ID 확인 → 해당 회원의 자료만 조회/저장 → 기존 localStorage/예시 동작을 실제 처리로 대체

### add-person.html — 배우 선택 팝업
- 원본 수정 파일: `templates/pages/mypage/add-person.html`
- 화면 역할: 마이페이지용 인물 검색·추가 팝업
- 수정 위치: overlay/modal 내부 검색·카드·추가 버튼; 회원가입 팝업은 auth-ui.js
- DB/백엔드: favorite_people, people. 인물 ID로 중복 검사.
- 후속 실습: 세션에서 회원 ID 확인 → 해당 회원의 자료만 조회/저장 → 기존 localStorage/예시 동작을 실제 처리로 대체

### favorite-people.html — 좋아하는 배우
- 원본 수정 파일: `templates/pages/mypage/favorite-people.html`
- 화면 역할: 관심 인물 카드·추가·삭제
- 수정 위치: 본문 카드 영역과 add-person.html; 기존 프로필 표시와 실제 회원 저장 구분
- DB/백엔드: favorite_people, people. 기존 브라우저 저장 기능은 DB가 아님.
- 후속 실습: 세션에서 회원 ID 확인 → 해당 회원의 자료만 조회/저장 → 기존 localStorage/예시 동작을 실제 처리로 대체

### favorites.html — 좋아하는 영화
- 원본 수정 파일: `templates/pages/mypage/favorites.html`
- 화면 역할: 좋아하는 영화 카드·추가·삭제
- 수정 위치: 본문 카드 영역 및 add-movie.html; 실제 저장 API는 팀 구현
- DB/백엔드: user_movies.is_favorite, movies. 회원별 영화 ID로 저장.
- 후속 실습: 세션에서 회원 ID 확인 → 해당 회원의 자료만 조회/저장 → 기존 localStorage/예시 동작을 실제 처리로 대체

### mypage.html — 마이페이지
- 원본 수정 파일: `templates/pages/mypage/mypage.html`
- 화면 역할: 회원 정보, 프로필, 추천·관심목록 메뉴
- 수정 위치: 계정 메뉴 및 본문 HTML; 실제 사용자 조회 JS/라우터는 팀 구현
- DB/백엔드: users, user_movies, favorite_people, recommended_movies. 서버에서 본인 확인.
- 후속 실습: 세션에서 회원 ID 확인 → 해당 회원의 자료만 조회/저장 → 기존 localStorage/예시 동작을 실제 처리로 대체

### watchlist.html — 관심가는 영화
- 원본 수정 파일: `templates/pages/mypage/watchlist.html`
- 화면 역할: 관심 영화 카드와 삭제
- 수정 위치: 본문 카드 영역; 실제 목록 조회 및 삭제 API 연결 필요
- DB/백엔드: user_movies.is_watchlist, movies. 좋아하는 영화와 상태 구분.
- 후속 실습: 세션에서 회원 ID 확인 → 해당 회원의 자료만 조회/저장 → 기존 localStorage/예시 동작을 실제 처리로 대체

## admin

### admin-answer.html — 문의 답변 팝업
- 원본 수정 파일: `templates/pages/admin/admin-answer.html`
- 화면 역할: 문의 원문, 답변 입력, 답변 전달·삭제
- 수정 위치: overlay/modal의 form[data-form=demo]; 문의 ID와 상태 갱신 API 연결
- DB/백엔드: inquiries, inquiry_status. 답변·관리자 ID·답변 일시를 서버에서 저장.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

### admin-inquiries.html — 문의 관리
- 원본 수정 파일: `templates/pages/admin/admin-inquiries.html`
- 화면 역할: 문의 목록·상태 필터·답변 이동
- 수정 위치: main의 select와 tbody; 실제 문의 관리 API 연결
- DB/백엔드: inquiries, inquiry_status, users. 관리자 권한 검사.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

### admin-movie-add.html — 영화 추가 팝업
- 원본 수정 파일: `templates/pages/admin/admin-movie-add.html`
- 화면 역할: 영화 제목·장르·국가·등급·이미지 입력
- 수정 위치: overlay/modal의 form[data-form=demo]; 기존 목록은 예시
- DB/백엔드: movies, movie_genres, movie_countries. KMRD 등록 영화만 서비스 원칙 유지.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

### admin-movie-edit.html — 영화 관리 팝업
- 원본 수정 파일: `templates/pages/admin/admin-movie-edit.html`
- 화면 역할: 기존 영화 정보 수정·삭제
- 수정 위치: overlay/modal의 form[data-form=demo]; 실제 movie ID와 저장 API 연결
- DB/백엔드: movies 및 연관 테이블. 참조 관계와 KMRD 정책 확인.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

### admin-movies.html — 영화 DB 관리
- 원본 수정 파일: `templates/pages/admin/admin-movies.html`
- 화면 역할: 실제 KMRD 영화 목록·검색
- 수정 위치: kmrd-ui.js의 paint(), load() 중 admin-movies 분기; 기존 읽기 전용 조회
- DB/백엔드: movies 및 관련 테이블. 추가·수정·삭제 DB 작업은 팀 정책 확정 후 구현.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

### admin-notice-detail.html — 공지 상세 팝업
- 원본 수정 파일: `templates/pages/admin/admin-notice-detail.html`
- 화면 역할: 공지 제목·내용·날짜 수정·삭제
- 수정 위치: overlay/modal의 form[data-form=demo]; 실제 notice ID 연동
- DB/백엔드: notices. 수정·삭제는 관리자 권한 확인.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

### admin-notices.html — 공지사항 관리
- 원본 수정 파일: `templates/pages/admin/admin-notices.html`
- 화면 역할: 공지 목록·상세 관리
- 수정 위치: main의 tbody와 상세 링크; 실제 공지 조회 API 연결
- DB/백엔드: notices, users. 관리자 권한 서버 확인.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

### admin-users.html — 회원 관리
- 원본 수정 파일: `templates/pages/admin/admin-users.html`
- 화면 역할: 회원 목록·검색·상태·경고·삭제
- 수정 위치: main의 tbody와 관리 버튼; 실제 회원관리 API 연결
- DB/백엔드: users, user_status. 경고·정지·삭제 정책 및 권한 검사.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

### admin.html — 관리자 대시보드
- 원본 수정 파일: `templates/pages/admin/admin.html`
- 화면 역할: 회원·문의·영화 수와 최근 게시물
- 수정 위치: main의 .kpis, tbody; 영화 DB 수는 기존 kmrd-ui.js cleanDemo() 연동
- DB/백엔드: users, inquiries, movies, posts, notices. 서버 관리자 권한 검사.
- 후속 실습: 서버에서 관리자 권한 먼저 검사 → 대상 조회/등록/수정 처리 → 감사 및 검증 → 관리자 차단 설정 교체

## ai

### ai.html — AI 추천 채팅
- 원본 수정 파일: `templates/pages/ai/ai.html`
- 화면 역할: 채팅 기록, 질문 폼, 응답 출력
- 수정 위치: form[data-form=chat], #chatResponse; 실제 추천 API와 ML 연동은 팀 구현
- DB/백엔드: recommended_movies, ratings, user_movies. 기존 검토 응답은 실제 모델 아님.
- 후속 실습: 입력/추천 결과 영역 확인 → 추천 API와 사용자 데이터 연결 → 응답·오류 처리

### recommendations.html — 추천 채팅 리스트
- 원본 수정 파일: `templates/pages/ai/recommendations.html`
- 화면 역할: 추천 기록 목록 및 채팅 이동
- 수정 위치: 본문 추천 카드; 실제 추천 기록 API 연결
- DB/백엔드: recommended_movies. 대화 자체 저장 스키마는 팀 협의.
- 후속 실습: 입력/추천 결과 영역 확인 → 추천 API와 사용자 데이터 연결 → 응답·오류 처리

## tools

### page-list.html — 개발용 페이지 목록
- 원본 수정 파일: `templates/tools/page-list.html`
- 화면 역할: HTML 목록과 원본 시안 페이지 연결
- 수정 위치: main의 목록 및 링크. 운영 메뉴 아님
- DB/백엔드: 개발 검토 전용, DB 없음.
- 후속 실습: 화면 검토만 수행. 실제 회원/API 성공을 의미하지 않으며 배포에서 분리

### test.html — UI 검토 모드
- 원본 수정 파일: `templates/tools/test.html`
- 화면 역할: 화면 선택, PC·모바일 전환, API 진단, iframe 미리보기
- 수정 위치: toolbar/iframe 및 스크립트의 groups, pageMap, go(), mode(), health()
- DB/백엔드: 개발 환경 전용. 실제 서비스 인증과 분리 유지.
- 후속 실습: 화면 검토만 수행. 실제 회원/API 성공을 의미하지 않으며 배포에서 분리
