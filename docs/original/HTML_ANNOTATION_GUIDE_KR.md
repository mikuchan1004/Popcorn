# POPCORN v1.0.22 — HTML 한글 주석판

기능과 버전은 원본 v1.0.22와 같습니다. 배포 파일명에 Annotated를 붙였습니다. 기존 소스에 [안내] HTML 주석만 추가했습니다.

## VS Code에서 사용하기

1. 파일 > 폴더 열기: 통합판의 프로젝트 폴더를 선택합니다.
2. 탐색기에서 frontend 폴더의 원하는 HTML을 엽니다(프런트엔드판은 HTML이 루트에 있습니다).
3. Ctrl+F로 `[안내]`, `본문 시작`, `실제 목록 출력 위치`, `입력/선택 영역` 등을 검색합니다.
4. 화면 문구는 HTML, 색상·간격·크기는 style.css, API 동적 화면은 kmrd-ui.js, 인증 및 회원가입 팝업은 auth-ui.js에서 확인합니다.
5. 일반 화면에서 검토용 예시를 실제 값으로 오해하지 않습니다. `data-review-only` 및 `data-review-value`는 검토 모드 전용입니다.
6. 실제 백엔드는 팀에서 구현합니다. 기존 팀 코드가 있다면 전체 ZIP을 덮어쓰지 말고 주석만 필요한 부분에 반영합니다.

주석은 `<!-- [안내] ... -->` 형식이며 화면에 표시되지 않습니다. `id`, `name`, `data-*` 등은 연결 규격이므로 JS를 먼저 확인한 뒤 변경합니다. HTML 주석은 JS 문자열에 직접 삽입하지 않았습니다.

## 파일별 수정 위치

### account.html — 계정 정보
- 기능: 프로필 이미지, 회원 정보, 비밀번호 변경
- 수정 위치: form[data-form=demo], 프로필 UI; 실제 회원 수정 API 연결 필요
- 연동: users. 비밀번호 변경은 본인 확인 및 서버 검증 필요.

### add-movie.html — 영화 선택 팝업
- 기능: 마이페이지용 영화 검색·추가 팝업
- 수정 위치: overlay/modal 내부 검색·카드·추가 버튼; 회원가입 팝업은 signup.html의 auth-ui.js
- 연동: user_movies, movies. 기존 검토용 추가 버튼은 실제 DB 저장이 아님.

### add-person.html — 배우 선택 팝업
- 기능: 마이페이지용 인물 검색·추가 팝업
- 수정 위치: overlay/modal 내부 검색·카드·추가 버튼; 회원가입 팝업은 auth-ui.js
- 연동: favorite_people, people. 인물 ID로 중복 검사.

### admin.html — 관리자 대시보드
- 기능: 회원·문의·영화 수와 최근 게시물
- 수정 위치: main의 .kpis, tbody; 영화 DB 수는 기존 kmrd-ui.js cleanDemo() 연동
- 연동: users, inquiries, movies, posts, notices. 서버 관리자 권한 검사.

### admin-answer.html — 문의 답변 팝업
- 기능: 문의 원문, 답변 입력, 답변 전달·삭제
- 수정 위치: overlay/modal의 form[data-form=demo]; 문의 ID와 상태 갱신 API 연결
- 연동: inquiries, inquiry_status. 답변·관리자 ID·답변 일시를 서버에서 저장.

### admin-inquiries.html — 문의 관리
- 기능: 문의 목록·상태 필터·답변 이동
- 수정 위치: main의 select와 tbody; 실제 문의 관리 API 연결
- 연동: inquiries, inquiry_status, users. 관리자 권한 검사.

### admin-movie-add.html — 영화 추가 팝업
- 기능: 영화 제목·장르·국가·등급·이미지 입력
- 수정 위치: overlay/modal의 form[data-form=demo]; 기존 목록은 예시
- 연동: movies, movie_genres, movie_countries. KMRD 등록 영화만 서비스 원칙 유지.

