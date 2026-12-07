# POPCORN v1.0.17 백엔드 파일 안내

## 1. 구조 개편의 목적

기존 main.py(590줄)를 서버 실행 및 라우터 등록(34줄)만 담당하도록 분리했습니다.
HTML 페이지의 주소, API 경로, 조회 조건 및 응답 데이터 구조는 유지합니다.
같은 조회 기능을 사용하는 페이지는 공통 라우터를 공유합니다. 페이지별 HTML 파일을 다시 만드는 것이 아닙니다.

## 2. 어떤 파일을 수정해야 하나요?

| 화면 / 기능 | 수정할 Python 파일 | 기존 API |
| --- | --- | --- |
| 메인 (index.html) | routers/home.py | GET /api/catalog/home |
| 검색 (search.html, results.html, person-results.html) | routers/search.py | GET /api/catalog/search |
| 장르 (genres.html, genre.html) | routers/search.py (목록 필터), routers/home.py (장르 목록) | GET /api/catalog/search?genre=공포, GET /api/catalog/home |
| 상세/기본정보/출연진 (detail.html, movie-info.html, credits.html) | routers/movies.py | GET /api/catalog/movie, /api/catalog/artwork |
| 인물 참여작 (person-films.html), 인물 사진 | routers/people.py | GET /api/catalog/person-movies, /api/catalog/person-roles, /api/catalog/person-profile |
| 예고편 팝업 | routers/trailers.py, youtube_trailers.py | GET /api/catalog/trailers |
| TMDB 보조 메타데이터, 포스터 | routers/movie_metadata.py, services/tmdb_service.py | GET /api/movies/{tmdb_id}, /api/movies/{tmdb_id}/artwork, /api/movies/{tmdb_id}/poster-fallback |
| 외부 TMDB 제목 검색 (진단/호환) | routers/search.py | GET /api/movies/lookup |
| 이미지 프록시 | routers/images.py | GET /api/images/proxy |
| API 상태/진단 | routers/system.py | GET /api/health, /api/providers/check |
| HTML 정적 파일 및 테스트 페이지 | routers/pages.py | GET /, /test; /assets/는 main.py에서 등록 |
| 네트워크/IP/포트 | core/server.py | python main.py |
| 환경설정 및 API 키 | core/config.py, .env | 서버 내부에서만 사용 |
| 서버 시작/종료 및 공용 클라이언트 | core/lifecycle.py | FastAPI lifespan |

`/api/catalog/...`은 KMRD 중심 일반 서비스 경로입니다. `/api/movies/...`, `/api/people/...`는 기존 외부 메타데이터 호환/진단 경로이며 영화 목록의 기준이 아닙니다.

## 3. 공통 코드 (기존 유지)

- `kmrd_reader.py`: 6개 CSV 읽기 전용 조회 및 평점 집계. 최종 DB 연동 시 팀에서 교체/수정할 영역.
- `catalog_bridge.py`: KMRD 인물/영화 응답 검사 및 조회 인터페이스.
- `providers.py`: OMDb, 공통 캐시 등.
- `person_profiles.py`: Wikimedia 인물 사진 보완.
- `youtube_trailers.py`: YouTube 예고편 보완.
- `services/tmdb_service.py`: 기존 main.py의 TMDB 요청, 이미지 처리, KMRD 영화 일치 검증 공통 함수.
- `frontend/kmrd-ui.js`: 여러 HTML이 공유하는 화면과 API 연결 코드. 이번에는 구조를 분리하지 않았습니다.

예를 들어 영화 상세에서는 routers/movies.py -> catalog_bridge.py -> kmrd_reader.py 순으로 KMRD 영화를 조회하고, services/tmdb_service.py와 routers/movie_metadata.py를 통해 부족한 표시 정보만 보완합니다. 라우터 모듈끼리 일부 공통 조회 함수를 호출하는 기존 동작을 유지했습니다.

## 4. 팀에서 새 백엔드 기능을 만들 때

예시: 회원 기능은 `routers/members.py`를 새로 생성하여 `router = APIRouter()`를 선언하고, 필요한 요청 함수에 `@router.get(...)` 또는 `@router.post(...)` 등을 작성한 뒤 `main.py`에 `app.include_router(members.router, tags=['Members'])`를 추가합니다. 필요한 import도 추가하세요. 실제 회원가입, 로그인, 게시판, 문의, 공지, 관리자 권한, 자체 회원 평점, DB, ML은 아직 구현하지 않았습니다. 이 예시는 구조 설명일 뿐이며 빈 라우터나 가짜 운영용 API를 생성하지 않았습니다. 외부 출처의 CORS 설정은 기존 GET 전용이므로 POST 등을 추가할 때는 필요한 설정 및 인증·권한을 팀에서 함께 검토하세요.

## 5. 실행 및 테스트

기존 .env를 루트 폴더로 복사하고 `python main.py` 실행. `/docs`에서 기능별 그룹으로 API를 확인할 수 있습니다. 서버를 정지하고 최종 KMRD 파일을 교체하세요. 현재 data/는 기존 임시 스냅샷이며 바꾸지 않았습니다.

```cmd
python -m unittest discover -s tests -v
node tests/test_genre_history.js
```

테스트에서 모의 객체를 설정하던 `main.*` 경로는 실제 함수가 위치한 모듈로 변경했습니다. 기능과 결과에 대한 기존 검증 조건은 유지했으며 버전 문자열만 1.0.17으로 갱신했습니다. 기존 통합판은 CSV가 필요하고, CSV 없는 검토는 별도 UI 미리보기판을 사용합니다. 실제 API 인증·영상 재생·Windows LAN 접속은 별도 확인이 필요합니다.
