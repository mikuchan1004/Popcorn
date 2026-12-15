// [JS 안내] 검토할 화면을 기능별 그룹으로 묶은 목록입니다. 화면 ID와 이름을 연결하며 운영 메뉴와는 별개입니다.
const groups = [['영화 탐색', [['home', '메인'], ['loading', '메인 로딩'], ['search', '검색 홈'], ['genres', '전체 장르'], ['genre', '장르별 영화'], ['results', '영화 검색 결과'], ['person-results', '인물 검색 결과'], ['person-films', '인물 참여 영화'], ['detail', '영화 상세'], ['credits', '출연·제작진 더보기'], ['movie-info', '영화 기본정보']]], ['계정', [['login', '로그인'], ['login-error', '로그인 오류'], ['signup', '회원가입'], ['find-id', '아이디 찾기'], ['id-error', '아이디 찾기 오류'], ['find-password', '비밀번호 찾기'], ['password-error', '비밀번호 찾기 오류'], ['withdraw', '회원탈퇴 안내'], ['withdraw-confirm', '회원탈퇴 본인 확인']]], ['AI · 마이페이지', [['ai', 'AI 추천 채팅'], ['mypage', '마이페이지'], ['account', '계정 정보'], ['recommendations', '추천 채팅 리스트'], ['watchlist', '관심가는 영화'], ['favorites', '좋아하는 영화'], ['favorite-people', '좋아하는 배우'], ['add-movie', '영화 선택 팝업'], ['add-person', '배우 선택 팝업']]], ['게시판 · 고객지원', [['notices', '공지사항'], ['board', '자유게시판'], ['post-new', '글 작성'], ['post-edit', '글 수정'], ['post-detail', '글 상세'], ['post-own', '내 글 상세'], ['post-error', '필수 입력 오류'], ['support', '고객지원'], ['faq', 'FAQ'], ['inquiry', '문의 작성'], ['inquiry-list', '문의 내역'], ['suggestion', '건의사항 보내기']]], ['관리자', [['admin', '관리자 대시보드'], ['admin-users', '회원 관리'], ['admin-movies', '영화 DB 관리'], ['admin-movie-add', '영화 추가 팝업'], ['admin-movie-edit', '영화 관리 팝업'], ['admin-inquiries', '문의 관리'], ['admin-answer', '문의 답변 팝업'], ['admin-notices', '공지사항 관리'], ['admin-notice-detail', '공지 상세 팝업'], ['forbidden', '관리자 접근 오류']]]];
// [JS 안내] 원본 디자인 시안 페이지 번호와 실제 HTML 화면 ID의 대응표입니다.
const pageMap = ['search', 'genres', 'genre', 'genre', 'post-error', 'post-error', 'genres', 'post-new', 'post-new', 'search', 'withdraw', 'withdraw', 'withdraw-confirm', 'withdraw-confirm', 'loading', 'inquiry-list', 'loading', 'home', 'inquiry', 'ai', 'login-error', 'id-error', 'password-error', 'password-error', 'id-error', 'forbidden', 'login-error', 'notices', 'account', 'recommendations', 'watchlist', 'mypage', 'post-detail', 'post-edit', 'post-new', 'ai', 'post-own', 'support', 'admin-notice-detail', 'detail', 'admin-notices', 'admin-answer', 'admin-inquiries', 'admin-movie-edit', 'admin-movie-add', 'person-results', 'admin-movies', 'admin-users', 'admin', 'admin', 'results', 'home', 'movie-info', 'movie-info', 'add-person', 'add-movie', 'favorite-people', 'favorites', 'admin-notice-detail', 'admin-notices', 'favorites', 'signup', 'admin-answer', 'detail', 'account', 'recommendations', 'admin-inquiries', 'watchlist', 'suggestion', 'admin-movie-edit', 'add-person', 'add-movie', 'admin-movie-add', 'favorite-people', 'person-results', 'mypage', 'admin-movies', 'post-detail', 'post-edit', 'post-own', 'home', 'board', 'find-password', 'find-id', 'login', 'home', 'notices', 'post-new', 'board', 'admin-users', 'results', 'admin', 'find-password', 'find-id', 'login'];
// [JS 안내] 원본 시안에서 모바일 화면에 해당하는 페이지 번호를 모은 Set입니다.
const mobilePages = new Set([1, 2, 3, 5, 8, 11, 13, 15, 20, 21, 22, 23, 28, 29, 30, 31, 32, 33, 34, 35, 37, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 55, 56, 57, 58, 82, 83, 84, 85]);
// [JS 안내] 화면 이름 검색표, DOM 조회 도우미, 미리보기 iframe, 선택 상자, 현재 상태를 준비합니다.
const names = Object.fromEntries(groups.flatMap(g => g[1]));
const $ = s => document.querySelector(s);
const preview = $('#preview');
const picker = $('#screenPicker');
const source = $('#sourcePicker');
let currentSource = 0, loading = false;
// [JS 안내] 화면 ID를 실제 HTML 파일명으로 변환합니다. home은 index.html입니다.
const fileFor = s => s === 'home' ? 'index.html' : s + '.html';
// [JS 안내] 기능별 그룹과 페이지 이름으로 화면 선택 상자 옵션을 생성합니다.
for (const [group, items] of groups) {
    const optgroup = document.createElement('optgroup');
    optgroup.label = group;
    for (const [id, name] of items)
        optgroup.append(new Option(name, id));
    picker.append(optgroup);
}
// [JS 안내] 원본 디자인 시안 번호 선택 상자에 페이지 번호, 화면 이름, PC/모바일 구분을 표시합니다.
source.append(new Option('원본 페이지 번호 선택 (1~95)', '0'));
pageMap.forEach((id, i) => source.append(new Option(`${i + 1}p · ${names[id]} · ${mobilePages.has(i + 1) ? '모바일' : 'PC'}`, String(i + 1))));
// [JS 안내] PC 또는 모바일 프레임 크기와 선택 버튼의 접근성 상태를 전환합니다. 실제 기기 에뮬레이션은 아닙니다.
function mode(m) { $('#workspace').className = 'workspace ' + (m ? 'phone' : 'pc'); $('#desktop').setAttribute('aria-pressed', String(!m)); $('#mobile').setAttribute('aria-pressed', String(m)); }
// [JS 안내] 선택한 화면 ID를 검사하고 iframe의 주소를 바꿉니다. 영화 상세·인물·검색 화면의 예시 쿼리도 이곳에서 지정합니다.
function go(id, n = 0) { if (!names[id])
    return; loading = true; currentSource = n; picker.value = id; source.value = String(n); preview.src = window.popcornAssetBase + fileFor(id) + ({ detail: (window.popcornStaticPreview ? '?kmrd_movie=preview-1' : '?kmrd_movie=45290'), credits: (window.popcornStaticPreview ? '?kmrd_movie=preview-1' : '?kmrd_movie=45290'), 'movie-info': (window.popcornStaticPreview ? '?kmrd_movie=preview-1' : '?kmrd_movie=45290'), 'person-films': (window.popcornStaticPreview ? '?kmrd_person=preview-person-1' : '?kmrd_person=2079'), genre: '?genre=SF', results: (window.popcornStaticPreview ? '?q=예시' : '?q=인터스텔라'), 'person-results': (window.popcornStaticPreview ? '?q=예시' : '?q=매튜') }[id] || ''); }
