/**
 * 전체 초기화 및 카탈로그 연결
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// [JS 안내] kmrd-ui.js의 실제 KMRD UI 연결을 설치합니다. 기존 API 화면 기능의 핵심 연결점입니다.
installKMRD();
// [JS 안내] 검토 상태일 때만 별도 review-events.js의 예시 동작을 설치합니다. 일반 화면의 실제 이벤트를 방해하지 않도록 조건을 유지하세요.
if (popcornReview && typeof installReviewEvents === 'function')
    installReviewEvents();
// [JS 안내] 서버 상태 API를 호출하여 외부 API 키 설정과 연결 상태를 확인합니다. 미리보기판은 preview 상태도 처리합니다. 키 등록은 실제 인증 성공과 다릅니다.
window.popcornHealthReady = apiGet('/api/health').then(h => { configuredProviders = h.providers || {}; apiAvailable = !!h.credentials_configured; statusText(apiAvailable ? Object.entries(configuredProviders).filter(([k, v]) => v.configured).map(([k]) => k).join(' + ') + ' 키 등록됨 · 인증 미확인' : h.env_txt_detected ? '.env.txt 발견 · 파일명을 .env로 변경' : !h.env_file_exists ? '.env 파일 없음 · .env.example 복사' : 'API 키 미등록 · .env 확인'); }).catch(() => { apiAvailable = false; statusText('API 서버 연결 실패 · python main.py 실행 후 127.0.0.1:8000 접속'); });
// [JS 안내] 영화 조회 중심 화면은 바로 초기화하고 나머지는 서버 상태 확인 후 초기화합니다. 페이지 진입 동작을 결정하는 마지막 실행문입니다.
if (['home', 'loading', 'search', 'genres', 'genre', 'results', 'person-results', 'detail', 'credits', 'movie-info', 'person-films', 'admin-movies'].includes(CURRENT_PAGE) || location.protocol === 'file:')
    route();
else
    window.popcornHealthReady.then(route);
// [학습] 위 초기화 이후 사용자 이벤트가 발생할 때 API와 화면 갱신이 이어집니다.