### admin-movie-edit.html — 영화 관리 팝업
- 기능: 기존 영화 정보 수정·삭제
- 수정 위치: overlay/modal의 form[data-form=demo]; 실제 movie ID와 저장 API 연결
- 연동: movies 및 연관 테이블. 참조 관계와 KMRD 정책 확인.

### admin-movies.html — 영화 DB 관리
- 기능: 실제 KMRD 영화 목록·검색
- 수정 위치: kmrd-ui.js의 paint(), load() 중 admin-movies 분기; 기존 읽기 전용 조회
- 연동: movies 및 관련 테이블. 추가·수정·삭제 DB 작업은 팀 정책 확정 후 구현.

### admin-notice-detail.html — 공지 상세 팝업
- 기능: 공지 제목·내용·날짜 수정·삭제
- 수정 위치: overlay/modal의 form[data-form=demo]; 실제 notice ID 연동
- 연동: notices. 수정·삭제는 관리자 권한 확인.

### admin-notices.html — 공지사항 관리
- 기능: 공지 목록·상세 관리
- 수정 위치: main의 tbody와 상세 링크; 실제 공지 조회 API 연결
- 연동: notices, users. 관리자 권한 서버 확인.

### admin-users.html — 회원 관리
- 기능: 회원 목록·검색·상태·경고·삭제
- 수정 위치: main의 tbody와 관리 버튼; 실제 회원관리 API 연결
- 연동: users, user_status. 경고·정지·삭제 정책 및 권한 검사.

### ai.html — AI 추천 채팅
- 기능: 채팅 기록, 질문 폼, 응답 출력
- 수정 위치: form[data-form=chat], #chatResponse; 실제 추천 API와 ML 연동은 팀 구현
- 연동: recommended_movies, ratings, user_movies. 기존 검토 응답은 실제 모델 아님.

### board.html — 자유게시판 목록
- 기능: 게시글 목록, 글쓰기, 검색, 페이지네이션
- 수정 위치: main의 table > tbody, 검색 form[data-form=demo]; 신규 게시판 라우터/JS는 팀 구현
- 연동: posts, users. 게시글 번호로 상세 이동; 실제 조회 행에 data-review-only 금지.

### credits.html — 출연·제작진 더보기
- 기능: 출연진·제작진 목록과 인물 이동
- 수정 위치: kmrd-ui.js의 paint() 중 credits 분기; routers/movies.py, people.py
- 연동: castings, people. KMRD 연결 인물만 표시.

### detail.html — 영화 상세
- 기능: 포스터, 줄거리, 예고편, 출연진, 평점
- 수정 위치: kmrd-ui.js의 paint(), overviewMarkup(), updateOverviewButtons(), openTrailer(); routers/movies.py, trailers.py
- 연동: movies, castings, people, kmrd_ratings. 개인 평점·관심목록 저장은 팀 구현.

### faq.html — 자주 묻는 질문
- 기능: FAQ 문답과 돌아가기
- 수정 위치: main의 section.panel 문답; 운영 안내에 맞춰 내용 수정
- 연동: 정적 문답은 DB 불필요. 동적 FAQ 운영은 팀 협의.

### favorite-people.html — 좋아하는 배우
- 기능: 관심 인물 카드·추가·삭제
- 수정 위치: 본문 카드 영역과 add-person.html; 기존 프로필 표시와 실제 회원 저장 구분
- 연동: favorite_people, people. 기존 브라우저 저장 기능은 DB가 아님.

### favorites.html — 좋아하는 영화
- 기능: 좋아하는 영화 카드·추가·삭제
- 수정 위치: 본문 카드 영역 및 add-movie.html; 실제 저장 API는 팀 구현
- 연동: user_movies.is_favorite, movies. 회원별 영화 ID로 저장.

### find-id.html — 아이디 찾기
- 기능: 이름·이메일 입력과 계정 찾기 요청
- 수정 위치: data-form=find-id는 기존 검토 이벤트; 실제 조회는 팀 JS/라우터 추가
- 연동: users. 본인 확인과 계정 정보 노출 정책을 팀에서 확정.

