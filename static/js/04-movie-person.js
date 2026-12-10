/**
 * 영화 및 인물 화면·참여작·좋아요 (기존 렌더러)
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// [JS 안내] 메인 추천 영화·인기 영화·장르별 영화의 기존 시안 템플릿입니다. 실제 목록 생성은 kmrd-ui.js도 확인하세요.
function home() { return wrap(`<div class="hero" data-artwork="${tmdbIds[0]}"><div><span class="eyebrow">오늘의 추천 영화</span><h1>듄: 파트 2</h1><p>운명을 마주한 사막의 전사들. 새로운 세계의 이야기를 만나보세요.</p><div class="row" style="margin-top:24px">${movieLink(0, '상세정보 보기 ›', 'btn')}${btn('✦ AI 영화 추천', 'ai', 'purple')}</div></div>${poster(0)}</div>${popularCarousel()}${['SF', '드라마', '액션'].map((g, j) => `<section><div class="spread section-head"><h2>${g} 영화</h2><a href="#genre?g=${genres.indexOf(g)}">더보기 ›</a></div>${grid([[3, 2, 6, 7, 8], [4, 1, 9, 5, 10], [0, 2, 8, 10, 6]][j])}</section>`).join('')}`); }
// [JS 안내] 검색 화면의 검색 폼과 장르 안내를 만드는 기존 템플릿입니다.
function search() { return wrap(`${title('검색', '영화, 배우, 감독을 찾아보세요.')}<form class="search-large" data-form="search"><input placeholder="콘텐츠, 인물 검색" aria-label="검색어"><button class="btn">검색</button></form><section>${heading('최근 검색한 항목')}<div class="grid recent">${[0, 3].map(i => `<div class="recent-item">${poster(i)}<div>${movieLink(i, movies[i][0])}<br><small>${movies[i][2]}</small></div><button class="iconbtn" data-action="remove">×</button></div>`).join('')}${[3, 1].map(i => `<div class="recent-item">${person(i)}<button class="iconbtn" data-action="remove">×</button></div>`).join('')}</div></section><section class="panel">${heading('인기 검색어 TOP 10')}<div class="ranklist">${movies.slice(0, 10).map((m, i) => `<div class="rankline"><b>${i + 1}</b>${link('results', m[0])}</div>`).join('')}</div></section><section>${heading('영화 장르', 'genres')}${genreGrid(5)}</section>`); }
// v0.8 frontend-only: existing v0.7 API fallback uses verified cast IDs only.
// [JS 안내] 참여 영화 카드에 들어갈 포스터를 구성하고 이미지 주소를 검증합니다.
function castPoster(m) { const url = safePoster(m.poster_url); return `<div class="poster cast-poster" style="--p1:#293b51;--p2:#a5bbc5"><b>${esc(m.title || m.original_title)}</b><small>POPCORN · MOVIE</small>${url ? `<img class="poster-image" data-cast-image="${esc(url)}" alt="" loading="lazy">` : ''}</div>`; }
// [JS 안내] 기존 TMDB 출연 영화 카드 링크를 생성합니다. 실제 KMRD 참여작 링크와 구별합니다.
function castMovie(m, mini = false) { return `<a href="#detail?movie=${m.tmdb_id}" class="${mini ? '' : 'movie'}" title="${esc(m.title || m.original_title)}">${castPoster(m)}${mini ? '' : `<h3>${esc(m.title || m.original_title)}</h3><small>${esc(m.release_date?.slice(0, 4) || '개봉년도 미확인')}</small>`}</a>`; }
// [JS 안내] 참여 영화의 이미지 로딩 성공/실패 이벤트를 연결하여 이미지 표시 상태를 갱신합니다.
function hydrateCastImages(root = document) { root.querySelectorAll('[data-cast-image]').forEach(img => { const src = img.dataset.castImage; delete img.dataset.castImage; img.style.visibility = 'hidden'; img.onload = () => { img.style.visibility = ''; img.parentElement.classList.add('real-art'); }; let proxyTried = false; img.onerror = () => { if (!proxyTried && safePoster(src)) {
    proxyTried = true;
    img.src = proxiedImage(src);
}
else
    img.remove(); }; img.src = src; }); }
// [JS 안내] 영화 또는 인물 검색 결과의 예시 템플릿입니다. 실제 KMRD 검색 응답과 결과 구성은 kmrd-ui.js에서 확인하세요.
function results(isPerson) { return wrap(`${title('검색 결과', `“${esc(searchQuery || '영화')}” 검색 결과 · ${isPerson ? '예시 인물 목록' : '예시'}`)}<div class="tabs">${link('results', '콘텐츠', isPerson ? '' : 'active')}${link('person-results', '인물', isPerson ? 'active' : '')}</div>${isPerson ? `<div class="grid people-list">${people.map((_, i) => `<div class="panel person-row">${person(i)}<div class="person-film-slot" data-person-films="${i}"><small class="muted">KMRD 참여작 확인 중…</small></div></div>`).join('')}</div>` : grid(movies.map((_, i) => i), false, true) + `<div style="text-align:center">${action('더보기 ▾', 'more', 'secondary')}</div>`}`); }
// [JS 안내] 현재 인물 식별 정보, KMRD 영화·참여작 응답·오류·선택 필터 등을 기억하는 상태 변수입니다.
let clickedPerson = { id: String(demoPersonIds[0]), type: 'tmdb', name: people[0][0], role: people[0][1] }, kmrdMovieId = '', kmrdMovieData = null, kmrdMovieError = '', participationData = null, participationError = '', participationFilter = '전체', participationSort = 'desc';
// [JS 안내] 관심 인물의 브라우저 저장 키입니다. 실제 favorite_people 테이블 저장이 아닙니다.
const personFavoriteKey = 'popcorn.person.favorites.v103' + (popcornReview ? '.review' : '');
// [JS 안내] 관심 인물 배열을 브라우저에서 읽어 ID, 이름, ID 종류가 유효한 항목만 반환합니다.
function personFavorites() { try {
    const v = JSON.parse(localStorage.getItem(personFavoriteKey) || '[]');
    return Array.isArray(v) ? v.filter(p => p && typeof p.id === 'string' && typeof p.name === 'string' && ['tmdb', 'kmrd'].includes(p.type)) : [];
}
catch {
    return [];
} }
// [JS 안내] 인물 ID의 종류와 값을 합쳐 중복 판단용 키를 만듭니다. KMRD와 TMDB의 같은 숫자를 혼동하지 않습니다.
function personFavoriteId(p) { return p.type + ':' + p.id; }
// [JS 안내] 해당 인물이 관심 목록에 포함되어 있는지 검사합니다.
function isPersonFavorite(p) { return !!p.id && personFavorites().some(x => personFavoriteId(x) === personFavoriteId(p)); }
// [JS 안내] 브라우저의 관심 인물 목록에 추가하거나 삭제합니다. 팀의 회원별 관심 인물 저장 API와 연결할 때 이 흐름을 확인하세요.
function togglePersonFavorite(p) { if (!p.id)
    return toast('인물 식별 정보 확인 후 등록할 수 있습니다.'); try {
    const list = personFavorites();
    const found = isPersonFavorite(p);
    const out = found ? list.filter(x => personFavoriteId(x) !== personFavoriteId(p)) : [...list, { id: p.id, type: p.type, name: p.name, role: p.role || '', tmdb: p.tmdb || null }];
    localStorage.setItem(personFavoriteKey, JSON.stringify(out));
    toast(found ? '좋아하는 인물에서 삭제했습니다.' : '좋아하는 인물에 등록했습니다. (이 브라우저)');
    if (screen === 'person-films')
        renderParticipation();
    if (screen === 'favorite-people')
        renderSavedPeople();
}
catch {
    toast('브라우저 저장소에 저장하지 못했습니다.');
} }
// [JS 안내] 인물 이름, 역할, 고유 ID를 URL 쿼리에 넣어 참여 영화 페이지의 이동 주소를 만듭니다.
function personTarget(p) { const q = new URLSearchParams({ name: p.name || '이름 미상', role: p.role || '' }); if (p.id)
    q.set(p.type === 'kmrd' ? 'kmrd_person' : 'person', p.id); if (p.tmdb)
    q.set('profile', p.tmdb); return 'person-films?' + q.toString(); }
// [JS 안내] 인물 카드에 클릭·키보드 이동에 필요한 속성을 추가합니다. 팀 관리 영역 및 이미 처리한 카드는 제외합니다.
function enhancePersonCards() { document.querySelectorAll('.person').forEach(el => { if (backendOwned(el) || el.closest('.person-detail-head') || el.dataset.personCard === 'ready')
    return; const av = el.querySelector('.person-avatar'), label = el.querySelector('.person-label'); if (!av || !label)
    return; const name = label.querySelector('b')?.textContent?.trim() || ''; if (!name)
    return; const tmdb = av.dataset.profileId || '', kmrd = av.dataset.kmrdPersonId || ''; el.dataset.personCard = 'ready'; el.dataset.personTarget = personTarget({ id: kmrd || tmdb, type: kmrd ? 'kmrd' : 'tmdb', name, role: label.querySelector('small')?.textContent || '', tmdb }); el.tabIndex = 0; el.setAttribute('role', 'link'); el.setAttribute('aria-label', name + ' 참여 영화 보기'); }); }
// [JS 안내] 인물 카드의 이동 주소가 있으면 참여 영화 페이지로 이동합니다.
function openPersonCard(el) { if (el?.dataset.personTarget)
    navigate(el.dataset.personTarget); }
// [JS 안내] KMRD 인물 카드의 이름, 역할, 프로필 사진, 고유 ID를 HTML에 표시합니다.
function catalogPerson(p, role = '') { const id = Number(p.tmdb_person_id); const profile = safeProfile(p.profile_url); return `<div class="person"><div class="avatar person-avatar" data-kmrd-person-id="${esc(p.kmrd_person_id || '')}" data-profile-id="${Number.isInteger(id) && id > 0 ? id : ''}" data-profile-url="${esc(profile)}">${profilePlaceholder}</div><div class="person-label"><b>${esc(p.name)}</b><br><small>${esc(role)}</small><small class="profile-credit"></small></div></div>`; }
// [JS 안내] 인물 참여 영화 API에 전달할 person_id와 id_type 쿼리 문자열을 만듭니다.
function participationQuery(p) { return new URLSearchParams({ person_id: p.id, id_type: p.type }).toString(); }
// [JS 안내] 인물 참여작 조회 API를 호출하고 KMRD 응답 구조를 확인합니다. 외부 API 영화로 임의 대체하지 않습니다.
async function fetchParticipation(p) { if (!p.id)
    throw Error('인물 고유 ID 확인이 필요합니다.'); const d = await apiGet('/api/catalog/person-movies?' + participationQuery(p)); if (d.source !== 'KMRD' || !Array.isArray(d.movies) || !d.person)
    throw Error('KMRD 응답을 확인할 수 없습니다.'); return d; }
// [JS 안내] 참여 영화 카드의 제목·포스터·평점과 상세 링크를 구성합니다. 상세 주소의 실제 키는 kmrd_movie입니다.
function participationFilm(m, mini = false) { const id = Number(m.tmdb_id); const artwork = Number.isInteger(id) && id > 0 ? ` data-artwork="${id}"` : ''; return `<a href="${esc(pageURL('detail?' + new URLSearchParams({ kmrd_movie: m.kmrd_movie_id })))}" class="${mini ? '' : 'movie'}" title="${esc(m.title)}"><div class="poster"${artwork} style="--p1:#293b51;--p2:#a5bbc5"><b>${esc(m.title)}</b><small>POPCORN · MOVIE</small></div>${mini ? '' : `<h3>${esc(m.title)}</h3><small>${esc(m.year || '개봉연도 미확인')}</small><small class="participation-role">${esc((m.roles || []).map(r => r.role ? `${r.category} · ${r.role}` : r.category).join(' / '))}</small>`}</a>`; }
// [JS 안내] 현재 인물 식별 정보를 KMRD 인물 카드 형식으로 변환합니다.
function participationCard(p) { return catalogPerson({ name: p.name, kmrd_person_id: p.type === 'kmrd' ? p.id : '', tmdb_person_id: p.type === 'tmdb' ? Number(p.id) : Number(p.tmdb), profile_url: p.profile_url }, p.role || ''); }
// [JS 안내] 인물 참여 영화 본문의 초기 출력 영역을 만듭니다. 최신 중앙 로딩 및 역할 확인은 kmrd-ui.js를 확인하세요.
function filmographyPage() { return wrap(`<div id="participation-content" class="stack"><p class="muted">인물 참여작을 확인하는 중입니다.</p></div>`); }
// [JS 안내] 참여 영화 조회 결과와 인물 정보·역할 필터·관심 상태를 화면에 반영하는 기존 렌더링 함수입니다.
function renderParticipation() { const el = $('#participation-content'); if (!el)
    return; const p = participationData?.person; const identity = p ? { id: p.kmrd_person_id, type: 'kmrd', name: p.name, role: clickedPerson.role, tmdb: p.tmdb_person_id } : clickedPerson; const categories = ['전체', '출연', '감독', '각본', '제작', '기타']; let list = (participationData?.movies || []).filter(m => participationFilter === '전체' || (m.roles || []).some(r => r.category === participationFilter)); list.sort((a, b) => { const ay = Number(a.year) || 0, by = Number(b.year) || 0; if (!ay !== !by)
    return ay ? -1 : 1; return (participationSort === 'desc' ? by - ay : ay - by) || a.title.localeCompare(b.title, 'ko'); }); el.innerHTML = `<div class="panel person-detail-head"><div>${participationCard(identity)}${p?.original_name ? `<small class="muted">${esc(p.original_name)}</small>` : ''}</div><button type="button" class="btn secondary" id="person-favorite" ${p ? '' : 'disabled'}>${isPersonFavorite(identity) ? '♥ 좋아하는 인물 해제' : '♡ 좋아하는 인물 추가'}</button></div><div class="spread participation-controls"><h2>참여 영화</h2><label>정렬 <select id="participation-sort"><option value="desc" ${participationSort === 'desc' ? 'selected' : ''}>최신순</option><option value="asc" ${participationSort === 'asc' ? 'selected' : ''}>오래된순</option></select></label></div><div class="tabs participation-tabs" aria-label="참여 역할">${categories.map(c => `<button type="button" class="btn small ${participationFilter === c ? '' : 'secondary'}" data-participation-filter="${c}" aria-pressed="${participationFilter === c}">${c}</button>`).join('')}</div>${participationError ? `<div class="panel" role="status"><h3>참여 영화 연동 대기</h3><p class="muted">${esc(participationError)}</p><p class="muted">KMRD 캐스팅에 연결된 영화만 표시합니다. 외부 API 출연작을 임의 추가하지 않습니다.</p></div>` : participationData ? `<p class="muted">KMRD · ${list.length}편</p>${list.length ? `<div class="grid movies six">${list.map(m => participationFilm(m)).join('')}</div>` : '<div class="panel muted">해당 역할의 확인된 참여 영화가 없습니다.</div>'}` : '<p class="muted" role="status">KMRD 참여작 확인 중…</p>'}<div><button type="button" class="btn secondary" id="person-back">이전 화면</button> ${btn('인물 검색', 'person-results', 'secondary')}</div>`; el.querySelector('#person-favorite').onclick = () => togglePersonFavorite(identity); el.querySelector('#person-back').onclick = () => { if (document.referrer && new URL(document.referrer).origin === location.origin)
    history.back();
else
    navigate('person-results'); }; el.querySelector('#participation-sort').onchange = e => { participationSort = e.target.value; renderParticipation(); }; el.querySelectorAll('[data-participation-filter]').forEach(b => b.onclick = () => { participationFilter = b.dataset.participationFilter; renderParticipation(); }); rewriteLinks(el); hydrateProfiles(); hydrateArtwork(); }
// [JS 안내] 좋아하는 배우 페이지에서 브라우저 저장 목록을 표시합니다. 팀 관리 영역은 덮어쓰지 않습니다.
function renderSavedPeople() { if (screen !== 'favorite-people')
    return; const gridEl = $('#app main .grid.people-list'); if (!gridEl || backendOwned(gridEl))
    return; const list = personFavorites(); gridEl.innerHTML = list.length ? list.map((p, i) => `<div class="panel" style="padding:12px">${participationCard(p)}<div class="row" style="margin-top:12px"><a class="btn small secondary" href="${esc(pageURL(personTarget(p)))}">바로가기</a><button class="btn small danger" data-remove-person="${i}">삭제하기</button></div></div>`).join('') : '<p class="muted">등록한 인물이 없습니다. 인물 참여 영화 화면에서 등록할 수 있습니다.</p>'; gridEl.querySelectorAll('[data-remove-person]').forEach(b => b.onclick = () => togglePersonFavorite(list[Number(b.dataset.removePerson)])); enhancePersonCards(); hydrateProfiles(); }
// [JS 안내] 인물 참여작을 비동기로 조회하고 현재 화면 회차가 일치할 때만 결과나 오류를 반영합니다. 최신 서비스 흐름은 kmrd-ui.js도 확인하세요.
async function hydrateFilmography() { if (screen === 'person-films') {
    const epoch = renderEpoch;
    renderParticipation();
    if (participationData || participationError)
        return;
    try {
        const d = await fetchParticipation(clickedPerson);
        if (epoch !== renderEpoch)
            return;
        participationData = d;
    }
    catch (e) {
        if (epoch !== renderEpoch)
            return;
        participationError = e.status === 503 ? 'KMRD 조회 모듈이 아직 연결되지 않았습니다.' : e.status === 404 ? 'KMRD에서 이 인물의 식별 정보를 확인하지 못했습니다.' : e.message || '참여작을 조회하지 못했습니다.';
    }
    renderParticipation();
    return;
} if (screen !== 'person-results')
    return; const epoch = renderEpoch; await Promise.all([...document.querySelectorAll('[data-person-films]')].map(async (el) => { const i = Number(el.dataset.personFilms); const id = demoPersonIds[i]; if (!id)
    return; try {
    const d = await fetchParticipation({ id: String(id), type: 'tmdb' });
    if (epoch !== renderEpoch || !el.isConnected)
        return;
    const films = d.movies;
    el.innerHTML = films.length ? `<div class="mini">${films.slice(0, 3).map(m => participationFilm(m, true)).join('')}</div>${films.length > 3 ? link(personTarget({ id: String(id), type: 'tmdb', name: people[i][0], role: people[i][1] }), '더보기 ›', 'muted') : ''}<small class="film-scope">KMRD 참여작 ${films.length}편</small>` : '<small class="muted">확인된 KMRD 참여작 없음</small>';
}
catch (e) {
    if (epoch !== renderEpoch || !el.isConnected)
        return;
    el.innerHTML = '<small class="muted">KMRD 참여작 연동 대기</small>';
} rewriteLinks(el); hydrateArtwork(); })); }
// [JS 안내] KMRD 영화 상세 화면의 기존 템플릿입니다. 실제 영화 ID와 관련 인물/장르 정보 등을 사용합니다.
function renderKmrdMovie() { const d = kmrdMovieData; if (!d)
    return wrap(`<div class="panel"><h1>영화 상세정보</h1><p class="muted">${esc(kmrdMovieError || 'KMRD 영화 정보를 불러오는 중…')}</p></div>`); const id = Number(d.tmdb_id), art = id > 0 ? ` data-artwork="${id}"` : ''; const trailer = cleanURL(d.trailers?.[0]?.url, 'www.youtube.com'); return wrap(`<div class="hero"${art}><div><span class="eyebrow">KMRD · MOVIE DETAIL</span><h1>${esc(d.title)}</h1><p>${[d.original_title, d.year, d.grade, ...(d.genres || [])].filter(Boolean).map(esc).join(' · ')}</p><p>${esc(d.overview || '줄거리 정보 미확인')}</p></div></div><div class="detail"><div class="poster"${art} style="--p1:#293b51;--p2:#a5bbc5"><b>${esc(d.title)}</b><small>POPCORN · MOVIE</small></div><div class="stack"><h2>${esc(d.title)}</h2><p class="muted">KMRD 영화 · 평점 및 추천 연동 대기</p>${trailer ? `<a class="btn secondary" href="${esc(trailer)}" target="_blank" rel="noopener noreferrer">▷ 예고편</a>` : '<p class="muted">예고편 정보 없음</p>'}</div></div><section><h2>출연 / 제작</h2><div class="grid detail-grid">${(d.people || []).map(p => `<div class="panel">${catalogPerson(p, (p.roles || []).map(r => r.role ? `${r.category} · ${r.role}` : r.category).join(' / '))}</div>`).join('') || '<p class="muted">확인된 KMRD 인물 정보 없음</p>'}</div></section>`); }
// [JS 안내] KMRD 영화 상세 API를 movie_id 쿼리로 요청합니다. 화면 이동 주소의 kmrd_movie와 API의 movie_id를 구별하세요.
async function loadKmrdMovie() { if (screen !== 'detail' || !kmrdMovieId || kmrdMovieData || kmrdMovieError)
    return; const epoch = renderEpoch; try {
    const d = await apiGet('/api/catalog/movie?' + new URLSearchParams({ movie_id: kmrdMovieId }));
    if (epoch !== renderEpoch)
        return;
    if (d.source !== 'KMRD' || d.kmrd_movie_id !== kmrdMovieId)
        throw Error('KMRD 영화 식별자 불일치');
    kmrdMovieData = d;
}
catch (e) {
    if (epoch !== renderEpoch)
        return;
    kmrdMovieError = e.message || 'KMRD 연동 대기';
} show(screen, source, false); }
// [JS 안내] 상세 화면 렌더링을 KMRD와 기존 TMDB 조회로 분기합니다. 실제 줄거리 3줄 표시와 예고편 UI는 kmrd-ui.js를 확인하세요.
function detail() { if (kmrdMovieId)
    return renderKmrdMovie(); const d = movieData, m = selectedMeta(), id = selectedId(); const facts = d ? [d.original_title, d.release_date?.slice(0, 4), ...(d.production_countries || []).map(c => c.name), ...(d.genres || []), d.runtime_minutes ? d.runtime_minutes + '분' : null].filter(Boolean).map(esc).join(' · ') : esc(m[2]); const trailer = cleanURL(d?.trailers?.[0]?.url, 'www.youtube.com'); return wrap(`<div class="hero" data-artwork="${id}"><div><span class="eyebrow">MOVIE DETAIL</span><h1>${selectedTitle()}</h1><p>${facts}</p>${document.body.dataset.screenId === 'detail' ? overviewMarkup((d?.overview || '줄거리 정보 미확인') + (d?.overview_language === 'en-US' ? ' (영문)' : '')) : `<p style="margin-top:16px">${esc(d?.overview || '줄거리 정보 미확인')}${d?.overview_language === 'en-US' ? ' (영문)' : ''}</p>`}</div></div>${dataNote()}<div class="detail"><div>${selectedPoster()}</div><div class="stack"><div class="spread"><div><small>평균 평점 (예시)</small><h1 class="gold">★ 4.5 <small style="font-size:16px">/ 5.0</small></h1></div>${action(saved ? '✓ 관심 등록됨' : '＋ 관심목록 추가', 'save', 'secondary')}</div><div class="panel"><h3>나의 평점 (예시)</h3><div class="stars">${[1, 2, 3, 4, 5].map(i => `<button class="star ${i > rating ? 'off' : ''}" data-action="star:${i}" aria-label="${i}점">★</button>`).join('')}<b>${rating}.0</b></div></div><div class="row">${btn('상세정보', 'movie-info', 'secondary')}${trailer ? `<a class="btn secondary" href="${esc(trailer)}" target="_blank" rel="noopener noreferrer">▷ 예고편</a>` : '<span class="btn secondary" aria-disabled="true">예고편 정보 없음</span>'}</div><small>관람등급: KMRD DB 연동 전 · 미확인</small></div></div><section>${heading('출연 / 제작', 'credits')}${creditList()}</section>`); }
// [JS 안내] 기존 영화 기본정보 템플릿입니다. 장르, 감독, 배우 등 표시 항목을 구성합니다. 실제 데이터 출력 함수도 함께 확인하세요.
function movieInfo() { const d = movieData; const vals = [['장르', d?.genres?.join(' / ')], ['감독', d?.directors?.map(p => p.name).join(', ')], ['출연 배우', d?.cast?.slice(0, 8).map(p => p.name).join(', ')], ['평점', '★★★★☆ 4.0 (예시)'], ['개봉년도', d?.release_date?.slice(0, 4) || selectedMeta()[2].slice(0, 4)], ['국가', d?.production_countries?.map(c => c.name).join(', ')], ['상영시간', d?.runtime_minutes ? d.runtime_minutes + '분' : null], ['관람등급', 'KMRD DB 연동 전']]; return wrap(`${title(selectedTitle(), '영화 기본정보')}${dataNote()}<div class="panel">${vals.map(([a, b]) => `<div class="facts"><b>${a}</b><span>${esc(b || '미확인')}</span></div>`).join('')}</div>${btn('돌아가기', 'detail', 'secondary')}`); }
