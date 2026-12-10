/**
 * 주소 읽기, 페이지 이동, 공통 이벤트
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// [JS 안내] body의 data-screen-id를 읽어 현재 HTML 페이지의 ID를 결정합니다. 임의 변경하면 공통 화면 처리가 어긋납니다.
const CURRENT_PAGE = document.body.dataset.screenId;
// [JS 안내] 페이지 ID를 실제 HTML 파일명으로 변환합니다. home만 index.html입니다.
const fileFor = s => s === 'home' ? 'index.html' : s + '.html';
// [JS 안내] 페이지 이동 주소와 쿼리를 만듭니다. 검색어·영화 ID를 보존하며 로컬 파일과 서버 주소를 구분합니다.
function pageURL(target) { const [s, q = ''] = target.replace(/^#/, '').split('?'); if (!names[s])
    return ''; const p = new URLSearchParams(q); if (searchQuery && ['results', 'person-results'].includes(s))
    p.set('q', searchQuery); const base = window.popcornAssetBase; return base + fileFor(s) + (p.size ? '?' + p : ''); }
// [JS 안내] 기존 해시 링크 또는 data-nav 링크를 실제 페이지 주소로 정리합니다. data-backend-owned 및 기존 직접 지정 주소 보호 조건을 유지하세요.
function rewriteLinks(root = document) { root.querySelectorAll('a[href^="#"],a[data-nav]').forEach(a => { if (a.hasAttribute('data-page') || backendOwned(a))
    return; const href = a.getAttribute('href') || ''; const target = a.dataset.nav || href.slice(1); const url = pageURL(target); if (!url)
    return; const plain = fileFor(target.split('?')[0]); if (!href.startsWith('#') && ![plain, './' + plain, '/assets/' + plain].includes(href))
    return; if (href.startsWith('#') && !a.dataset.nav && href !== ('#' + target))
    return; if (href.startsWith('#') && a.dataset.nav && href !== ('#' + target))
    return; a.dataset.nav = target; if (href !== url)
    a.setAttribute('href', url); }); }
// [JS 안내] 주소창의 검색어, 영화 ID, 인물 ID, 장르 등 화면 상태를 읽어 변수에 저장합니다.
function readPageState() { const p = new URLSearchParams(location.search); searchQuery = p.get('q') || ''; const id = Number(p.get('movie')); if (tmdbIds.includes(id)) {
    selectedMovie = tmdbIds.indexOf(id);
    externalMovieId = null;
}
else if (id > 0 && Number.isInteger(id) && id <= 2147483647 && ['detail', 'credits', 'movie-info'].includes(CURRENT_PAGE)) {
    externalMovieId = id;
} const g = Number(p.get('g')); if (CURRENT_PAGE === 'genre' && p.has('g') && genres[g])
    selectedGenres = [genres[g]]; const person = demoPersonIds.indexOf(Number(p.get('person'))); if (person >= 0)
    selectedPerson = person; const kmrd = p.get('kmrd_person') || '', pid = p.get('person') || ''; if (p.has('name') || kmrd || pid) {
    const valid = /^[1-9]\d{0,9}$/.test(pid) && Number(pid) <= 2147483647;
    clickedPerson = { id: kmrd.slice(0, 128) || (valid ? pid : ''), type: kmrd ? 'kmrd' : 'tmdb', name: (p.get('name') || (person >= 0 ? people[person][0] : '인물 정보')).slice(0, 200), role: (p.get('role') || '').slice(0, 200), tmdb: valid ? pid : (p.get('profile') || '') };
} kmrdMovieId = CURRENT_PAGE === 'detail' ? (p.get('kmrd_movie') || '').slice(0, 128) : ''; }
// [JS 안내] 주소와 현재 페이지의 상태를 읽어 화면을 초기화하는 진입 함수입니다. 해시 주소의 변환과 로컬 파일 처리도 포함합니다.
function route() { if (location.hash.length > 1) {
    const target = location.hash.slice(1);
    const url = pageURL(target);
    if (url) {
        location.replace(url);
        return;
    }
} readPageState(); if (location.protocol === 'file:')
    document.querySelectorAll('.genre[style]').forEach(el => el.setAttribute('style', el.getAttribute('style').replace('/assets/genres/', new URL('genres/', location.href).href))); show(CURRENT_PAGE, source); }
// [JS 안내] 팝업에서 돌아올 스크롤 위치를 기록하고 계산한 페이지 주소로 이동합니다.
function navigate(s) { rememberPopupReturn(s); const url = pageURL(s); if (url)
    location.assign(url); }
// Keep real HTML markup for static pages. Only data-driven main contents are refreshed.
// [JS 안내] 동적 페이지의 템플릿을 만들고 현재 main 내용만 교체합니다. 여기 포함된 화면은 HTML 정적 본문만 수정하면 반영되지 않을 수 있습니다.
function updateDynamicMain() { const tmp = document.createElement('template'); tmp.innerHTML = render(screen); const current = $('#app main'), next = tmp.content.querySelector('main'); if (current && next) {
    current.replaceChildren(...next.childNodes);
}
else if (next) {
    $('#app').innerHTML = tmp.innerHTML;
} rewriteLinks(); }
// [JS 안내] JavaScript로 본문을 다시 생성하는 페이지 목록입니다. 최신 KMRD UI 동작은 kmrd-ui.js와 같이 확인하세요.
const dynamicPages = new Set(['genre', 'results', 'person-results', 'person-films', 'detail', 'credits', 'movie-info']);
// [JS 안내] 첫 화면 초기화인지 기억하는 플래그입니다.
let firstRender = true;
// [JS 안내] 화면 상태 갱신과 동적 본문 렌더링, 이미지 조회, 팝업 처리 등을 연결하는 공통 함수입니다. 여러 페이지에 영향이 있으므로 주의하세요.
function show(s, src = 0, fetchData = true) { renderEpoch++; screen = names[s] ? s : CURRENT_PAGE; source = src; if (screen !== CURRENT_PAGE) {
    navigate(screen);
    return;
} if (fetchData && ['detail', 'credits', 'movie-info'].includes(screen)) {
    movieData = detailCache.get(selectedId()) || null;
    movieError = '';
} if (dynamicPages.has(screen)) {
    updateDynamicMain();
}
else if (firstRender) {
    rewriteLinks();
} firstRender = false; rewriteLinks(); responsiveMenus(); syncPopupLock(); syncUserAvatar(); if (screen === 'favorite-people' && (!popcornReview || personFavorites().length))
    renderSavedPeople(); enhancePersonCards(); if (fetchData && kmrdMovieId)
    loadKmrdMovie();
else if (fetchData && ['detail', 'credits', 'movie-info'].includes(screen) && !movieData)
    loadSelected(); initPopular(); hydrateArtwork(); hydrateProfiles(); hydrateCastImages(); hydrateFilmography(); if (fetchData && !popupLock && restoredPopupY === null)
    window.scrollTo(0, 0); restorePopupReturn(); }
// [JS 안내] 해시 주소 변경 시 화면을 갱신하고 인물 카드의 Enter/Space 키 조작을 지원합니다. 팀 이벤트 소유권 검사도 유지하세요.
window.addEventListener('hashchange', route);
document.addEventListener('keydown', e => { if (!e.defaultPrevented && !backendOwned(e.target) && e.target.matches('[data-person-target]') && ['Enter', ' '].includes(e.key)) {
    e.preventDefault();
    openPersonCard(e.target);
} });
// [JS 안내] 짧은 안내 메시지(toast)를 표시한 뒤 2.6초 후 제거합니다. 실제 API 성공 여부는 서버 응답을 확인한 뒤 알려야 합니다.
function toast(t) { document.querySelector('.toast')?.remove(); let e = document.createElement('div'); e.className = 'toast'; e.setAttribute('role', 'status'); e.textContent = t; document.body.append(e); setTimeout(() => e.remove(), 2600); }
// [JS 안내] 공통 클릭 이벤트를 처리합니다. 인물 카드, 장르, 프로필, API 재시도 등 data-* 버튼을 분기하며 팀 관리 요소와 이미 처리된 이벤트를 제외합니다.
document.addEventListener('click', e => { if (e.defaultPrevented || backendOwned(e.target))
    return; const personCard = e.target.closest('[data-person-target]'); if (personCard && !e.target.closest('button,a,input,select,textarea')) {
    e.preventDefault();
    openPersonCard(personCard);
    return;
} const a = e.target.closest('[data-action]'); if (!a)
    return; const k = a.dataset.action; if (!['user-avatar-edit', 'user-avatar-reset', 'genre-reset', 'retry-api'].includes(k) && !k.startsWith('genre-toggle:'))
    return; e.preventDefault(); if (k === 'user-avatar-edit') {
    editUserAvatar();
    return;
} if (k === 'user-avatar-reset') {
    if (storeUserAvatar(''))
        toast('기본 프로필로 변경되었습니다.');
    return;
} if (k === 'genre-reset' || k.startsWith('genre-toggle:')) {
    if (k === 'genre-reset')
        selectedGenres = [];
    else {
        const g = genres[Number(k.split(':')[1])];
        if (!g)
            return;
        if (selectedGenres.includes(g))
            selectedGenres = selectedGenres.filter(x => x !== g);
        else if (selectedGenres.length < 3)
            selectedGenres.push(g);
        else {
            toast('장르는 최대 3개까지 선택할 수 있습니다.');
            return;
        }
    }
    show('genre', source, false);
    return;
} if (k === 'retry-api') {
    const id = selectedId();
    detailCache.delete(id);
    artworkCache.delete(id);
    fallbackCache.delete(id);
    show(screen, source);
    return;
} });
// [JS 안내] 공통 검색 폼 제출을 가로채 검색어를 읽고 결과 페이지로 이동합니다. 팀에서 직접 처리할 폼은 data-backend-owned로 구분합니다.
document.addEventListener('submit', e => { if (e.defaultPrevented || backendOwned(e.target))
    return; const f = e.target.closest('form[data-form="search"]'); if (!f)
    return; e.preventDefault(); searchQuery = f.querySelector('input').value; navigate('results'); });
// [JS 안내] DOM(화면 요소 구조)이 추가·삭제될 때 링크 주소를 다시 정리하는 관찰자입니다.
new MutationObserver(() => rewriteLinks()).observe($('#app'), { childList: true, subtree: true });