### find-password.html — 비밀번호 찾기
- 기능: 이름·이메일·아이디 입력 및 재설정 요청
- 수정 위치: data-form=find-password는 기존 검토 이벤트; 팀 인증 연동 필요
- 연동: users. 재설정 토큰·만료·본인 확인 정책은 팀 확정.

### forbidden.html — 관리자 접근 오류
- 기능: 403 권한 오류와 메인 이동
- 수정 위치: main의 오류 안내와 링크; 실제 권한 판단은 서버
- 연동: 권한 차단 자체를 HTML에서 해제하지 말 것.

### genre.html — 장르별 영화
- 기능: 최대 3개 장르 필터와 결과 목록
- 수정 위치: kmrd-ui.js의 readGenreState(), recordGenreState(), paint(), paging(); routers/search.py
- 연동: movie_genres, genres, movies. URL 필터 상태와 뒤로가기 유지.

### genres.html — 전체 장르
- 기능: 26개 장르 카드 및 장르 이미지
- 수정 위치: kmrd-ui.js의 genreCards(), paint(); style.css의 장르 카드
- 연동: genres, movie_genres. 기존 장르 자산 유지.

### id-error.html — 아이디 찾기 오류 시안
- 기능: 아이디 찾기 실패 팝업
- 수정 위치: 기존 오류 시안. 실제 결과 알림은 find-id.html의 팀 연동 코드
- 연동: users. 실제 본인 확인 결과 사용.

### index.html — 메인 홈페이지
- 기능: 인기 영화 TOP10, 장르 목록, 대표 영화
- 수정 위치: kmrd-ui.js의 installKMRD() 내부 paint() 및 card(), genreCards(); routers/home.py의 /api/catalog/home
- 연동: movies, movie_genres, genres, kmrd_ratings. 기존 조회 API 재사용.

### inquiry.html — 문의 작성
- 기능: 문의 유형·제목·내용 입력
- 수정 위치: form[data-form=post]의 입력 및 제출; 실제 문의 API 연결
- 연동: inquiries, inquiry_status. 작성자와 상태는 서버에서 설정.

### inquiry-list.html — 문의 내역
- 기능: 본인 문의 제목·일자·답변 상태 목록
- 수정 위치: main의 tbody, pagination; 실제 회원별 문의 조회 API 연결
- 연동: inquiries, inquiry_status. 본인 데이터만 조회.

### loading.html — 메인 로딩
- 기능: 메인 데이터 조회 중 표시하는 초기 화면
- 수정 위치: kmrd-ui.js의 popcornLoading, installKMRD()의 load(); style.css의 로딩 스타일
- 연동: 기존 조회 API 재사용. 로딩 종료는 성공·실패 모두 처리.

### login.html — 로그인
- 기능: 아이디·비밀번호 입력, 오류 팝업, 계정 찾기
- 수정 위치: auth-ui.js의 data-auth-form=login 처리; AUTH_INTEGRATION.md
- 연동: users, user_status. 실제 인증·세션 구현은 팀 담당. 비밀번호 평문 저장 금지.

### login-error.html — 로그인 오류 시안
- 기능: 로그인 오류 경고 팝업 디자인
- 수정 위치: 실제 login.html의 오류 처리는 auth-ui.js; 이 페이지는 기존 오류 화면 시안
- 연동: 실제 인증 결과는 서버에서 확인. 예시 오류 화면을 성공 처리로 사용 금지.

### movie-info.html — 영화 기본정보
- 기능: 영화 장르·국가·개봉년도·관람등급
- 수정 위치: kmrd-ui.js의 paint() 중 movie-info 분기 및 facts; routers/movies.py
- 연동: movies, movie_genres, movie_countries. 누락 데이터는 임의 생성 금지.

### mypage.html — 마이페이지
- 기능: 회원 정보, 프로필, 추천·관심목록 메뉴
- 수정 위치: 계정 메뉴 및 본문 HTML; 실제 사용자 조회 JS/라우터는 팀 구현
- 연동: users, user_movies, favorite_people, recommended_movies. 서버에서 본인 확인.

