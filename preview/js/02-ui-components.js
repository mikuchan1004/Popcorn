/**
 * 공통 화면 조각, 메뉴, 인기 영화 이동
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// [JS 안내] 페이지를 영화·계정·게시판·관리자 등 그룹으로 분류합니다. 이동 가능한 페이지 ID와 화면 이름의 연결표입니다.
const groups = [['영화 탐색', [['home', '메인'], ['loading', '메인 로딩'], ['search', '검색 홈'], ['genres', '전체 장르'], ['genre', '장르별 영화'], ['results', '영화 검색 결과'], ['person-results', '인물 검색 결과'], ['person-films', '인물 참여 영화'], ['detail', '영화 상세'], ['credits', '출연·제작진 더보기'], ['movie-info', '영화 기본정보']]], ['계정', [['login', '로그인'], ['login-error', '로그인 오류'], ['signup', '회원가입'], ['find-id', '아이디 찾기'], ['id-error', '아이디 찾기 오류'], ['find-password', '비밀번호 찾기'], ['password-error', '비밀번호 찾기 오류'], ['withdraw', '회원탈퇴 안내'], ['withdraw-confirm', '회원탈퇴 본인 확인']]], ['AI · 마이페이지', [['ai', 'AI 추천 채팅'], ['mypage', '마이페이지'], ['account', '계정 정보'], ['recommendations', '추천 채팅 리스트'], ['watchlist', '관심가는 영화'], ['favorites', '좋아하는 영화'], ['favorite-people', '좋아하는 배우'], ['add-movie', '영화 선택 팝업'], ['add-person', '배우 선택 팝업']]], ['게시판 · 고객지원', [['notices', '공지사항'], ['board', '자유게시판'], ['post-new', '글 작성'], ['post-edit', '글 수정'], ['post-detail', '글 상세'], ['post-own', '내 글 상세'], ['post-error', '필수 입력 오류'], ['support', '고객지원'], ['faq', 'FAQ'], ['inquiry', '문의 작성'], ['inquiry-list', '문의 내역'], ['suggestion', '건의사항 보내기']]], ['관리자', [['admin', '관리자 대시보드'], ['admin-users', '회원 관리'], ['admin-movies', '영화 DB 관리'], ['admin-movie-add', '영화 추가 팝업'], ['admin-movie-edit', '영화 관리 팝업'], ['admin-inquiries', '문의 관리'], ['admin-answer', '문의 답변 팝업'], ['admin-notices', '공지사항 관리'], ['admin-notice-detail', '공지 상세 팝업'], ['forbidden', '관리자 접근 오류']]]];
// PDF 원본 1~95 페이지 대응. FAQ와 출연진 더보기는 원본에 표시된 버튼의 후속 시안.
// [JS 안내] 그룹을 페이지 이름 검색표로 바꾸고 현재 화면·선택 상태·검색어의 기본값을 설정합니다. rating은 기존 예시 상태이며 실제 평점 저장값이 아닙니다.
const names = Object.fromEntries(groups.flatMap(g => g[1]));
let screen = 'home', source = 0, rating = 4, saved = false, searchQuery = '';
// [JS 안내] 공통 링크, 링크형 버튼, 이벤트 버튼, 브랜드 등 HTML 조각을 만드는 도우미입니다. data-action과 href는 동작 코드와 연결됩니다.
const link = (s, t, c = '') => `<a href="#${s}${['detail', 'credits', 'movie-info'].includes(s) ? '?movie=' + selectedId() : ''}" class="${c}">${t}</a>`, btn = (t, s, c = '') => link(s, t, `btn ${c}`), action = (t, a, c = '') => `<button type="button" class="btn ${c}" data-action="${a}">${t}</button>`, brand = () => link('home', `<svg viewBox="0 0 32 34" fill="none" aria-hidden="true"><path d="M6 12h20l-3 19H9L6 12Z" fill="#FFD34E"/><path d="M11 13l2 15M17 13v15M23 13l-2 15" stroke="#8D5D19" stroke-width="2"/><path d="M7 12C1 6 8 2 12 6c-1-7 9-7 10-1 6-3 10 3 4 7" fill="#FFE9A6"/></svg> POPCORN`, 'brand');
// [JS 안내] 공통 상단 헤더 템플릿입니다. 관리자/일반 메뉴를 구분합니다. 정적 HTML 헤더와 동적 템플릿은 별도로 존재합니다.
const header = (admin = false) => `<header class="header ${admin ? 'admin-header' : ''}">${brand()}<nav class="nav" aria-label="주 메뉴">${(admin ? [['admin', '대시보드'], ['admin-users', '회원관리'], ['admin-movies', '영화 DB 관리'], ['admin-inquiries', '문의관리'], ['admin-notices', '공지사항 관리']] : [['home', '홈'], ['genres', '영화'], ['ai', '✦ AI 추천'], ['board', '게시판']]).map(([s, t]) => link(s, t, `${screen === s ? 'active' : ''} ${s === 'ai' ? 'ai' : ''}`)).join('')}</nav>${admin ? `<span class="spacer"></span>${btn('메인페이지', 'home', 'secondary small')}${btn('로그아웃', 'login', 'small')}` : `<form class="search" data-form="search"><input aria-label="영화, 인물 검색" placeholder="콘텐츠, 인물 검색"><button class="btn small">검색</button></form><a href="#mypage" class="profile iconbtn" aria-label="마이페이지">${avatarMarkup()}</a>`}</header>`;
// [JS 안내] 공통 하단 푸터 템플릿입니다. 관리자 시안 링크는 검토 상태에서만 추가됩니다.
const footer = () => `<footer class="footer"><div class="footer-inner"><div class="footer-top"><div class="footer-brand">${brand().replace('class="brand"', 'class="brand footer-logo"')}<p class="footer-desc">영화 탐색부터 AI 맞춤 추천까지, 나만의 영화 아카이브</p></div><nav class="footer-nav" aria-label="푸터 메뉴">${link('home', '홈')}${link('genres', '영화')}${link('ai', '✦ AI 추천', 'ai')}${link('board', '자유게시판')}${link('notices', '공지사항')}${link('support', '고객지원')}${link('faq', 'FAQ')}${popcornReview ? link('admin', '관리자 시안') : ''}</nav></div><div class="footer-bottom"><span class="footer-copy">© 2026 POPCORN. All rights reserved.</span><span class="footer-credits">This product uses the TMDB API but is not endorsed or certified by TMDB. · <a href="https://www.omdbapi.com/" target="_blank" rel="noopener noreferrer">OMDb</a> (CC BY-NC 4.0)</span></div></div></footer>`;
// [JS 안내] 헤더, 본문(main), 푸터를 조합해 페이지 전체 HTML을 반환합니다.
const wrap = (body, admin = false) => header(admin) + `<main class="container stack">${body}</main>` + footer();
// [JS 안내] 페이지의 큰 제목(h1)과 설명 문구를 만드는 함수입니다.
const title = (h, d = '') => `<div><h1>${h}</h1>${d ? `<p class="muted" style="margin-top:8px">${d}</p>` : ''}</div>`;
// [JS 안내] 섹션 제목(h2)과 선택적인 더보기 링크를 좌우 배치합니다.
const heading = (h, s = '') => `<div class="spread section-head"><h2>${h}</h2>${s ? link(s, '더보기 ›') : ''}</div>`;
// [JS 안내] 예시 영화의 포스터와 순위 배지를 만드는 함수입니다. data-artwork와 CSS 변수는 이미지·디자인에 사용됩니다.
const poster = (i, r = 0) => { let m = movies[i % movies.length]; return `<div class="poster" data-artwork="${tmdbIds[i % movies.length]}" style="--p1:${m[3]};--p2:${m[4]}">${r ? `<span class="rank">${r}</span>` : ''}<b>${m[1]}</b><small>POPCORN · MOVIE</small></div>`; };
// [JS 안내] 예시 영화 카드의 포스터, 제목, 장르·평점 문구를 조합합니다. 실제 KMRD 출력은 kmrd-ui.js에서 확인하세요.
const movie = (i, r = 0) => movieLink(i, `${poster(i, r)}<h3>${movies[i % movies.length][0]}</h3><small>${movies[i % movies.length][2]} <span class="gold">★ 4.0</span></small>`, 'movie');
// [JS 안내] 영화 카드 목록을 반복 생성하여 그리드로 묶습니다. rank는 순위 표시, six는 CSS 배치용 옵션입니다.
const grid = (arr, rank = false, six = false) => `<div class="grid movies ${six ? 'six' : ''}">${arr.map((i, j) => movie(i, rank ? j + 1 : 0)).join('')}</div>`;
// [JS 안내] 초기 시안 장르 이름 배열입니다. 실제 26개 장르 목록 및 DB 조회는 kmrd-ui.js와 서버 쪽을 확인하세요.
const genres = ['액션', '드라마', 'SF', '로맨스', '스릴러', '코미디', '공포', '판타지', '애니메이션', '모험', '범죄', '미스터리', '가족', '다큐멘터리', '음악', '전쟁', '역사', '서부', '스포츠', '기타'];
// [JS 안내] 기존 장르 선택 상태의 기본값입니다.
let selectedGenres = ['SF'];
// Existing 12-film prototype catalog only; no invented results for empty genres.
// [JS 안내] 예시 영화별 장르 태그 배열입니다. movies 배열과 순서가 대응합니다.
const genreTags = [['SF', '모험'], ['드라마', '역사'], ['액션', 'SF', '모험'], ['SF', '모험', '드라마'], ['드라마', '스릴러', '코미디'], ['로맨스', '드라마', '코미디', '음악'], ['SF', '모험', '드라마'], ['SF', '드라마', '미스터리'], ['SF', '스릴러', '드라마'], ['드라마', '음악'], ['범죄', '스릴러', '드라마'], ['애니메이션', '로맨스', '드라마', '판타지']];
// [JS 안내] 장르 카드 링크와 배경 이미지 경로를 조합합니다. n은 표시할 최대 카드 수입니다.
const genreGrid = (n = 20) => `<div class="grid genres">${genres.slice(0, n).map((g, i) => `<a href="#genre?g=${i}" class="genre" style="--genre-art:url('${window.popcornAssetBase + 'genres/'}${i}.webp');--tone:${['#54333b', '#47365c', '#244b65', '#633c50', '#334b43'][i % 5]}">${esc(g)}</a>`).join('')}</div>`;
// [JS 안내] 선택 장르 칩, 최대 3개 안내 및 초기화 버튼의 HTML을 만듭니다. 실제 장르 동작은 kmrd-ui.js도 확인하세요.
const chips = () => `<div class="spread genre-controls"><small class="muted">선택한 장르를 모두 포함하는 영화 · 최대 3개</small><div class="row"><small class="gold">${selectedGenres.length} / 3개 선택</small>${action('초기화', 'genre-reset', 'secondary small')}</div></div><div class="row genre-chips">${genres.map((g, i) => `<button type="button" data-action="genre-toggle:${i}" class="chip ${selectedGenres.includes(g) ? 'active' : ''}" aria-pressed="${selectedGenres.includes(g)}">${esc(g)}${selectedGenres.includes(g) ? ' ×' : ''}</button>`).join('')}</div>`;
// [JS 안내] 예시 영화 목록에서 선택 장르를 모두 포함하는 항목을 추려 화면을 구성합니다. 운영 KMRD 검색과 구별하세요.
function genrePage() { const ids = movies.map((_, i) => i).filter(i => selectedGenres.every(g => genreTags[i].includes(g))); return wrap(`${title('영화 장르')}${chips()}<p class="muted" role="status">${selectedGenres.length ? esc(selectedGenres.join(' + ')) : '전체 영화'} · ${ids.length}편 (예시 영화 목록)</p>${ids.length ? grid(ids, false, true) : '<div class="panel empty"><div><h3>해당 장르의 영화가 없습니다.</h3><p class="muted">장르를 변경하거나 선택을 초기화해 주세요.</p></div></div>'}`); }
// [JS 안내] 공통 한 줄 입력란을 만드는 함수입니다. n은 이름, placeholder는 안내, type은 입력 형식, value는 초기값, extra는 추가 속성입니다.
const field = (n, placeholder = '', type = 'text', value = '', extra = '') => `<div class="field"><label>${n}</label><input type="${type}" placeholder="${placeholder || n + ' 입력'}" value="${esc(value)}" ${extra}></div>`;
// [JS 안내] 여러 줄 입력란(textarea)을 만드는 함수입니다. 기존 데이터는 esc로 안전하게 표시합니다.
const area = (n, p = '내용을 입력해주세요', value = '') => `<div class="field full"><label>${n}</label><textarea placeholder="${p}">${esc(value)}</textarea></div>`;
// [JS 안내] 선택 상자(select)와 옵션 목록을 생성합니다.
const select = (n, opts) => `<div class="field"><label>${n}</label><select>${opts.map(o => `<option>${o}</option>`).join('')}</select></div>`;
// [JS 안내] 기존 예시 페이지 번호 링크를 만듭니다. 실제 게시판 페이지 이동은 팀에서 서버 조회 규격에 맞게 연결해야 합니다.
const pages = () => `<div class="pagination">${['«', '‹', '1', '2', '3', '4', '5', '›', '»'].map(n => `<a href="#${screen}" data-page="${n}" class="${n === '1' ? 'active' : ''}">${n}</a>`).join('')}</div>`;
// [JS 안내] 표 제목과 각 행·열을 HTML로 만드는 템플릿입니다. 외부 사용자 입력을 직접 삽입하지 말고 안전한 출력 방식을 사용하세요.
const table = (heads, rows) => `<div class="table-wrap"><table><thead><tr>${heads.map(x => `<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(row => `<tr>${row.map(x => `<td>${x}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
// [JS 안내] 상태명과 색상 클래스를 가진 배지를 생성합니다.
const status = (s, c) => `<span class="status ${c}">${s}</span>`;
// [JS 안내] 예시 인물 배열을 이용해 인물 카드 템플릿을 만듭니다.
const person = (i) => { const j = i % people.length; return actualPerson({ name: people[j][0], tmdb_person_id: demoPersonIds[j] }, people[j][1]); };
// [JS 안내] 기존 화면 위에 팝업 배경과 대화상자를 추가합니다. role, aria-modal은 접근성을 위한 속성입니다.
const modal = (base, h, body, wide = false) => base + `<div class="overlay"><section role="dialog" aria-modal="true" class="modal ${wide ? 'wide' : ''}"><div class="spread"><h2>${h}</h2>${link(backFor(screen), '✕', 'btn ghost small')}</div>${body}</section></div>`;
// [JS 안내] 각 팝업 또는 오류 화면이 닫힐 때 돌아갈 페이지를 지정합니다.
const backFor = s => ({ 'login-error': 'login', 'id-error': 'find-id', 'password-error': 'find-password', 'post-error': 'post-new', 'add-movie': 'favorites', 'add-person': 'favorite-people', 'admin-movie-add': 'admin-movies', 'admin-movie-edit': 'admin-movies', 'admin-answer': 'admin-inquiries', 'admin-notice-detail': 'admin-notices' }[s] || 'home');
// [JS 안내] 로그인·회원가입 등 계정 화면의 공통 패널 구조를 만듭니다. 실제 인증 요청은 auth-ui.js 및 서버 담당입니다.
const auth = (h, d, body, wide = false) => header() + `<main class="auth"><section class="panel ${wide ? 'wide' : ''}">${brand()}<h1>${h}</h1><p class="muted">${d}</p>${body}</section></main>` + footer();
// v0.6: manual popular-film carousel (prototype ranking).
// [JS 안내] 초기 인기 영화 TOP 10 카드와 이동 버튼 템플릿입니다. 실제 인기 순위 데이터는 KMRD 관련 코드에서 확인하세요.
function popularCarousel() { return `<section class="popular-section" aria-label="인기 영화 TOP 10"><div class="spread section-head"><h2>인기 영화 TOP 10</h2><div class="row popular-controls"><small data-popular-range aria-live="polite">1–5 / 10</small><button type="button" class="btn secondary small" data-popular-step="-1" aria-label="이전 인기 영화" disabled>‹</button><button type="button" class="btn secondary small" data-popular-step="1" aria-label="다음 인기 영화">›</button></div></div><div class="popular-track" tabindex="0" aria-label="인기 영화 목록, 좌우로 이동 가능">${movies.slice(0, 10).map((_, i) => movie(i, i + 1)).join('')}</div></section>`; }
// [JS 안내] 인기 영화 캐러셀의 카드 표시 상태를 관찰하는 객체입니다.
let popularObserver;
// [JS 안내] 캐러셀 이동 버튼, 현재 표시 범위, 스크롤 상태를 연결합니다. PC와 모바일의 카드 이동에 영향을 줍니다.
function initPopular() { popularObserver?.disconnect(); const track = $('.popular-track'); if (!track)
    return; const section = track.closest('.popular-section'), cards = [...track.children]; if (cards.length < 2) {
    section.querySelectorAll('[data-popular-step]').forEach(b => b.disabled = true);
    const range = section.querySelector('[data-popular-range]');
    if (range)
        range.textContent = cards.length ? '1 / 1' : '';
    return;
} const step = () => cards[1].offsetLeft - cards[0].offsetLeft; const update = () => { const w = step(); if (!w)
    return; const first = Math.min(9, Math.max(0, Math.round(track.scrollLeft / w))); const count = Math.max(1, Math.round((track.clientWidth + 16) / w)); section.querySelector('[data-popular-range]').textContent = `${first + 1}–${Math.min(10, first + count)} / 10`; section.querySelector('[data-popular-step="-1"]').disabled = track.scrollLeft < 2; section.querySelector('[data-popular-step="1"]').disabled = track.scrollLeft >= track.scrollWidth - track.clientWidth - 2; }; track.addEventListener('scroll', update, { passive: true }); section.querySelectorAll('[data-popular-step]').forEach(b => b.onclick = () => { const w = step(); const count = Math.max(1, Math.round((track.clientWidth + 16) / w)); track.scrollBy({ left: Number(b.dataset.popularStep) * w * count, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' }); }); if ('ResizeObserver' in window) {
    popularObserver = new ResizeObserver(update);
    popularObserver.observe(track);
} update(); }
// User avatar is independent of movie-person profile images.
