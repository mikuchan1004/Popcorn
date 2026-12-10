# API 연결 가이드 — 원본 프런트엔드 기준

아래는 기존 JS가 이미 호출하는 주소와 주요 필드입니다. 실제 백엔드의 DB 구조는 제공되지 않았으므로 SQL 컬럼이나 API 응답을 확정하지 않습니다. 필요 시 실제 팀 서버와 협의합니다. `preview_support/preview-data.js`의 예시는 규격을 이해하기 위한 참고용입니다.

## 영화/인물 (기존 GET)

| 경로 | 요청값 | 화면에서 소비하는 주요 응답 |
|---|---|---|
| `/api/health` | 없음 | version, providers, credentials_configured, env_file_exists |
| `/api/catalog/home` | 없음 | source='KMRD', movie_count, top[], genres[], sections[{genre,movies[]}] |
| `/api/catalog/search` | q, kind(movies/people), page, size, genre(반복 가능) | source, items[], total, page, page_size |
| `/api/catalog/movie` | movie_id, include_trailer | source, kmrd_movie_id(문자열), title, original_title, year, genres[], countries[], grade, overview, people[], trailers[], rating_count, rating_average |
| `/api/catalog/artwork` | movie_id | poster_url, backdrop_url, poster_source |
| `/api/catalog/person-movies` | person_id, id_type | source, person{kmrd_person_id,name,...}, movies[] |
| `/api/catalog/person-profile` | person_id | profile_url |
| `/api/catalog/person-roles` | person_id, offset, size | person_id, next_offset, items[{kmrd_movie_id,roles[]}], failed, status |
| `/api/catalog/trailers` | 기존 JS의 nextTrailer() 참고 | 후보 목록/제외 정보. 실제 서버 규격 확인 필요 |
| `/api/images/proxy` | 기존 이미지 중계 함수 참고 | 이미지 응답. 허용 도메인/SSRF 검사 필요 |

원본에는 `/api/movies/`, `/api/people/`의 기존 TMDB 관련 경로도 남아 있습니다. 새 서버 개발 전에 `static/js/01-data-api.js`, `04-movie-person.js`에서 실제 사용 여부와 호출 규격을 확인하세요.

### 데이터 흐름 예시: 영화 상세

`detail.html?kmrd_movie=123` → `kmrd-ui.js`의 load() → GET `/api/catalog/movie?movie_id=123&include_trailer=true` → 서버가 영화 및 인물 DB 조회 → 응답 ID가 요청 ID와 일치하는지 확인 → paint() → setBody()로 기존 main 내부 갱신.

예시 응답 (실제 영화 정보 아님):

```json
{
  "source": "KMRD",
  "kmrd_movie_id": "123",
  "title": "예시 영화",
  "original_title": "Sample Film",
  "year": "2024",
  "genres": ["SF"],
  "countries": ["한국"],
  "grade": null,
  "overview": "예시 줄거리",
  "rating_count": 0,
  "rating_average": null,
  "people": [],
  "trailers": []
}
```

## 회원 인증 (기존 auth-ui.js)

| 메서드/경로 | 요청 필드 | 응답에서 확인하는 값 |
|---|---|---|
| POST `/api/auth/check-id` | username | available |
| POST `/api/auth/login` | username, password | authenticated=true |
| POST `/api/auth/signup` | name, email, username, password, nickname, terms, favorite_movie_ids, favorite_person_ids | ok |
| POST `/api/auth/logout` | 빈 JSON | ok |
| POST `/api/auth/withdraw` | username, password | ok |
| GET `/api/auth/session` | 세션 쿠키 | authenticated, role |

실제 서버에서는 비밀번호를 안전한 해시로 저장하고 세션 발급/만료 및 권한을 검사합니다. 브라우저의 `localStorage`에 비밀번호를 저장하지 않습니다. 검토 모드의 로그인/가입 팝업은 UI 확인일 뿐 실제 인증을 하지 않습니다.

## 아직 구현되지 않은 팀 API

게시판 CRUD, 공지사항, 문의, 마이페이지, 회원별 관심/평점/프로필, 관리자 등록·수정, AI 추천은 팀에서 결정할 범위입니다. 예를 들어 게시판에서 `GET /api/board/posts`를 만들 수 있지만 이는 원본의 확정 API가 아닌 제안입니다. 팀의 실제 DB와 업무 분담에 맞춰 이름·필드·권한을 정합니다.

`main.py`의 503 catch-all route보다 앞에 실제 라우터를 등록해야 합니다. 배포 전 catch-all 및 검토 화면의 접근 범위, 인증/권한, 오류 처리를 다시 정리합니다.