### notices.html — 공지사항 목록
- 기능: 공지 목록, 작성 및 상세 이동
- 수정 위치: main의 table > tbody, 글쓰기 링크; 신규 공지 라우터/JS 팀 구현
- 연동: notices, users. 쓰기 권한 서버에서 확인, 게시판과 공지 ID 구분.

### page-list.html — 개발용 페이지 목록
- 기능: HTML 목록과 원본 시안 페이지 연결
- 수정 위치: main의 목록 및 링크. 운영 메뉴 아님
- 연동: 개발 검토 전용, DB 없음.

### password-error.html — 비밀번호 찾기 오류 시안
- 기능: 계정 복구 실패 안내 팝업
- 수정 위치: 기존 오류 시안. 실제 오류는 팀 계정 복구 API와 연결
- 연동: users. 기존 비밀번호 반환 금지.

### person-films.html — 인물 참여 영화
- 기능: 인물 정보, 역할별 참여 영화, 중앙 로딩 팝업
- 수정 위치: kmrd-ui.js의 paint(), verifyRoles(), load(), popcornLoading; routers/people.py
- 연동: people, castings, movies. 참여작은 KMRD 연결만, 외부 API는 역할 보조.

### person-results.html — 인물 검색 결과
- 기능: 검색어별 인물 카드
- 수정 위치: kmrd-ui.js의 paint(), catalogPerson(), load(); routers/search.py
- 연동: people, castings. 실제 KMRD 인물 ID 유지.

### post-detail.html — 게시글 상세
- 기능: 제목, 작성자·작성일·조회수, 내용
- 수정 위치: main 내부 form[data-form=post] 및 본문 panel; 조회 API로 실제 데이터 출력
- 연동: posts, users. 공지 상세와 공유 시 유형 및 ID 구분.

### post-edit.html — 게시글 수정
- 기능: 기존 제목·내용·첨부 조회 및 수정
- 수정 위치: form[data-form=post], 수정 버튼; URL 게시글 ID와 조회·수정 API 연결
- 연동: posts. 작성자 권한 확인, 기존 첨부 유지/교체 정책 필요.

### post-error.html — 게시글 입력 오류 시안
- 기능: 필수 입력값 경고 팝업
- 수정 위치: overlay/modal의 경고 디자인; 실제 입력 검사는 post-new/edit 팀 JS 및 서버
- 연동: posts. 입력값 유지와 오류 응답 처리 필요.

### post-new.html — 게시글 작성
- 기능: 제목·내용·이미지 첨부, 등록 버튼
- 수정 위치: form[data-form=post]의 입력과 제출; 신규 게시판 API 연결
- 연동: posts. 회원 ID는 세션에서 얻고 첨부 저장·검증은 팀 구현.

### post-own.html — 내 글 상세
- 기능: 게시글 상세와 수정·삭제 버튼
- 수정 위치: main 내부 제목·본문과 삭제 data-action=demo, 수정 링크
- 연동: posts, users. 작성자 본인 또는 승인 권한 확인 후 삭제.

### recommendations.html — 추천 채팅 리스트
- 기능: 추천 기록 목록 및 채팅 이동
- 수정 위치: 본문 추천 카드; 실제 추천 기록 API 연결
- 연동: recommended_movies. 대화 자체 저장 스키마는 팀 협의.

### results.html — 영화 검색 결과
- 기능: 검색어별 영화 카드와 페이지 이동
- 수정 위치: kmrd-ui.js의 paint(), card(), paging(), load(); routers/search.py의 /api/catalog/search
- 연동: movies. URL q와 페이지 번호 유지.

### search.html — 검색 홈
- 기능: 영화·인물 검색 입력과 탐색
- 수정 위치: kmrd-ui.js의 paint(), load(); 공통 data-form=search
- 연동: movies, people. 기존 검색 API 재사용.

