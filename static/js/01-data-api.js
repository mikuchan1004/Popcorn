/**
 * 영화/인물 기존 데이터와 API 요청, 이미지 캐시
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// [학습] 아래 초기 목록은 기존 시안 호환용입니다. 실제 DB가 아닙니다.
const UI_VERSION = '1.0.22';
// [JS 안내] 검토용 예시 데이터와 실제 서비스 데이터를 분리하는 초기화 함수입니다. kmrd-ui.js에 정의되어 있습니다.
prepareReviewFixtures();
// [JS 안내] $는 CSS 선택자로 첫 요소를 찾는 단축 함수, esc는 특수문자를 HTML 문자로 바꾸는 안전 출력 함수입니다. 사용자 입력을 HTML에 삽입할 때 이 보호 처리를 유지하세요.
const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// [JS 안내] 초기 시안용 영화 목록입니다. 배열의 각 항목은 한국어 제목, 원제, 연도·장르, 포스터 색상입니다. 실제 영화 DB가 아닙니다.
const movies = [['듄: 파트 2', 'DUNE II', '2024 · SF', '#8d3925', '#efb15d'], ['오펜하이머', 'OPPENHEIMER', '2023 · 드라마', '#632c1a', '#e66f28'], ['인셉션', 'INCEPTION', '2010 · SF', '#173a57', '#76a8ba'], ['인터스텔라', 'INTERSTELLAR', '2014 · SF', '#293b51', '#a5bbc5'], ['기생충', 'PARASITE', '2019 · 드라마', '#32483b', '#a6bb76'], ['라라랜드', 'LA LA LAND', '2016 · 로맨스', '#433264', '#dc8d97'], ['마션', 'THE MARTIAN', '2015 · SF', '#993e25', '#d19b57'], ['컨택트', 'ARRIVAL', '2016 · SF', '#254344', '#80a4a3'], ['그래비티', 'GRAVITY', '2013 · SF', '#303449', '#a8b7cd'], ['위플래쉬', 'WHIPLASH', '2014 · 드라마', '#55452d', '#d1ad69'], ['조커', 'JOKER', '2019 · 드라마', '#4a322e', '#bd7d55'], ['너의 이름은.', 'YOUR NAME', '2016 · 애니메이션', '#2c3b75', '#e6abc1']];
// [JS 안내] 위 예시 영화와 순서가 대응하는 TMDB 식별 번호 목록입니다. 실제 KMRD 번호와 혼동하지 마세요.
const tmdbIds = [693134, 872585, 27205, 157336, 496243, 313369, 286217, 329865, 49047, 244786, 475557, 372058];
// [JS 안내] 현재 선택한 영화, API 사용 가능 여부, 조회 결과와 오류, 렌더링 회차를 기억하는 변수입니다. renderEpoch는 오래된 응답의 화면 덮어쓰기를 막는 데 사용합니다.
let selectedMovie = 3, apiAvailable = null, movieData = null, movieError = '', renderEpoch = 0;
// [JS 안내] 외부 영화 ID와 선택 인물의 초기 상태입니다.
let externalMovieId = null, selectedPerson = 0;
// [JS 안내] 영화 ID별 조회 정보를 Map(키와 값을 연결하는 보관함)에 저장합니다.
const filmRecords = new Map();
// [JS 안내] 외부 영화 ID가 있으면 우선 반환하고, 없으면 예시 목록에서 선택된 TMDB ID를 반환합니다.
function selectedId() { return externalMovieId || tmdbIds[selectedMovie]; }
// [JS 안내] 선택 영화의 제목·원제·연도 등 표시용 값을 준비합니다. 외부 영화 기록이 없으면 대체값을 사용합니다.
function selectedMeta() { if (!externalMovieId)
    return movies[selectedMovie]; const m = filmRecords.get(externalMovieId); return [m?.title || m?.original_title || '영화 정보', m?.original_title || m?.title || 'MOVIE', m?.release_date?.slice(0, 4) || '개봉년도 미확인', '#293b51', '#a5bbc5']; }
// [JS 안내] 선택된 영화의 포스터 HTML을 만듭니다. data-artwork는 이미지 조회 기능과 연결되므로 유지하세요.
function selectedPoster() { return externalMovieId ? `<div class="poster" data-artwork="${selectedId()}" style="--p1:#293b51;--p2:#a5bbc5"><b>${esc(selectedMeta()[1])}</b><small>POPCORN · MOVIE</small></div>` : poster(selectedMovie); }
// [JS 안내] 상세정보와 포스터 응답을 재사용하고 동시에 같은 요청이 여러 번 나가는 것을 막는 저장소입니다.
const detailCache = new Map(), artworkCache = new Map(), pendingArtwork = new Map();
// [JS 안내] URL이 HTTPS이며 허용된 호스트인지 검사합니다. 미리보기판은 로컬 샘플 이미지도 허용합니다. 주소 검증을 제거하지 마세요.
const cleanURL = (value, host) => { try {
    const u = new URL(value);
    return u.protocol === 'https:' && u.hostname === host ? u.href : '';
}
catch {
    return '';
} };
// [JS 안내] 영화 카드를 누르면 상세 화면으로 이동하는 링크를 만듭니다. 이 부분은 기존 TMDB 예시용이며 실제 KMRD 링크는 별도 함수에서 생성합니다.
const movieLink = (i, t, c = '') => `<a href="#detail?movie=${tmdbIds[i % movies.length]}" class="${c}">${t}</a>`;
// [JS 안내] 포스터 URL을 허용할 이미지 서버 목록입니다. 외부 도메인을 무조건 허용하지 마세요.
const posterHosts = new Set(['image.tmdb.org', 'm.media-amazon.com', 'images-na.ssl-images-amazon.com', 'ia.media-imdb.com', 'images-amazon.com', 'images-eu.ssl-images-amazon.com', 'images.imdb.com']);
// [JS 안내] 대체 포스터의 결과와 진행 중인 요청을 각각 보관합니다.
const fallbackCache = new Map(), pendingFallback = new Map();
// [JS 안내] 서버에서 받은 외부 API 설정 상태를 저장합니다. 비밀 API 키 자체를 여기에 넣지 마세요.
let configuredProviders = {};
// [JS 안내] 이미지 주소의 프로토콜·호스트·인증정보·포트 등을 검사하여 안전한 주소만 반환합니다. 미리보기판에는 로컬 이미지 예외가 있습니다.
function safePoster(value) { try {
    const text = String(value || '').trim();
    if (text.startsWith('/assets/uploads/') && !text.includes('..'))
        return text;
    const u = new URL(text);
    return u.protocol === 'https:' && posterHosts.has(u.hostname) && !u.username && !u.password && (!u.port || u.port === '443') ? u.href : '';
}
catch {
    return '';
} }
// [JS 안내] 서버의 HTTP 오류 번호를 사용자에게 안내할 한글 문구로 바꿉니다. 오류 문구 수정 위치입니다.
function apiMessage(e) { return ({ 503: 'TMDB 또는 OMDb 키를 .env에 등록해 주세요.', 429: 'API 요청 제한에 도달했습니다.', 404: '영화를 찾지 못했습니다.', 502: 'API 연결 또는 인증 오류입니다. 연결 상태를 확인하세요.' })[e.status] || '영화 정보 조회에 실패했습니다.'; }
// [JS 안내] API 요청 공통 함수입니다. popcornLoading.request가 통신 및 로딩 처리를 담당하므로 개별 fetch로 임의 교체하지 마세요.
async function apiGet(path, options) { return popcornLoading.request(path, options); }
// [JS 안내] 이미지 주소를 URL 인코딩하여 서버 이미지 프록시 요청 주소를 만듭니다.
function proxiedImage(url) { return '/api/images/proxy?url=' + encodeURIComponent(url); }
// [JS 안내] API 설정·연결 상태를 개발자 콘솔에 기록합니다. 일반 화면에는 이 문구를 직접 출력하지 않습니다.
function statusText(t) { console.debug('[POPCORN API]', t); }
// [JS 안내] 영화 포스터 요청 함수입니다. 저장된 결과를 먼저 사용하고 같은 ID의 중복 요청을 방지합니다.
function artworkFor(id) { if (artworkCache.has(id))
    return Promise.resolve(artworkCache.get(id)); if (!pendingArtwork.has(id)) {
    const req = apiGet('/api/movies/' + id + '/artwork').then(d => { if (d.poster_url)
        artworkCache.set(id, d); return d; }).finally(() => pendingArtwork.delete(id));
    pendingArtwork.set(id, req);
} return pendingArtwork.get(id); }
// [JS 안내] 기본 포스터 조회가 실패했을 때 대체 포스터 API를 호출하고 결과를 재사용합니다.
function fallbackFor(id) { if (fallbackCache.has(id))
    return Promise.resolve(fallbackCache.get(id)); if (!pendingFallback.has(id)) {
    const req = apiGet('/api/movies/' + id + '/poster-fallback').then(d => { if (d.poster_url)
        fallbackCache.set(id, d); return d; }).finally(() => pendingFallback.delete(id));
    pendingFallback.set(id, req);
} return pendingFallback.get(id); }
// [JS 안내] 포스터를 불러오지 못한 요소의 상태와 안내 문구를 설정합니다. data-poster-state는 검토 도구가 읽습니다.
function posterFailure(el) { el.dataset.posterState = 'unavailable'; el.title = '포스터를 불러오지 못했습니다. API 연결 또는 이미지 서버 상태를 확인해 주세요.'; }
// [JS 안내] 안전한 이미지 URL 확인, 대체 이미지 요청 및 실제 포스터 적용을 처리합니다. 화면에서 사라진 요소에는 적용하지 않습니다.
async function applyPoster(el, url, id, source) { if (el.querySelector('img') || !el.isConnected)
    return; const safe = safePoster(url); if (!safe) {
    if (configuredProviders.OMDb?.configured && source !== 'OMDb') {
        try {
            const d = await fallbackFor(id);
            if (d.poster_url && el.isConnected)
                return applyPoster(el, d.poster_url, id, 'OMDb');
        }
        catch { }
    }
    posterFailure(el);
    return;
} const im = new Image(); im.alt = ''; im.className = 'poster-image'; im.style.visibility = 'hidden'; im.onload = () => { if (el.isConnected) {
    im.style.visibility = '';
    el.classList.add('real-art');
    el.dataset.posterState = 'loaded';
    el.title = '포스터 제공: ' + (source || 'TMDB');
} }; let proxyTried = false; im.onerror = async () => { if (!el.isConnected)
    return; if (!proxyTried) {
    proxyTried = true;
    im.src = proxiedImage(safe);
    return;
} im.remove(); if (source !== 'OMDb' && configuredProviders.OMDb?.configured) {
    try {
        const d = await fallbackFor(id);
        if (d.poster_url && d.poster_url !== safe && el.isConnected)
            return applyPoster(el, d.poster_url, id, 'OMDb');
    }
    catch { }
} posterFailure(el); }; el.append(im); im.src = safe; }
// [JS 안내] 화면의 data-artwork 요소를 모아 포스터를 불러옵니다. 현재 화면 회차와 요청 결과를 비교하여 이전 화면의 응답을 방지합니다.
async function hydrateArtwork() { if (!apiAvailable)
    return; const epoch = renderEpoch; const nodes = [...document.querySelectorAll('[data-artwork]')]; const ids = [...new Set(nodes.map(n => +n.dataset.artwork))]; let next = 0, ok = 0, failed = 0, firstError = ""; async function worker() { while (next < ids.length && epoch === renderEpoch) {
    const id = ids[next++];
    try {
        let d = detailCache.get(id) || await artworkFor(id);
        if (epoch !== renderEpoch)
            return;
        for (const el of nodes.filter(n => +n.dataset.artwork === id)) {
            if (el.classList.contains('hero')) {
                const url = cleanURL(d.backdrop_url, 'image.tmdb.org');
                if (url) {
                    const im = new Image();
                    im.onload = () => { if (epoch === renderEpoch)
                        el.style.backgroundImage = `linear-gradient(90deg,#101116ee,#10111630),url("${im.src}")`; };
                    im.onerror = () => { im.onerror = null; im.src = proxiedImage(url); };
                    im.src = url;
                }
            }
            else
                applyPoster(el, d.poster_url, id, d.poster_source || d.field_sources?.poster_url || d.source);
        }
        ok++;
    }
    catch (e) {
        failed++;
        firstError ||= e.message;
        if (epoch === renderEpoch) {
            for (const el of nodes.filter(n => +n.dataset.artwork === id && !n.classList.contains('hero')))
                posterFailure(el);
        }
    }
} } await Promise.all([worker(), worker(), worker()]); if (epoch === renderEpoch && ids.length)
    statusText(`영화 API 응답 ${ok}/${ids.length} · 실패 ${failed} · 이미지 별도 확인${firstError ? " · " + firstError : ""}`); }
// [JS 안내] 기존 TMDB 영화 상세 조회 흐름입니다. KMRD ID가 있으면 별도 조회로 넘기며 상세·출연진·기본정보 화면에서만 실행합니다.
async function loadSelected() { if (kmrdMovieId)
    return; if (!['detail', 'credits', 'movie-info'].includes(screen))
    return; if (!apiAvailable) {
    movieError = 'TMDB 또는 OMDb 키를 .env에 등록한 후 서버를 다시 시작해 주세요.';
    if (apiAvailable === false) {
        show(screen, source, false);
    }
    return;
} const id = selectedId(), epoch = renderEpoch; if (detailCache.has(id)) {
    movieData = detailCache.get(id);
    movieError = '';
    return;
} try {
    const d = await apiGet('/api/movies/' + id);
    if (d.tmdb_id !== id)
        throw Error('ID mismatch');
    detailCache.set(id, d);
    if (epoch === renderEpoch) {
        movieData = d;
        movieError = '';
        statusText('영화 정보 제공: ' + d.source);
        show(screen, source, false);
    }
}
catch (e) {
    if (epoch === renderEpoch) {
        movieError = apiMessage(e);
        statusText(movieError);
        show(screen, source, false);
    }
} }
// [JS 안내] 선택 영화의 표시 제목을 안전한 문자열로 반환합니다.
function selectedTitle() { return esc(movieData?.title || selectedMeta()[0]); }
// [JS 안내] 기존 상세 화면 템플릿의 API 상태 및 오류 안내를 생성합니다. 실제 서비스의 최신 표시 방식은 kmrd-ui.js도 확인하세요.
function dataNote() { return `<p class="api-note" role="status">${movieData ? '영화 정보 제공: ' + esc(movieData.source || 'TMDB') + ' · 평점 및 관심목록은 UI 예시' : esc(movieError || '영화 정보를 불러오는 중입니다.')} ${movieError ? '<button class="btn small secondary" data-action="retry-api">다시 조회</button>' : ''}</p>`; }
// [JS 안내] 예시 인물과 대응하는 TMDB 인물 ID입니다. 회원 또는 KMRD 인물 PK와 다른 번호입니다.
const demoPersonIds = [10297, 1813, 83002, 525, 3895, 947];
// [JS 안내] 예시 인물 영문 이름입니다. 기존 예시 영화의 인물을 식별할 때 사용합니다.
const demoEnglishNames = ['Matthew McConaughey', 'Anne Hathaway', 'Jessica Chastain', 'Christopher Nolan', 'Michael Caine', 'Hans Zimmer'];
// [JS 안내] 인물 사진 조회 결과와 진행 중인 요청을 저장합니다.
const profileCache = new Map(), profilePending = new Map();
// [JS 안내] 사진이 없을 때 사용할 기본 사람 모양 SVG입니다. 이 모양만 바꾸려면 SVG 또는 관련 CSS를 확인하세요.
const profilePlaceholder = `<span class="profile-placeholder"><svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="10" r="6" fill="currentColor"/><path d="M4 30v-4a12 12 0 0 1 24 0v4z" fill="currentColor"/></svg><span>준비중</span></span>`;
// [JS 안내] 인물 사진 주소를 허용된 이미지 호스트와 비교해 검증합니다.
function safeProfile(value) { return cleanURL(value, 'image.tmdb.org') || cleanURL(value, 'upload.wikimedia.org'); }
// [JS 안내] 인물 이름, 역할, 프로필 주소와 식별 정보를 이용해 인물 카드 HTML을 생성합니다. 예시 영화에는 기존 ID 보정도 포함합니다.
function actualPerson(p, role) { let id = Number(p.tmdb_person_id); if (!id && selectedId() === 157336) {
    const k = demoEnglishNames.indexOf(p.name);
    if (k >= 0)
        id = demoPersonIds[k];
} const url = safeProfile(p.profile_url); return `<div class="person"><div class="avatar person-avatar" data-profile-id="${Number.isInteger(id) && id > 0 ? id : ''}" data-profile-url="${esc(url)}">${profilePlaceholder}</div><div class="person-label"><b>${esc(p.name || p.original_name || '이름 미상')}</b><br><small>${esc(role || '')}</small><small class="profile-credit"></small></div></div>`; }
// [JS 안내] 인물 사진 API를 요청합니다. 기본 조회와 대체 조회를 구분하여 캐시를 사용합니다.
function profileFor(id, fallback = false) { const key = id + ':' + fallback; if (profileCache.has(key))
    return Promise.resolve(profileCache.get(key)); if (!profilePending.has(key)) {
    const req = apiGet('/api/people/' + id + '/profile' + (fallback ? '?fallback=true' : '')).then(d => { if (d.profile_url)
        profileCache.set(key, d); return d; }).finally(() => profilePending.delete(key));
    profilePending.set(key, req);
} return profilePending.get(key); }
// [JS 안내] 검증된 인물 사진을 불러오고 성공한 경우 카드에 적용합니다. 이미지 로딩 및 출처 관련 처리를 유지하세요.
async function loadProfileImage(el, url, meta = {}) { const safe = safeProfile(url); if (!safe || !el.isConnected)
    return false; const img = await popcornLoading.image(safe, '인물 사진을 불러오는 중입니다.', () => el.isConnected); if (!img || !el.isConnected)
    return false; img.alt = ''; img.className = 'person-photo'; el.append(img); el.classList.add('has-photo'); const credit = el.parentElement.querySelector('.profile-credit'); if (credit && meta.source === 'Wikimedia Commons') {
    const a = document.createElement('a');
    a.textContent = '사진 출처 · ' + (meta.license || 'Commons');
    const href = cleanURL(meta.credit_url, 'commons.wikimedia.org');
    if (href) {
        a.href = href;
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        credit.replaceChildren(a);
    }
} return true; }
// [JS 안내] 인물 이미지 관찰자, 대기열, 동시에 실행되는 요청 수를 관리하는 변수입니다.
let profileObserver, profileQueue = [], profileWorkers = 0;
// [JS 안내] 인물 카드에 이미 사진 주소가 있으면 먼저 시도하고, 없으면 인물 ID를 사용해 조회합니다.
async function hydratePerson(el) { if (!el.isConnected)
    return; const id = Number(el.dataset.profileId), url = el.dataset.profileUrl; if (url && await loadProfileImage(el, url))
    return; if (!id || !el.isConnected)
    return; try {
    let d = await profileFor(id, !!url);
    if (await loadProfileImage(el, d.profile_url, d))
        return;
    if (d.source === 'TMDB') {
        d = await profileFor(id, true);
        await loadProfileImage(el, d.profile_url, d);
    }
}
catch { } }
// [JS 안내] 인물 사진 작업을 한 번에 최대 3개씩 처리합니다. 무제한으로 변경하면 요청량이 늘어날 수 있습니다.
function drainProfiles() { while (profileWorkers < 3 && profileQueue.length) {
    const el = profileQueue.shift();
    if (!el.isConnected)
        continue;
    profileWorkers++;
    hydratePerson(el).finally(() => { profileWorkers--; drainProfiles(); });
} }
// [JS 안내] 화면에 들어온 인물 카드부터 사진을 불러오도록 관찰합니다. IntersectionObserver 미지원 환경의 처리도 포함합니다.
function hydrateProfiles() { profileObserver?.disconnect(); profileQueue = []; const nodes = document.querySelectorAll('.person-avatar'); if ('IntersectionObserver' in window) {
    profileObserver = new IntersectionObserver(entries => { for (const e of entries)
        if (e.isIntersecting) {
            profileObserver.unobserve(e.target);
            profileQueue.push(e.target);
        } drainProfiles(); }, { rootMargin: '150px' });
    nodes.forEach(el => profileObserver.observe(el));
}
else {
    profileQueue.push(...nodes);
    drainProfiles();
} }
// [JS 안내] 출연진·감독·제작진 영역을 구성하는 기존 상세 템플릿입니다. all 값에 따라 더보기 여부가 달라집니다.
function creditList(all = false) { if (!movieData)
    return '<p class="muted">출연진 및 제작진 정보 미조회</p>'; const cast = movieData.cast || [], crew = movieData.crew || [], dirs = movieData.directors || []; const section = (h, items, role) => `<section>${heading(h)}<div class="grid people-list">${items.map(p => `<div class="panel">${actualPerson(p, role(p))}</div>`).join('') || '<p class="muted">정보 없음</p>'}</div></section>`; return all ? section('출연 배우', cast, p => p.character) + section('제작진', crew, p => p.job || p.department) : `<div class="grid detail-grid">${[...dirs.map(p => [p, '감독']), ...cast.slice(0, Math.max(0, 6 - dirs.length)).map(p => [p, p.character])].map(([p, r]) => `<div class="panel">${actualPerson(p, r)}</div>`).join('') || '<p class="muted">정보 없음</p>'}</div>`; }
// [JS 안내] 시안용 인물 이름과 직종 목록입니다. 실제 KMRD 인물 테이블을 수정하는 위치가 아닙니다.
const people = [['매튜 맥커너히', '배우'], ['앤 해서웨이', '배우'], ['제시카 차스테인', '배우'], ['크리스토퍼 놀란', '감독'], ['마이클 케인', '배우'], ['한스 짐머', '음악']];
