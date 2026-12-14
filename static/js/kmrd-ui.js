/* UI review is a display mode, not an authentication boundary. */
const popcornReview = (() => { if (window.popcornStaticPreview)
    return true; try {
    return parent !== window && parent.location.origin === location.origin && /\/(?:test(?:\.html)?)(?:\/)?$/.test(parent.location.pathname);
}
catch {
    return false;
} })();
const backendOwned = el => !!el?.closest?.('[data-backend-owned]');
const reviewText = (detail, normal = '') => popcornReview ? detail : normal;
function prepareReviewFixtures() {
    if (popcornReview) {
        document.querySelectorAll('[data-review-text]').forEach(el => el.textContent = el.dataset.reviewText);
        document.querySelectorAll('[data-review-value]').forEach(el => { el.value = el.dataset.reviewValue; el.defaultValue = el.dataset.reviewValue; });
    }
    else {
        document.querySelectorAll('[data-review-only]').forEach(el => el.remove());
        document.querySelectorAll('[data-review-text],[data-review-value]').forEach(el => { delete el.dataset.reviewText; delete el.dataset.reviewValue; });
    }
}
/* Existing POPCORN loading popup, shared across service pages. */
const popcornLoading = (() => {
    const jobs = new Map();
    let serial = 0, closeTimer = 0, pop = null;
    function sync() {
        if (!jobs.size || !document.body)
            return;
        if (!pop) {
            pop = document.createElement('div');
            pop.id = 'popcorn-api-loading';
            pop.className = 'overlay';
            pop.innerHTML = '<div class="panel empty" tabindex="-1" role="dialog" aria-modal="true" aria-label="정보 로딩"><div><div class="spinner" aria-hidden="true"></div><p role="status" aria-live="polite" data-loading-message></p></div></div>';
            document.body.append(pop);
        }
        const labels = [...new Set(jobs.values())];
        const message = labels.length === 1 ? labels[0] : '영화 및 관련 정보를 불러오는 중입니다.';
        const text = pop.querySelector('[data-loading-message]');
        if (text.textContent !== message)
            text.textContent = message;
        syncPopupLock();
    }
    function begin(label) { const id = ++serial; jobs.set(id, label); clearTimeout(closeTimer); sync(); let ended = false; return () => { if (ended)
        return; ended = true; jobs.delete(id); if (jobs.size)
        sync();
    else {
        clearTimeout(closeTimer);
        closeTimer = setTimeout(() => { if (jobs.size)
            return; pop?.remove(); pop = null; syncPopupLock(); }, 180);
    } }; }
    function label(path) { if (path.includes('person-roles'))
        return '참여 영화 역할을 확인하는 중입니다.'; if (path.includes('profile'))
        return '인물 사진을 불러오는 중입니다.'; if (path.includes('artwork') || path.includes('poster'))
        return '영화 포스터 및 이미지를 불러오는 중입니다.'; if (path.includes('/catalog/movie?') || /\/api\/movies\/\d+$/.test(path))
        return '영화 상세정보를 불러오는 중입니다.'; if (path.includes('person-movies'))
        return '인물 참여 영화를 불러오는 중입니다.'; return '영화 목록 및 정보를 불러오는 중입니다.'; }
    async function request(path, options = {}) { const done = () => { }; const controller = new AbortController(); const timer = setTimeout(() => controller.abort(), Math.min(60000, Math.max(1, options.timeout || 60000))); try {
        const r = await (window.popcornPreviewFetch || fetch)(path, { cache: 'no-store', headers: { Accept: 'application/json' }, signal: controller.signal });
        if (!r.ok) {
            const body = await r.json().catch(() => null);
            const e = new Error(typeof body?.detail === 'string' ? body.detail : 'HTTP ' + r.status);
            e.status = r.status;
            throw e;
        }
        return await r.json();
    }
    catch (e) {
        if (controller.signal.aborted)
            throw Error('정보 조회 시간이 초과되었습니다. 다시 시도해 주세요.');
        throw e;
    }
    finally {
        clearTimeout(timer);
        done();
    } }
    // Includes direct image load and proxy retry. Always resolves on error/timeout.
    function image(url, label, valid = () => true) { const done = () => { }; return new Promise(resolve => { const im = new Image(); let timer = 0, settled = false; function finish(result) { if (settled)
        return; settled = true; clearTimeout(timer); im.onload = im.onerror = null; done(); resolve(result); } function attempt(src, retry) { if (!valid())
        return finish(null); clearTimeout(timer); const fail = () => { if (settled)
        return; clearTimeout(timer); im.onload = im.onerror = null; if (!retry && valid() && /^https:\/\//.test(url))
        attempt(proxiedImage(url), true);
    else
        finish(null); }; im.onload = () => finish(valid() ? im : null); im.onerror = fail; timer = setTimeout(fail, 12000); im.src = src; } attempt(url, false); }); }
    // A single page operation owns the popup. The time cap prevents an unusable page on slow providers.
    function batch(label = '페이지 정보를 불러오는 중입니다.') { const done = begin(label); const limit = setTimeout(done, 90000); return () => { clearTimeout(limit); done(); }; }
    return { begin, batch, request, image };
})();
/* [학습: 영화 백엔드 연결 순서]
 * 1. load()가 현재 페이지와 URL 검색 조건을 확인합니다.
 * 2. apiGet() → popcornLoading.request()가 HTTP GET을 보냅니다.
 * 3. JSON 응답 source, ID를 검사한 뒤 state에 저장합니다.
 * 4. paint()가 page별 HTML을 만들고 setBody()가 main을 교체합니다.
 * 5. refresh()가 링크, 포스터, 인물, 장르 이벤트를 갱신합니다.
 * 서버의 응답 필드는 docs/API_CONTRACT.md 참고. 실제 DB 없이 성공 응답을 만들지 않습니다.
 */
/* Read-only KMRD UI adapter. The six CSV files stay on the server. */
function installKMRD() {
    const managed = new Set(['home', 'loading', 'search', 'genres', 'genre', 'results', 'person-results', 'detail', 'credits', 'movie-info', 'person-films', 'admin-movies']);
    const oldShow = show, oldResponsive = responsiveMenus, oldHydrate = hydrateArtwork, oldPersonHydrate = hydratePerson;
    const oldPosterFailure = posterFailure;
    posterFailure = function (el) { oldPosterFailure(el); if (el.classList.contains('poster') && !el.querySelector('.poster-placeholder'))
        el.insertAdjacentHTML('beforeend', '<span class="poster-placeholder">준비중</span>'); };
    let state = null, error = '', pending = false, generation = 0, lastRefresh = Promise.resolve(), legacyInitial = true, adminTask = Promise.resolve();
    const artwork = new Map(), artTasks = new WeakMap(), profileTasks = new WeakMap(), genreTasks = new Map();
    // Bounded queues eagerly accept every card, not just the visible viewport.
    function pool(limit) { let active = 0; const queue = []; function drain() { while (active < limit && queue.length) {
        const [task, resolve] = queue.shift();
        active++;
        Promise.resolve().then(task).catch(() => { }).finally(() => { active--; resolve(); drain(); });
    } } return task => new Promise(resolve => { queue.push([task, resolve]); drain(); }); }
    const artPool = pool(3), profilePool = pool(3);
    function tracked(nodes, tasks, worker, run) { return Promise.allSettled(nodes.map(el => { if (!tasks.has(el))
        tasks.set(el, run(() => el.isConnected ? worker(el) : undefined)); return tasks.get(el); })); }
    const qs = new URLSearchParams(location.search);
    const genreArt = ['액션', '드라마', 'SF', '멜로/로맨스', '스릴러', '코미디', '공포', '판타지', '애니메이션', '모험', '범죄', '미스터리', '가족', '다큐멘터리', '음악', '전쟁', '역사', '서부', '스포츠', '기타', '에로', '실험', '뮤지컬', '공연실황', '서스펜스', '느와르', '무협', '서사', '블랙코미디', '컬트'];
    const url = (s, params = {}) => pageURL(s + '?' + new URLSearchParams(params));
    const movieUrl = (m, s = 'detail') => url(s, { kmrd_movie: m.kmrd_movie_id });
    const personUrl = p => url('person-films', { kmrd_person: p.kmrd_person_id, name: p.name });
    const main = () => document.querySelector('#app main');
    const devNote = (t, normal = '') => popcornReview ? note(t) : normal ? note(normal) : '';
    const note = t => `<div class="panel muted" role="status">${esc(t)}</div>`;
    const ratingText = m => m.rating_count ? `★ ${Number(m.rating_average).toFixed(2)}/10 · ${Number(m.rating_count).toLocaleString()}건` : '평점 없음';
    const art = (m, rank = 0) => `<div class="poster" data-kmrd-art="${esc(m.kmrd_movie_id)}" style="--p1:#293b51;--p2:#5c718c">${rank ? `<span class="rank">${rank}</span>` : ''}<span class="poster-placeholder"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 3v18M17 3v18M3 8h4m-4 8h4M17 8h4m-4 8h4"/></svg><span>준비중</span></span></div>`;
    const card = (m, rank = 0, mini = false) => `<a href="${esc(movieUrl(m))}" class="${mini ? '' : 'movie'}" title="${esc(m.title)}">${art(m, rank)}${mini ? '' : `<h3>${esc(m.title)}</h3><small>${esc([m.year, ...(m.genres || [])].filter(Boolean).join(' · '))}</small><small class="gold" style="display:block">${esc(ratingText(m))}</small>${m.roles?.length ? `<small>${esc(m.roles.map(r => [r.category, r.role].filter(Boolean).join(' · ')).join(' / '))}</small>` : ''}`}</a>`;
    const cards = (items) => `<div class="grid movies six" data-mobile-six="1">${items.map(m => card(m)).join('')}</div>`;
    const genreLink = g => url('genre', { genre: g });
    const genreCards = (items, n = items.length) => `<div class="grid genres kmrd-genres ${n === items.length ? 'all-genres' : ''}" data-mobile-six="1">${items.slice(0, n).map(g => { const i = genreArt.indexOf(g); return `<a href="${esc(genreLink(g))}" class="genre" style="--tone:#47365c;${i >= 0 ? `--genre-art:url('${window.popcornAssetBase}genres/${i}.webp')` : ''}">${esc(g)}</a>`; }).join('')}</div>`;
    const paging = (d) => `<div class="row" style="justify-content:center"><button class="btn secondary" data-kpage="${d.page - 1}" ${d.page <= 1 ? 'disabled' : ''}>‹ 이전</button><small>${d.page} / ${Math.max(1, Math.ceil(d.total / d.page_size))}</small><button class="btn secondary" data-kpage="${d.page + 1}" ${d.page * d.page_size >= d.total ? 'disabled' : ''}>다음 ›</button></div>`;
    const readGenreState = (params) => ({ genres: [...new Set(params.getAll('genre').filter(Boolean))].slice(0, 3), page: Math.min(100000, Math.max(1, Math.floor(Number(params.get('page')) || 1))) });
    const initialList = readGenreState(qs);
    let selected = initialList.genres, page = initialList.page, ppage = 1, roleFilter = '전체', sort = 'desc', roleBusy = false, roleChecked = 0, roleMessage = '';
    // Persist genre selection and pagination in the actual history entry, not just memory.
    function recordGenreState() {
        if (CURRENT_PAGE !== 'genre' || location.protocol === 'file:')
            return;
        const target = new URL(location.href);
        target.searchParams.delete('genre');
        selected.forEach(g => target.searchParams.append('genre', g));
        if (page > 1)
            target.searchParams.set('page', String(page));
        else
            target.searchParams.delete('page');
        if (target.href !== location.href)
            history.pushState(null, '', target.href);
    }
    window.addEventListener('popstate', () => {
        if (CURRENT_PAGE !== 'genre')
            return;
        const restored = readGenreState(new URLSearchParams(location.search));
        if (restored.page === page && JSON.stringify(restored.genres) === JSON.stringify(selected))
            return;
        selected = restored.genres;
        page = restored.page;
        load();
    });
    function cleanDemo() {
        if (CURRENT_PAGE === 'admin') {
            const k = [...document.querySelectorAll('.kpi')].find(e => e.textContent.includes('현재 보유 영화'));
            if (k && !backendOwned(k) && !k.dataset.kmrd) {
                k.dataset.kmrd = '1';
                k.querySelector('strong').textContent = '조회 중';
                adminTask = apiGet('/api/catalog/home').then(d => k.querySelector('strong').textContent = d.movie_count.toLocaleString() + '편').catch(() => k.querySelector('strong').textContent = reviewText('미연결', '—'));
            }
        }
    }
    responsiveMenus = function () { if (managed.has(CURRENT_PAGE)) {
        document.body.classList.toggle('compact-ui', compactMode());
        rewriteLinks();
    }
    else
        oldResponsive(); };
    // Never request artwork from an old TMDB demo card. Only KMRD IDs are used.
    hydrateArtwork = function () {
        if (!apiAvailable || location.protocol === 'file:') {
            if (apiAvailable === false || location.protocol === 'file:')
                document.querySelectorAll('.poster[data-kmrd-art]').forEach(posterFailure);
            return Promise.resolve();
        }
        const nodes = [...document.querySelectorAll('[data-kmrd-art]')].filter(el => !el.dataset.posterState);
        return tracked(nodes, artTasks, async (el) => {
            try {
                const id = el.dataset.kmrdArt;
                let p = artwork.get(id);
                if (!p) {
                    p = apiGet('/api/catalog/artwork?' + new URLSearchParams({ movie_id: id })).catch(() => ({}));
                    artwork.set(id, p);
                }
                const d = await p;
                if (!el.isConnected)
                    return;
                if (el.classList.contains('hero')) {
                    const b = cleanURL(d.backdrop_url, 'image.tmdb.org');
                    const im = b ? await popcornLoading.image(b, '영화 배경 이미지를 불러오는 중입니다.', () => el.isConnected) : null;
                    if (!el.isConnected)
                        return;
                    if (im)
                        el.style.backgroundImage = `linear-gradient(90deg,#101116ee,#10111630),url("${im.src}")`;
                    el.dataset.posterState = im ? 'loaded' : 'unavailable';
                    return;
                }
                const safe = safePoster(d.poster_url);
                const im = safe ? await popcornLoading.image(safe, '영화 포스터를 불러오는 중입니다.', () => el.isConnected) : null;
                if (!el.isConnected)
                    return;
                if (!im) {
                    posterFailure(el);
                    return;
                }
                im.alt = '';
                im.className = 'poster-image';
                el.append(im);
                el.classList.add('real-art');
                el.dataset.posterState = 'loaded';
                if (popcornReview)
                    el.title = '포스터 제공: ' + (d.poster_source || '외부 API');
                else
                    el.removeAttribute('title');
            }
            catch {
                if (el.isConnected)
                    posterFailure(el);
            }
        }, artPool);
    };
    const personPics = new Map(), personWorking = new WeakSet();
    hydratePerson = async function (el) {
        if (el.classList.contains('has-photo') || personWorking.has(el) || !el.isConnected)
            return;
        const id = el.dataset.kmrdPersonId;
        if (!el.dataset.profileId && !el.dataset.profileUrl && (!id || !apiAvailable))
            return;
        personWorking.add(el);
        try {
            if (el.dataset.profileId || el.dataset.profileUrl)
                return await oldPersonHydrate(el);
            if (!personPics.has(id))
                personPics.set(id, apiGet('/api/catalog/person-profile?' + new URLSearchParams({ person_id: id })).catch(() => ({})));
            const d = await personPics.get(id);
            if (d.profile_url && el.isConnected)
                await loadProfileImage(el, d.profile_url, d);
        }
        finally {
            personWorking.delete(el);
        }
    };
    // Replace the inherited intersection observer even on legacy/member UI pages.
    hydrateProfiles = function () { return tracked([...document.querySelectorAll('.person-avatar')].filter(el => !el.classList.contains('has-photo') && !el.closest('[data-review-only]')), profileTasks, hydratePerson, profilePool); };
    function hydrateGenres() { return Promise.allSettled([...document.querySelectorAll('.genre')].map(el => { const value = el.style.getPropertyValue('--genre-art'); const match = value.match(/url\(['"]?([^'")]+)['"]?\)/); if (!match)
        return Promise.resolve(); const src = match[1]; if (!genreTasks.has(src))
        genreTasks.set(src, popcornLoading.image(src, '장르 이미지를 불러오는 중입니다.')); return genreTasks.get(src); })); }
    function refresh() { rewriteLinks(); responsiveMenus(); syncPopupLock(); syncUserAvatar(); enhancePersonCards(); initPopular(); return Promise.allSettled([hydrateProfiles(), hydrateArtwork(), hydrateGenres()]); }
    // [학습] main 내부를 교체합니다. Jinja 렌더링으로 전환할 때 data-backend-owned와 함께 확인하세요.
    function setBody(html) { const m = main(); if (m && !backendOwned(m)) {
        m.innerHTML = html;
        lastRefresh = refresh();
        return lastRefresh;
    } }
    async function paintBatch() { const done = popcornLoading.batch(); try {
        paint();
        await lastRefresh;
    }
    finally {
        done();
    } }
    // [학습] 받은 JSON을 화면으로 바꾸는 함수. 아래 if 분기에서 담당 페이지를 찾습니다.
    function paint() {
        if (error) {
            setBody(note(reviewText(error, '정보를 불러올 수 없습니다. 다시 시도해 주세요.')));
            return;
        }
        if (!state) {
            setBody(note(reviewText('KMRD 영화 데이터를 불러오는 중…', '영화 정보를 불러오는 중입니다.')));
            return;
        }
        const s = CURRENT_PAGE, d = state;
        if (s === 'home' || s === 'loading') {
            const m = d.top[0];
            setBody(`${m ? `<div class="hero" data-kmrd-art="${esc(m.kmrd_movie_id)}"><div><span class="eyebrow">${reviewText(window.popcornStaticPreview ? '미리보기 예시 영화' : 'KMRD 인기 영화', '인기 영화')}</span><h1>${esc(m.title)}</h1><p>${esc(ratingText(m))}</p><div class="row" style="margin-top:24px"><a class="btn" href="${esc(movieUrl(m))}">상세정보 보기 ›</a>${btn('✦ AI 영화 추천', 'ai', 'purple')}</div></div>${art(m)}</div>` : ''}<section class="popular-section"><div class="spread section-head"><h2>인기 영화 TOP 10</h2><div class="row popular-controls"><small data-popular-range></small><button class="btn secondary small" data-popular-step="-1">‹</button><button class="btn secondary small" data-popular-step="1">›</button></div></div><p class="muted">${reviewText(window.popcornStaticPreview ? '예시 데이터 · 실제 평점/인기 순위 아님' : 'KMRD 평점 기록 건수 기준 · 실시간 인기/AI 추천 아님', '평점 참여 건수 기준')}</p><div class="popular-track" tabindex="0">${d.top.map((m, i) => card(m, i + 1)).join('')}</div></section>${d.sections.map(s => `<section class="kmrd-home-genre"><div class="spread section-head"><h2>${esc(s.genre)} 영화</h2><a href="${esc(genreLink(s.genre))}">더보기 ›</a></div>${cards(s.movies)}</section>`).join('')}<small class="muted" data-review-only>KMRD ${d.movie_count.toLocaleString()}편 · 임시 데이터 스냅샷</small>`);
            return;
        }
        if (s === 'search' || s === 'genres') {
            if (s === 'genres') {
                setBody(`${title('영화 장르')}${genreCards(d.genres)}`);
                return;
            }
            setBody(`${title('검색', '영화, 배우, 감독을 찾아보세요.')}<form class="search-large" data-form="search"><input placeholder="콘텐츠, 인물 검색" aria-label="검색어"><button class="btn">검색</button></form><section>${heading('최근 검색한 항목')}<div class="grid recent">${devNote('최근 검색 기록 연동 대기', '최근 검색 기록이 없습니다.')}</div></section><section class="panel">${heading('인기 검색어 TOP 10')}<div class="ranklist">${devNote('실제 검색어 통계 연동 대기', '')}</div></section><section><div class="spread section-head"><h2>영화 장르</h2><a href="${esc(url('genres'))}">더보기 ›</a></div>${genreCards(d.genres, 6)}</section>`);
            return;
        }
        if (s === 'admin-movies') {
            const cleanGrade = g => (!g || g === 'UNKNOWN') ? '미확인' : g;
            setBody(`<div class="spread">${title('영화 DB 관리')}<a class="btn" href="${esc(url('admin-movie-add'))}">＋ 영화 추가</a></div><form class="row" id="kadmin-search"><input placeholder="영화 제목 검색" style="max-width:320px" value="${esc(searchQuery)}"><button class="btn secondary">검색</button></form>${devNote('읽기 전용 영화 조회 · 등록/수정은 팀 DB 연동 후 이용', '')}${table(['번호', '영화제목(한국어)', '영화제목(원제)', '장르', '제작년도', '제작국가', '상영일', '상영 등급', '관리'], d.items.map(m => [esc(m.kmrd_movie_id), esc(m.title), esc(m.original_title || '미확인'), esc(m.genres?.join('/') || '미확인'), esc(m.year || '미확인'), esc(m.countries?.join('/') || '미확인'), `<span data-admin-rdate="${esc(m.kmrd_movie_id)}">${esc(m.release_date || '미확인')}</span>`, `<span data-admin-grade="${esc(m.kmrd_movie_id)}">${esc(cleanGrade(m.grade))}</span>`, `<div class="row"><a class="btn secondary small" href="${esc(movieUrl(m))}">상세보기</a><a class="btn small" href="${esc(url('admin-movie-edit', { movie_id: m.kmrd_movie_id }))}">수정</a></div>`]))}${paging(d)}`);
            $('#kadmin-search').onsubmit = e => { e.preventDefault(); searchQuery = e.target.querySelector('input').value; page = 1; load(); };
            const token = generation;
            d.items.forEach(m => {
                const needDate = !m.release_date;
                const needGrade = !m.grade || m.grade === 'UNKNOWN' || m.grade === 'NR';
                if (!needDate && !needGrade)
                    return;
                const mid = String(m.kmrd_movie_id);
                artPool(() => {
                    if (token !== generation)
                        return;
                    let p = artwork.get(mid);
                    if (!p) {
                        p = apiGet('/api/catalog/artwork?' + new URLSearchParams({ movie_id: mid })).catch(() => ({}));
                        artwork.set(mid, p);
                    }
                    return p.then(info => {
                        if (token !== generation || !info)
                            return;
                        if (needDate && info.release_date) {
                            const el = document.querySelector(`[data-admin-rdate="${CSS.escape(mid)}"]`);
                            if (el)
                                el.textContent = info.release_date;
                        }
                        if (needGrade && info.grade) {
                            const el = document.querySelector(`[data-admin-grade="${CSS.escape(mid)}"]`);
                            if (el)
                                el.textContent = info.grade;
                        }
                    });
                });
            });
            return;
        }
        if (s === 'genre' || s === 'results' || s === 'person-results') {
            const isP = s === 'person-results', isG = s === 'genre';
            setBody(`${title(isG ? '영화 장르' : s === 'admin-movies' ? '영화 관리' : '검색 결과', `${isG ? '' : `“${esc(searchQuery || '영화')}” 검색 결과 · `}${d.total.toLocaleString()}${isP ? '명' : '편'}${reviewText(' · KMRD')}`)}${isG ? `<div class="spread genre-controls"><small class="muted">선택한 장르를 모두 포함하는 영화 · 최대 3개</small><div class="row"><small class="gold">${selected.length} / 3개 선택</small><button class="btn secondary small" data-kg-reset>초기화</button></div></div><div class="row genre-chips">${d.genres.map(g => `<button class="chip ${selected.includes(g) ? 'active' : ''}" data-kg="${esc(g)}" aria-pressed="${selected.includes(g)}">${esc(g)}${selected.includes(g) ? ' ×' : ''}</button>`).join('')}</div>` : s === 'admin-movies' ? devNote('읽기 전용 영화 조회 · 수정/등록은 팀 DB 연동 후 이용', '') : `<div class="tabs"><a href="${esc(url('results', { q: searchQuery }))}" class="${isP ? '' : 'active'}">콘텐츠</a><a href="${esc(url('person-results', { q: searchQuery }))}" class="${isP ? 'active' : ''}">인물</a></div>`}${isP ? `<div class="grid people-list">${d.items.map(p => `<div class="panel person-row">${catalogPerson(p, '참여 인물')}<div class="mini"></div><small class="muted">${reviewText('KMRD 연결작', '참여작')} ${p.movie_count}편${reviewText(' · 역할 확인은 인물 상세에서')}</small>${p.movie_count > 0 ? `<a href="${esc(personUrl(p))}">더보기 ›</a>` : ''}</div>`).join('')}</div>` : cards(d.items)}${!d.items.length ? note('검색 결과가 없습니다.') : ''}${paging(d)}`);
            return;
        }
        if (['detail', 'credits', 'movie-info'].includes(s)) {
            const m = d, people = (m.people || []);
            const pCards = ps => `<div class="grid detail-grid">${ps.map(p => `<div class="panel">${catalogPerson(p, p.roles?.length ? p.roles.map(r => [r.category, r.role].filter(Boolean).join(' · ')).join(' / ') : '참여 · 역할 미확인')}</div>`).join('')}</div>`;
            if (s === 'credits') {
                const cast = people.filter(p => p.roles?.some(r => r.category === '출연')), crew = people.filter(p => p.roles?.some(r => r.category !== '출연')), unknown = people.filter(p => !p.roles?.length);
                setBody(`${title('출연 / 제작', esc(m.title))}<section>${heading('출연 배우')}${cast.length ? pCards(cast) : note('확인된 출연 배우 정보 없음')}</section><section>${heading('제작진')}${crew.length ? pCards(crew) : note('확인된 제작진 정보 없음')}</section>${unknown.length ? `<section>${heading('참여 인물 (역할 확인 전)')}${pCards(unknown)}</section>` : ''}<a class="btn secondary" href="${esc(movieUrl(m))}">돌아가기</a>`);
                return;
            }
            const facts = `<div class="panel">${[['장르', m.genres?.join(' / ')], ['감독', people.filter(p => p.roles?.some(r => r.category === '감독')).map(p => p.name).join(', ')], ['출연 배우', people.filter(p => p.roles?.some(r => r.category === '출연')).slice(0, 8).map(p => p.name).join(', ')], [reviewText('KMRD 평점', '평점'), ratingText(m)], ['개봉년도', m.year], ['국가', m.countries?.join(' / ')], ['상영시간', '미확인'], ['관람등급', m.grade], ['영문 제목', m.original_title]].map(([k, v]) => `<div class="facts"><b>${k}</b><span>${esc(v || '미확인')}</span></div>`).join('')}</div>`;
            if (s === 'movie-info') {
                setBody(`${title(esc(m.title), '영화 기본정보')}${facts}<a class="btn secondary" href="${esc(movieUrl(m))}">돌아가기</a>`);
                return;
            }
            const factsLine = [m.original_title, m.year, ...(m.countries || []), ...(m.genres || [])].filter(Boolean).map(esc).join(' · ');
            const avg = m.rating_count && m.rating_average != null ? (Number(m.rating_average) / 2).toFixed(2) : '–';
            // Restore the original detail layout; buttons remain UI-only until the team's member DB is ready.
            const ordered = [...people].sort((a, b) => Number(b.roles?.some(r => r.category === '감독')) - Number(a.roles?.some(r => r.category === '감독')));
            setBody(`<div class="hero" data-kmrd-art="${esc(m.kmrd_movie_id)}"><div><span class="eyebrow">MOVIE DETAIL</span><h1>${esc(m.title)}</h1><p>${factsLine}</p>${overviewMarkup(m.overview || '줄거리 정보 미확인')}</div></div><div class="detail"><div>${art(m)}</div><div class="stack"><div class="spread"><div><small>${reviewText('평균 평점 (KMRD)', '평균 평점')}</small><h1 class="gold">★ ${avg} <small style="font-size:16px">/ 5.0</small></h1><small class="muted">${m.rating_count ? Number(m.rating_count).toLocaleString() + '건 · 10점 만점 평점을 5점으로 환산' : '평점 없음'}</small></div>${action(popcornReview && saved ? '✓ 관심 등록됨' : '＋ 관심목록 추가', 'save', 'secondary')}</div><div class="panel"><h3>${reviewText('나의 평점 (예시)', '나의 평점')}</h3><div class="stars">${[1, 2, 3, 4, 5].map(i => `<button class="star ${i > (popcornReview ? rating : 0) ? 'off' : ''}" data-action="star:${i}" aria-label="${i}점">★</button>`).join('')}<b>${reviewText(rating + '.0', '미등록')}</b></div></div><div class="row"><a class="btn secondary" href="${esc(movieUrl(m, 'movie-info'))}">상세정보</a><button type="button" class="btn secondary" data-ktrailer>▷ 예고편</button></div><small>관람등급: ${esc(m.grade || '미확인')}</small><small class="muted" data-review-only>나의 평점·관심목록은 UI 예시 · 실제 저장은 팀 연동 후 이용</small></div></div><section><div class="spread section-head"><h2>출연 / 제작</h2><a href="${esc(movieUrl(m, 'credits'))}">더보기 ›</a></div>${pCards(ordered.slice(0, 6))}${people.length ? '' : note('등록된 참여 인물이 없습니다.')}</section>`);
            return;
        }
        if (s === 'person-films') {
            const p = d.person, identity = { id: p.kmrd_person_id, type: 'kmrd', name: p.name, tmdb: p.tmdb_person_id };
            const categories = ['전체', ...['출연', '감독', '각본', '제작', '기타'].filter(c => d.movies.some(m => m.roles?.some(r => r.category === c)))];
            if (!categories.includes(roleFilter))
                roleFilter = '전체';
            let list = d.movies.filter(m => m.roles?.length && (roleFilter === '전체' || m.roles.some(r => r.category === roleFilter)));
            list.sort((a, b) => { const ay = Number(a.year) || 0, by = Number(b.year) || 0; return (!ay !== !by ? (ay ? -1 : 1) : (sort === 'desc' ? by - ay : ay - by)) || a.title.localeCompare(b.title, 'ko'); });
            ppage = Math.min(ppage, Math.max(1, Math.ceil(list.length / 24)));
            const slice = list.slice((ppage - 1) * 24, ppage * 24), totalConfirmed = d.movies.filter(m => m.roles?.length).length;
            setBody(`<div class="panel person-detail-head">${catalogPerson({ ...p, tmdb_person_id: identity.tmdb }, '참여 인물')}<div><small>${esc(p.original_name || '')}</small><button class="btn secondary" id="kfav">${isPersonFavorite(identity) ? '♥ 좋아하는 인물 해제' : '♡ 좋아하는 인물 추가'}</button></div></div><div class="spread participation-controls"><h2>참여 영화</h2><label>정렬 <select id="ksort"><option value="desc" ${sort === 'desc' ? 'selected' : ''}>최신순</option><option value="asc" ${sort === 'asc' ? 'selected' : ''}>오래된순</option></select></label></div><div class="tabs participation-tabs" aria-label="참여 역할">${categories.map(r => `<button class="btn small ${roleFilter === r ? '' : 'secondary'}" data-krole="${r}" aria-pressed="${roleFilter === r}">${r}</button>`).join('')}</div>${popcornReview ? `<p class="muted" role="status" data-review-only>${roleBusy ? `역할 확인 중… ${roleChecked}/${d.movies.length}편 · ` : ''}확인된 참여작 ${totalConfirmed}편 · 현재 ${list.length}편${roleMessage ? ' · ' + esc(roleMessage) : ''}</p>` : ''}${!roleBusy && roleMessage && d.movies.length ? '<button class="btn secondary small" id="kroles">역할 다시 확인</button>' : ''}${slice.length ? cards(slice) : roleBusy ? devNote('확인된 영화부터 표시합니다.') : note('확인된 참여 영화가 없습니다.')}${slice.length ? paging({ page: ppage, total: list.length, page_size: 24 }) : ''}<div class="row"><button class="btn secondary" id="kback">이전 화면</button><a class="btn secondary" href="${esc(url('person-results', { q: p.name }))}">인물 검색</a></div>`);
            $('#kfav').onclick = () => { togglePersonFavorite(identity); paint(); };
            $('#ksort').onchange = e => { sort = e.target.value; ppage = 1; paintBatch(); };
            $('#kback').onclick = () => { if (document.referrer && new URL(document.referrer).origin === location.origin)
                history.back();
            else
                location.href = url('person-results', { q: p.name }); };
            if ($('#kroles'))
                $('#kroles').onclick = () => { const done = popcornLoading.batch('참여 영화 역할을 확인하는 중입니다.'); verifyRoles(d, done).catch(done); };
            return;
        }
    }
    // [학습] 인물 참여작을 배치로 조회합니다. offset은 다음 조회 시작 위치입니다.
    async function verifyRoles(d, firstReady = () => { }) {
        if (roleBusy || !d.movies.length) {
            firstReady();
            return;
        }
        roleBusy = true;
        roleChecked = 0;
        roleMessage = '';
        const roleDone = popcornLoading.batch('참여 영화 역할을 확인하는 중입니다.');
        const deadline = Date.now() + 85000;
        paint();
        const token = generation;
        let failed = 0;
        try {
            while (roleChecked < d.movies.length) {
                if (Date.now() >= deadline)
                    throw Error('시간 초과');
                const res = await apiGet('/api/catalog/person-roles?' + new URLSearchParams({ person_id: d.person.kmrd_person_id, offset: String(roleChecked), size: '6' }), { timeout: deadline - Date.now() });
                if (token !== generation || state !== d)
                    return;
                if (res.person_id !== d.person.kmrd_person_id || res.next_offset <= roleChecked)
                    throw Error('역할 응답 오류');
                const known = new Map(d.movies.map(m => [m.kmrd_movie_id, m]));
                for (const m of res.items || []) {
                    const local = known.get(m.kmrd_movie_id);
                    if (local && Array.isArray(m.roles) && m.roles.length)
                        local.roles = m.roles.filter(r => ['출연', '감독', '각본', '제작', '기타'].includes(r.category));
                }
                roleChecked = res.next_offset;
                failed += res.failed || 0;
                if (res.status === 'unconfigured') {
                    roleMessage = 'TMDB API 키 설정 후 역할을 확인할 수 있습니다.';
                    break;
                }
                if (res.status === 'limited') {
                    roleMessage = 'API 요청 제한 · 다시 확인할 수 있습니다.';
                    break;
                }
                paint();
            }
            if (!roleMessage && failed)
                roleMessage = '일부 API 조회 실패 · 다시 확인할 수 있습니다.';
        }
        catch (e) {
            roleMessage = '역할 조회 실패 · 다시 확인할 수 있습니다.';
        }
        finally {
            if (token === generation && state === d) {
                roleBusy = false;
                paint();
            }
            roleDone();
            firstReady();
        }
    }
    // [학습] 서버 호출 진입점: URL의 ID/검색어를 받아 요청하고 응답을 검증합니다.
    async function load() { if (location.protocol === 'file:') {
        error = 'KMRD 데이터 조회에는 통합 버전 서버 실행이 필요합니다. (python main.py)';
        paint();
        return;
    } const done = popcornLoading.batch(); const token = ++generation; pending = true; error = ''; state = null; paint(); try {
        await window.popcornHealthReady;
        const s = CURRENT_PAGE;
        let d;
        if (['home', 'loading', 'search', 'genres'].includes(s))
            d = await apiGet('/api/catalog/home');
        else if (['detail', 'credits', 'movie-info'].includes(s)) {
            const id = qs.get('kmrd_movie') || (window.popcornStaticPreview ? 'preview-1' : '');
            if (!id)
                throw Error('KMRD 영화 ID가 필요합니다. 영화 검색에서 선택해 주세요.');
            d = await apiGet('/api/catalog/movie?' + new URLSearchParams({ movie_id: id, include_trailer: s === 'detail' }));
            if (d.kmrd_movie_id !== id)
                throw Error('영화 ID 불일치');
        }
        else if (s === 'person-films') {
            const id = qs.get('kmrd_person') || (window.popcornStaticPreview ? 'preview-person-1' : '');
            if (!id)
                throw Error('KMRD 인물을 검색해서 선택해 주세요.');
            d = await apiGet('/api/catalog/person-movies?' + new URLSearchParams({ person_id: id, id_type: 'kmrd' }));
            if (d.person?.kmrd_person_id !== id)
                throw Error('인물 ID 불일치');
        }
        else {
            const params = new URLSearchParams({ q: s === 'genre' ? '' : searchQuery, kind: s === 'person-results' ? 'people' : 'movies', page: String(page), size: '24' });
            selected.forEach(g => params.append('genre', g));
            d = await apiGet('/api/catalog/search?' + params);
            if (s === 'genre')
                d.genres = (await apiGet('/api/catalog/home')).genres;
        }
        if (token !== generation)
            return;
        if (d.source !== 'KMRD')
            throw Error('KMRD 응답이 아닙니다.');
        if (['detail', 'credits', 'movie-info'].includes(s))
            artwork.set(d.kmrd_movie_id, Promise.resolve(d));
        state = d;
    }
    catch (e) {
        if (token !== generation)
            return;
        error = e.message || 'KMRD 조회 실패';
    }
    finally {
        try {
            if (token === generation) {
                pending = false;
                paint();
                await lastRefresh;
                if (CURRENT_PAGE === 'person-films' && state && !error) {
                    await new Promise(resolve => { verifyRoles(state, resolve).catch(resolve); });
                }
            }
        }
        finally {
            done();
        }
    } }
    show = function (s, src = 0, fetchData = true) { if (!managed.has(CURRENT_PAGE)) {
        const initial = legacyInitial;
        legacyInitial = false;
        const done = initial && ['favorite-people', 'admin'].includes(CURRENT_PAGE) && location.protocol !== 'file:' ? popcornLoading.batch() : () => { };
        try {
            cleanDemo();
            oldShow(s, src, false);
            cleanDemo();
            Promise.allSettled([hydrateProfiles(), hydrateArtwork(), hydrateGenres(), adminTask]).finally(done);
        }
        catch (e) {
            done();
            throw e;
        }
        return;
    } screen = CURRENT_PAGE; source = src; if (backendOwned(main()))
        return; if (!state && !pending && !error)
        load();
    else if (!pending)
        paint(); };
    // One source-independent trailer entry point. Explicit external navigation only.
    let trailerSession = null, playerApiPromise = null;
    function playerAPI() {
        if (window.YT?.Player)
            return Promise.resolve(window.YT);
        if (playerApiPromise)
            return playerApiPromise;
        playerApiPromise = new Promise(resolve => { let timer; const finish = value => { clearInterval(timer); clearTimeout(timeout); resolve(value); }; const timeout = setTimeout(() => finish(null), 8000); timer = setInterval(() => { if (window.YT?.Player)
            finish(window.YT); }, 100); if (!document.querySelector('script[data-popcorn-youtube-api]')) {
            const script = document.createElement('script');
            script.dataset.popcornYoutubeApi = '1';
            script.src = 'https://www.youtube.com/iframe_api';
            script.onerror = () => { script.remove(); finish(null); };
            document.head.append(script);
        } }).then(api => { if (!api)
            playerApiPromise = null; return api; });
        return playerApiPromise;
    }
    function validTrailers(items) { const seen = new Set(); return (Array.isArray(items) ? items : []).filter(v => { if (!v || typeof v.youtube_id !== 'string' || !/^[A-Za-z0-9_-]{11}$/.test(v.youtube_id) || seen.has(v.youtube_id))
        return false; seen.add(v.youtube_id); return true; }); }
    function live(s) { return trailerSession === s && s.el.isConnected; }
    function destroyPlayer(s) { s.playToken++; try {
        s.player?.destroy();
    }
    catch { } s.player = null; s.el.querySelector('[data-trailer-video]').replaceChildren(); }
    function closeTrailer() { const s = trailerSession; if (!s)
        return; trailerSession = null; s.endLoading?.(); destroyPlayer(s); s.el.remove(); syncPopupLock(); }
    function message(s, text) { s.el.querySelector('[data-trailer-status]').textContent = text; }
    function showTrailer(s, v) {
        if (!live(s))
            return;
        destroyPlayer(s);
        s.current = v;
        const token = s.playToken, id = v.youtube_id;
        const active = () => live(s) && s.playToken === token;
        const host = s.el.querySelector('[data-trailer-video]'), frame = document.createElement('iframe');
        frame.title = '영화 예고편';
        frame.src = 'https://www.youtube-nocookie.com/embed/' + id + '?enablejsapi=1&origin=' + encodeURIComponent(location.origin);
        frame.referrerPolicy = 'strict-origin-when-cross-origin';
        frame.allow = 'accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share; fullscreen';
        frame.allowFullscreen = true;
        frame.style.cssText = 'width:100%;aspect-ratio:16/9;border:0;background:#000;display:block';
        host.append(frame);
        const link = s.el.querySelector('[data-trailer-external]');
        link.href = 'https://www.youtube.com/watch?v=' + id;
        link.hidden = false;
        s.el.querySelector('[data-trailer-title]').textContent = v.title || s.movie.title + ' 예고편';
        s.el.querySelector('[data-trailer-kind]').textContent = [v.type === 'Teaser' ? '티저' : '예고편', v.language === 'ko' ? '한국어' : v.language || ''].filter(Boolean).join(' · ');
        message(s, '');
        playerAPI().then(YT => { if (!active() || !YT)
            return; try {
            s.player = new YT.Player(frame, { events: { onError: e => { if (!active())
                        return; if ([2, 5, 100, 101, 150].includes(e.data)) {
                        message(s, '재생할 수 없는 영상입니다. 대체 예고편을 확인합니다.');
                        nextTrailer(s);
                    }
                    else
                        message(s, '영상 재생에 실패했습니다. YouTube에서 보기를 선택해 주세요.'); } } });
        }
        catch {
            if (active())
                message(s, '영상 재생 확인이 제한됩니다. YouTube에서 보기를 이용해 주세요.');
        } });
    }
    async function nextTrailer(s) {
        if (!live(s) || s.busy)
            return;
        s.busy = true;
        if (s.current)
            s.failed.add(s.current.youtube_id);
        destroyPlayer(s);
        s.current = null;
        s.el.querySelector('[data-trailer-external]').hidden = true;
        s.el.querySelector('[data-trailer-title]').textContent = '';
        s.el.querySelector('[data-trailer-kind]').textContent = '';
        try {
            let v = s.candidates.find(v => !s.failed.has(v.youtube_id));
            if (!v && !s.exhausted && s.rounds < 6 && s.failed.size < 100) {
                s.rounds++;
                message(s, '대체 예고편을 확인하는 중입니다.');
                s.endLoading = popcornLoading.batch('영화 예고편을 불러오는 중입니다.');
                const res = await apiGet('/api/catalog/trailers?' + new URLSearchParams({ movie_id: s.movie.kmrd_movie_id, failed: [...s.failed].join(',') }));
                if (!live(s))
                    return;
                if (res.source !== 'KMRD' || res.kmrd_movie_id !== s.movie.kmrd_movie_id)
                    throw Error('영화 ID 불일치');
                s.candidates = validTrailers(res.trailers);
                v = s.candidates.find(v => !s.failed.has(v.youtube_id));
                if (res.status === 'unavailable') {
                    s.rounds--;
                    throw Error('예고편 조회 실패');
                }
                if (!v)
                    s.exhausted = true;
            }
            if (v)
                showTrailer(s, v);
            else {
                message(s, '예고편 준비중');
            }
        }
        catch {
            if (live(s)) {
                message(s, '예고편 준비중');
            }
        }
        finally {
            s.endLoading?.();
            s.endLoading = null;
            s.busy = false;
        }
    }
    function openTrailer(movie) {
        if (trailerSession)
            return;
        const el = document.createElement('div');
        el.id = 'kmrd-trailer-modal';
        el.className = 'overlay';
        el.innerHTML = `<section class="modal wide" role="dialog" aria-modal="true" aria-label="영화 예고편"><div class="spread"><h2>영화 예고편</h2><button type="button" class="btn ghost small" data-trailer-close aria-label="닫기">✕</button></div><div data-trailer-video style="background:#000;min-height:0"></div><h3 data-trailer-title></h3><small class="muted" data-trailer-kind></small><p role="status" aria-live="polite" data-trailer-status></p><div class="row"><a class="btn secondary" data-trailer-external hidden target="_blank" rel="noopener noreferrer">YouTube에서 보기</a></div></section>`;
        document.querySelector('#app').append(el);
        const s = { el, movie, candidates: validTrailers(movie.trailers), failed: new Set(), current: null, player: null, playToken: 0, busy: false, exhausted: false, rounds: 0 };
        trailerSession = s;
        el.querySelector('[data-trailer-close]').onclick = closeTrailer;
        syncPopupLock();
        if (s.candidates.length)
            showTrailer(s, s.candidates[0]);
        else
            message(s, '예고편 준비중');
    }
    document.addEventListener('click', e => { if (e.defaultPrevented || backendOwned(e.target) || !e.target.closest('[data-ktrailer]'))
        return; e.preventDefault(); e.stopImmediatePropagation(); if (CURRENT_PAGE === 'detail' && state)
        openTrailer(state); }, true);
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && trailerSession) {
        e.preventDefault();
        closeTrailer();
    } });
    document.addEventListener('click', e => { const b = e.target.closest('[data-kg],[data-kg-reset],[data-kpage],[data-krole]'); if (!b || e.defaultPrevented || backendOwned(b))
        return; e.preventDefault(); e.stopImmediatePropagation(); if (b.hasAttribute('data-krole')) {
        roleFilter = b.dataset.krole;
        ppage = 1;
        paintBatch();
        return;
    } if (b.hasAttribute('data-kpage')) {
        if (CURRENT_PAGE === 'person-films') {
            ppage = Number(b.dataset.kpage);
            paintBatch();
            return;
        }
        page = Number(b.dataset.kpage);
    }
    else {
        if (b.hasAttribute('data-kg-reset'))
            selected = [];
        else if (selected.includes(b.dataset.kg))
            selected = selected.filter(g => g !== b.dataset.kg);
        else if (selected.length < 3)
            selected.push(b.dataset.kg);
        else {
            return toast('장르는 최대 3개까지 선택할 수 있습니다.');
        }
        page = 1;
    } recordGenreState(); load(); }, true);
}
/* Three visual lines; preserve the original synopsis verbatim. */
function overviewMarkup(s) { return `<div class="movie-overview"><p class="overview-copy">${esc(s)}</p><button type="button" class="btn secondary small overview-toggle" hidden aria-expanded="false">줄거리 더보기</button></div>`; }
document.addEventListener('click', e => { const b = e.target.closest('.overview-toggle'); if (!b)
    return; const host = b.closest('.movie-overview'), open = host.classList.toggle('expanded'); b.setAttribute('aria-expanded', String(open)); b.textContent = open ? '줄거리 접기' : '줄거리 더보기'; });
function updateOverviewButtons() { document.querySelectorAll('.movie-overview').forEach(host => { const p = host.querySelector('.overview-copy'), b = host.querySelector('.overview-toggle'); if (!p || !b)
    return; b.hidden = !host.classList.contains('expanded') && p.scrollHeight <= p.clientHeight + 2; }); }
window.addEventListener('resize', updateOverviewButtons);
document.addEventListener('DOMContentLoaded', () => { new MutationObserver(() => requestAnimationFrame(updateOverviewButtons)).observe(document.body, { childList: true, subtree: true }); updateOverviewButtons(); }, { once: true });