### signup.html — 회원가입
- 기능: 회원 정보 입력, 중복확인, 비밀번호 조건, 영화·배우 선택, 약관
- 수정 위치: auth-ui.js의 data-auth-form=signup 및 data-auth-pick 처리; AUTH_INTEGRATION.md
- 연동: users, user_movies, favorite_people. 회원 등록·중복확인은 팀 DB 연동 필요.

### suggestion.html — 건의사항 보내기
- 기능: 건의 유형·제목·내용 입력
- 수정 위치: form[data-form=post]; 문의 API 재사용 여부 팀 확정
- 연동: inquiries, inquiry_status. 건의 분류 저장.

### support.html — 고객지원
- 기능: FAQ, 문의 작성, 문의 내역 이동
- 수정 위치: main의 링크 카드; 메뉴 문구와 링크 수정
- 연동: 현재 메뉴는 정적 UI. 문의 데이터는 문의 페이지에서 연동.

### test.html — UI 검토 모드
- 기능: 화면 선택, PC·모바일 전환, API 진단, iframe 미리보기
- 수정 위치: toolbar/iframe 및 스크립트의 groups, pageMap, go(), mode(), health()
- 연동: 개발 환경 전용. 실제 서비스 인증과 분리 유지.

### watchlist.html — 관심가는 영화
- 기능: 관심 영화 카드와 삭제
- 수정 위치: 본문 카드 영역; 실제 목록 조회 및 삭제 API 연결 필요
- 연동: user_movies.is_watchlist, movies. 좋아하는 영화와 상태 구분.

### withdraw.html — 회원탈퇴 안내
- 기능: 탈퇴 의사 확인 및 본인 확인 페이지 이동
- 수정 위치: 본문의 탈퇴·취소 링크; 최종 확인은 withdraw-confirm.html과 auth-ui.js
- 연동: users, user_status. 실제 삭제·보존 정책은 팀 확정.

### withdraw-confirm.html — 회원탈퇴 본인 확인
- 기능: 아이디·비밀번호 입력, 최종 확인 팝업
- 수정 위치: auth-ui.js의 data-auth-form=withdraw-confirm 처리; AUTH_INTEGRATION.md
- 연동: users, user_status. 실제 탈퇴 및 세션 폐기는 팀 인증 구현.



## 하단 JavaScript 주석 보강판

- HTML 상단 및 본문은 기존 `[안내]` 주석을 유지합니다. 하단 스크립트는 `Ctrl+F` → `[JS 안내]` 검색으로 이동하세요.
- 공통 스크립트의 189개 변수·함수·실행문에 주석을 추가했습니다. 한 줄에 여러 동작이 들어 있는 긴 함수는 해당 줄 앞에 기능과 주의점을 설명하며, 원본 실행문은 분리하거나 재작성하지 않았습니다.
- `test.html`의 자체 JavaScript 16곳 및 검토 화면 CSS 9곳도 설명합니다. `page-list.html`은 자체 JavaScript가 없는 정적 페이지입니다.
- 실제 영화 검색·상세·인물·로딩 등은 `kmrd-ui.js`, 로그인·회원가입·탈퇴는 `auth-ui.js`, 예시 이벤트는 `review-events.js`, 색상·여백·반응형 배치는 `style.css`를 확인하세요. 외부 JS/CSS 파일 자체는 이번에 수정하지 않았습니다.
- 게시판·공지·문의 등 정적 페이지는 HTML의 본문과 팀에서 구현할 API/JS를 연결합니다. 하단의 옛 시안용 템플릿을 실제 DB 데이터로 오인하지 마세요.
- 공통 JavaScript가 각 HTML에 복제되어 있으므로 한 파일에서 공통 동작을 수정해도 다른 페이지에 자동 적용되지 않습니다. data-backend-owned, data-nav, data-action, data-form 및 URL/출력 검증 등은 연동 규격에 따라 신중하게 수정하세요.
- 기능 버전은 v1.0.22 유지. 새 파일명은 Annotated_Full로 구분합니다.