// [JS 안내] 화면 선택 또는 원본 번호 변경 시 해당 화면과 프레임 크기로 이동합니다.
picker.onchange = () => go(picker.value);
source.onchange = () => { const n = Number(source.value); if (n) {
    mode(mobilePages.has(n));
    go(pageMap[n - 1], n);
} };
// [JS 안내] PC/모바일 버튼과 새로고침 버튼을 연결합니다. iframe 새로고침이 실패하면 주소를 다시 설정합니다.
$('#desktop').onclick = () => mode(false);
$('#mobile').onclick = () => mode(true);
$('#reload').onclick = () => { try {
    preview.contentWindow.location.reload();
}
catch {
    go(picker.value, currentSource);
} };
// [JS 안내] iframe 내부 페이지 ID, UI 버전, 실제 열린 주소 및 포스터 표시 상태를 읽어 검토 도구에 표시합니다.
function inspect() { if (loading)
    return; try {
    const doc = preview.contentDocument;
    if (!doc?.body)
        return;
    const id = doc.body.dataset.screenId;
    if (!id || !names[id])
        return;
    picker.value = id;
    if (currentSource && pageMap[currentSource - 1] !== id) {
        currentSource = 0;
        source.value = '0';
    }
    const ver = doc.body.dataset.uiVersion || '미확인';
    $('#uiVersion').textContent = 'UI ' + ver;
    $('#openPage').href = preview.contentWindow.location.href;
    const posters = [...doc.querySelectorAll('.poster[data-artwork],.poster[data-kmrd-art]')];
    const loaded = posters.filter(x => x.dataset.posterState === 'loaded').length;
    const failed = posters.filter(x => x.dataset.posterState === 'unavailable').length;
    $('#imageStatus').textContent = posters.length ? `포스터 ${loaded}/${posters.length} · 실패 ${failed} · 나머지는 대기 또는 미조회` : '현재 화면 포스터 없음';
}
catch {
    $('#imageStatus').textContent = '미리보기 접근 불가';
} }
// [JS 안내] iframe 로딩이 끝나면 검사하고 이후 900ms마다 표시 상태를 갱신합니다.
preview.addEventListener('load', () => { loading = false; inspect(); });
setInterval(inspect, 900);
// [JS 안내] 서버 상태 API를 요청하여 서버 버전과 API 설정 여부를 표시합니다. 설정 여부는 실제 인증 성공과 다릅니다.
async function health() { if (window.popcornStaticPreview) {
    $('#serverVersion').textContent = '정적 미리보기';
    $('#apiStatus').textContent = '예시 데이터 · 실제 DB/API 미연결';
    return;
} try {
    const r = await (window.popcornPreviewFetch || fetch)('/api/health', { cache: 'no-store' });
    if (!r.ok)
        throw Error('HTTP ' + r.status);
    const h = await r.json();
    $('#serverVersion').textContent = '서버 ' + h.version;
    $('#apiStatus').textContent = Object.entries(h.providers || {}).map(([k, v]) => k + ': ' + (v.configured ? '키 등록' : '미등록')).join(' · ') + ' (실제 인증 별도 확인)';
}
catch {
    $('#serverVersion').textContent = '서버 미연결';
    $('#apiStatus').textContent = 'python main.py 실행 후 접속하세요.';
} }
// [JS 안내] 외부 API 또는 미리보기 상태 검사 버튼의 동작입니다. 요청 중 버튼 비활성화, 결과 표시, 오류 처리, 종료 시 버튼 복구를 담당합니다.
$('#providerCheck').onclick = async () => { const b = $('#providerCheck'); b.disabled = true; $('#diagnostics').open = true; $('#providerResult').textContent = '실제 API 조회 중…'; try {
    const r = await (window.popcornPreviewFetch || fetch)('/api/providers/check', { cache: 'no-store' });
    if (r.status === 401 || r.status === 403) {
        $('#providerResult').textContent = '관리자 계정으로 로그인한 뒤 진단할 수 있습니다.';
        return;
    }
    if (!r.ok)
        throw Error('HTTP ' + r.status);
    const d = await r.json();
    $('#providerResult').textContent = (d.providers || []).map(x => `${x.provider}: ${x.status}${x.poster_available ? ' · 포스터 URL 있음' : ''}${x.detail ? ' · ' + x.detail : ''}`).join('\n') + '\n이미지 전송은 별도 확인이 필요합니다.';
}
catch (e) {
    $('#providerResult').textContent = '조회 실패: ' + e.message;
}
finally {
    b.disabled = false;
} };
// [JS 안내] 검토 도구를 열 때 서버 상태를 처음 한 번 조회합니다.
health();
