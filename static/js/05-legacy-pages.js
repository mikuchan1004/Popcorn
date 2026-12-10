/**
 * 계정/게시판/관리자 등 기존 시안 화면 함수
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// [JS 안내] 로그인·회원가입·아이디 찾기·비밀번호 찾기의 기존 템플릿 분기입니다. 정적 HTML과 auth-ui.js의 실제 입력 검증 및 인증 연동을 우선 확인하세요.
const authForm = (s) => { if (s === 'login')
    return auth('로그인', '당신의 취향을 발견하는 영화 이야기', `<form class="form" data-form="login">${field('아이디')}${field('비밀번호', '', 'password')}<button class="btn">로그인</button><div class="links">${link('find-id', '아이디 찾기')}${link('find-password', '비밀번호 찾기')}</div>${btn('회원가입', 'signup', 'secondary')}</form>`); if (s === 'signup')
    return auth('회원가입', '나의 영화 취향을 만들어보세요.', `<form class="form two" data-form="demo">${field('이름')}${field('이메일', '', 'email')}${field('아이디')}${action('아이디 중복확인', 'demo', 'secondary')}${field('비밀번호', '', 'password')}${field('비밀번호 확인', '', 'password')}${field('닉네임')}<div></div><div class="panel full"><div class="spread"><h3>좋아하는 영화</h3>${btn('정하러가기', 'add-movie', 'small secondary')}</div></div><div class="panel full"><div class="spread"><h3>좋아하는 배우</h3>${btn('정하러가기', 'add-person', 'small secondary')}</div></div><div class="panel full"><h3>회원가입 관련 규정</h3><p class="muted">이용약관 및 개인정보 처리방침 표시 영역 (예시)</p><label class="row" style="margin-top:10px"><input type="checkbox" required> 동의합니다.</label></div><div class="row full"><button class="btn">회원가입</button>${btn('취소', 'login', 'secondary')}</div></form>`, true); let id = s === 'find-id'; return auth(id ? '아이디 찾기' : '비밀번호 찾기', id ? '아이디가 기억이 안 나세요?' : '비밀번호가 기억이 안 나세요?', `<form class="form" data-form="${id ? 'find-id' : 'find-password'}">${field('이름')}${field('이메일', '', 'email')}${id ? '' : field('아이디')}<button class="btn">찾기</button><div class="links">${link('login', '돌아가기')}${link(id ? 'find-password' : 'find-id', id ? '비밀번호 찾기' : '아이디 찾기')}</div></form>`); };
// [JS 안내] 마이페이지 왼쪽 메뉴 링크 목록을 구성하고 현재 메뉴를 강조합니다.
function accountSide(active) { return `<nav class="side panel">${[['mypage', '마이페이지'], ['account', '계정 정보'], ['recommendations', '추천 리스트'], ['favorites', '좋아하는 영화'], ['favorite-people', '좋아하는 배우'], ['watchlist', '관심가는 영화'], ['inquiry-list', '문의 내역'], ['withdraw', '회원탈퇴']].map(([s, t]) => link(s, t, active === s ? 'active' : '')).join('')}</nav>`; }
// [JS 안내] 마이페이지 메뉴와 본문을 공통 레이아웃으로 묶습니다.
const accountWrap = (body) => wrap(`<div class="account-layout">${accountSide(screen)}<div class="stack">${body}</div></div>`);
// [JS 안내] 좋아하는 영화/배우 탭과 목록의 기존 시안 템플릿입니다. 실제 DB 목록은 팀에서 연동해야 합니다.
function favorites(isPerson) { return accountWrap(`${title(isPerson ? '좋아하는 배우' : '좋아하는 영화')}<div class="spread"><div class="row">${btn('좋아하는 영화', 'favorites', isPerson ? 'secondary small' : 'small')}${btn('좋아하는 배우', 'favorite-people', isPerson ? 'small' : 'secondary small')}</div>${btn('＋ 추가하기', isPerson ? 'add-person' : 'add-movie')}</div><div class="grid ${isPerson ? 'people-list' : 'movies'}">${[0, 1, 2, 3].map(i => `<div class="panel" style="padding:12px">${isPerson ? person(i) : movie(i)}<div class="row" style="margin-top:12px">${btn('바로가기', isPerson ? 'person-results' : 'detail', 'small secondary')}${action('삭제하기', 'remove-card', 'small danger')}</div></div>`).join('')}</div>`); }
// [JS 안내] 마이페이지 시안의 프로필·활동 내역 영역입니다. 실제 회원 정보는 서버에서 받아와야 합니다.
function mypage() { return accountWrap(`${title('마이페이지', '어서오세요! 영화광님.')}<div class="panel spread"><div class="person">${avatarMarkup('account-avatar')}<div><h2>영화광님</h2><small>popcorn@example.com · 예시 계정</small></div></div><div class="row">${action('프로필 이미지 변경', 'user-avatar-edit', 'small secondary')}${btn('계정 정보 수정', 'account', 'secondary')}</div></div><div class="grid links-grid">${[['recommendations', '✦ 추천 리스트', 'AI 채팅 기록'], ['favorites', '♡ 좋아하는 영화 · 배우', '나의 취향 관리'], ['support', '문의 보내기', '문의 작성 및 내역 확인'], ['watchlist', '관심가는 영화', '관심목록 확인']].map(([s, h, d]) => link(s, `<h3>${h}</h3><p class="muted">${d}</p><span class="arrow">→</span>`, 'panel link-card')).join('')}</div><section>${heading('관심가는 영화', 'watchlist')}${grid([1, 5, 9, 3, 0])}</section><div class="spread">${btn('메인페이지로', 'home', 'secondary')}${link('withdraw', '회원탈퇴', 'danger-text')}</div>`); }
// [JS 안내] AI 채팅 화면의 기존 템플릿입니다. 실제 추천 모델 호출 및 채팅 저장 기능은 팀 구현 영역입니다.
function ai() { return wrap(`<div class="chat-layout"><aside class="panel side"><button class="btn purple" data-action="new-chat">＋ 새 채팅</button><small>과거 채팅 기록</small>${['SF 영화 추천', '주말에 볼 영화', '감동적인 영화 추천', '공포 영화 추천', '놀란 감독 영화'].map(x => `<a href="#ai" data-action="chat-history">${x}</a>`).join('')}</aside><section class="panel chat"><div><span class="eyebrow purple-text">✦ POPCORN AI</span><h1>오늘은 어떤 영화를 볼까요?</h1><p class="muted">영화 검색, 장르 탐색, 영화 추천을 해드릴게요.</p></div><div class="bubble">인터스텔라 같은 SF 영화 추천해줘.</div><div id="chatResponse"><h3 class="purple-text">✦ POPCORN AI</h3><p style="margin:10px 0 16px">우주 탐험과 깊이 있는 이야기를 좋아한다면 다음 영화를 추천해 드려요. (예시)</p>${grid([6, 7, 8])}</div><form class="chat-input" data-form="chat"><input placeholder="무엇이든 물어보세요" aria-label="AI 질문"><button class="btn purple">전송 ↑</button></form></section></div>`); }
// [JS 안내] 기존 게시글과 공지사항 예시 배열입니다. 실제 posts/notices 데이터가 아닙니다.
const postRows = [['105', '인생 영화 추천받습니다!', '영화광', '2026.11.25', '42'], ['104', '인터스텔라 다시 보고 왔어요.', '팝콘러버', '2026.11.24', '31'], ['103', '요즘 볼 만한 SF 영화', '무비홀릭', '2026.11.23', '28'], ['102', '영화관 vs 집에서 영화 보기', '시네마', '2026.11.22', '57']];
const notices = [['1', '공지사항입니다.', '2026.11.19', '5'], ['2', '영화 DB 정기 갱신일 안내', '2026.11.19', '15'], ['3', '영화 DB 추가 요청 절차 안내', '2026.11.19', '25'], ['4', '별점 테러 의심 신고 절차 안내', '2026.11.19', '27'], ['5', '안드로이드 앱 출시 기념 이벤트 안내', '2026.11.19', '45']];
// [JS 안내] 게시판 및 공지사항의 기존 목록 템플릿입니다. 일반 정적 페이지는 HTML의 tbody와 팀 전용 API를 수정하세요.
function board(notice = false) { return wrap(`${title(notice ? '공지사항' : '자유게시판')}<div class="spread"><div class="tabs" style="margin:0">${link('board', '자유게시판', notice ? '' : 'active')}${link('notices', '공지사항', notice ? 'active' : '')}</div>${btn('＋ 글쓰기', 'post-new')}</div>${notice ? table(['번호', '제목', '작성자', '작성일'], notices.map(r => [r[0], link('post-detail', r[1]), '관리자', r[2]])) : table(['번호', '제목', '작성자', '작성일', '조회수'], postRows.map(r => [r[0], link('post-own', r[1]), ...r.slice(2)]))}${pages()}${notice ? '' : `<form class="row" data-form="demo"><select aria-label="검색 조건" style="width:auto"><option>제목</option><option>작성자</option></select><input placeholder="검색어 입력" style="max-width:300px"><button class="btn">검색</button></form>`}`); }
// [JS 안내] 게시글 작성·수정·상세 화면의 기존 템플릿입니다. 실제 CRUD 저장과 작성자 권한 확인은 팀 서버에서 처리합니다.
function post(s) { let view = s === 'post-detail' || s === 'post-own', edit = s === 'post-edit'; return wrap(`${title(view ? '게시글 상세' : edit ? '게시글 수정' : '게시글 작성')}<section class="panel"><form class="form" data-form="post">${field('제목', '제목 입력', 'text', view || edit ? '인생 영화 추천받습니다!' : '', view ? 'readonly' : '')}${view ? `<div class="row muted">글 번호 105 · 작성자 영화광 · 2026.11.25</div><div class="panel" style="min-height:220px">좋아하는 영화가 있다면 추천 부탁드립니다.</div>` : area('내용', '내용을 입력해주세요', edit ? '좋아하는 영화가 있다면 추천 부탁드립니다.' : '')}${view ? '' : `<label class="field">이미지 첨부<input type="file" accept="image/*"></label>`}<div class="row">${view ? s === 'post-own' ? `${action('삭제', 'demo', 'danger')}${btn('수정', 'post-edit')}${btn('돌아가기', 'board', 'secondary')}` : btn('돌아가기', 'board', 'secondary') : `${btn('취소', 'board', 'secondary')}<button class="btn">${edit ? '수정하기' : '올리기'}</button>`}</div></form></section>`); }
// [JS 안내] 고객지원 메뉴 카드와 이동 링크를 구성합니다.
function support() { return wrap(`${title('고객지원', '서비스 이용에 어떤 도움이 필요하신가요?')}<div class="grid links-grid">${[['faq', '자주 묻는 질문', 'FAQ'], ['inquiry', '문의 작성', '서비스에 대한 문의를 남겨주세요.'], ['inquiry-list', '문의 내역 확인', '답변 상태와 내역을 확인하세요.']].map(([s, h, d]) => link(s, `<h2>${h}</h2><p class="muted">${d}</p><span class="arrow">→</span>`, 'panel link-card')).join('')}</div>`); }
// [JS 안내] 문의 또는 건의 양식 템플릿입니다. 제목·내용·분류를 서버에 저장하는 기능은 팀에서 연결합니다.
function inquiry(s) { return wrap(`${title(s === 'suggestion' ? '건의사항 보내기' : '문의 작성')}<section class="panel"><form class="form" data-form="post">${select('문의 유형', ['문의 유형 선택', '일반 문의', '건의', '영화 DB 수정 요청'])}${field('제목', '문의 제목 입력')}${area('내용', '문의 내용을 자세히 입력해 주세요.')}<div class="row">${btn('돌아가기', 'support', 'secondary')}<button class="btn">${s === 'suggestion' ? '보내기' : '문의 작성 완료'}</button></div></form></section>`); }
// [JS 안내] 관리자 문의 목록의 기존 예시 데이터입니다. 실제 문의 내역은 DB에서 조회해야 합니다.
const inquiries = [['1', 'user01', '건의', '영화 DB 추가 요청드립니다.'], ['2', 'user02', '건의', '영화 DB 수정 및 삭제 요청드립니다.'], ['3', 'user01', '일반 문의', '별점 테러 가능?'], ['4', 'user02', '일반 문의', '서비스 관련 문의'], ['5', 'user01', '건의', '영화 포스터 수정 요청드립니다.']];
// [JS 안내] 관리자 대시보드·회원·영화·문의·공지 화면의 기존 시안 템플릿을 선택합니다. 실제 관리자 권한 및 변경은 서버에서 확인해야 합니다.
function adminBase() { let s = screen.replace('admin-movie-add', 'admin-movies').replace('admin-movie-edit', 'admin-movies').replace('admin-answer', 'admin-inquiries').replace('admin-notice-detail', 'admin-notices'); let body = ''; if (s === 'admin')
    body = `${title('대시보드', 'POPCORN 서비스 운영 현황 · 원본 예시 수치')}<div class="grid kpis">${[['총 회원 수', '10명'], ['답변 대기', '5건'], ['현재 보유 영화 DB', '992편']].map(([h, v]) => `<div class="panel kpi"><small>${h}</small><strong>${v}</strong></div>`).join('')}</div><section>${heading('최근 게시물 (최근 5개)')}${table(['번호', '구분', '작성자 ID', '닉네임', '제목', '작성일'], [['1', '공지', 'admin', '관리자', '공지사항입니다.', '2026.11.18'], ['1', '자유게시판', 'user01', '사용자1', '영화 추천 부탁드립니다.', '2026.11.18']])}</section>`;
else if (s === 'admin-users')
    body = `${title('회원관리')}<div class="spread"><span></span><input style="max-width:240px" placeholder="아이디 / 닉네임 검색"></div>${table(['회원 ID', '이름', '이메일', '상태', '경고', '관리'], [['admin', '관리자', 'admin@popcorn.com', '정상', '0'], ['user01', '사용자1', 'user01@example.com', '경고', '5'], ['user02', '사용자2', 'user02@example.com', '정지', '0']].map((r, i) => [...r.slice(0, 3), status(r[3], ['green', 'orange', 'red'][i]), r[4], `<div class="row">${action('경고 추가', 'demo', 'small secondary')}${action('경고 제거', 'demo', 'small secondary')}${action('회원정지', 'demo', 'small danger')}${action('회원삭제', 'demo', 'small danger')}</div>`]))}${pages()}`;
else if (s === 'admin-movies')
    body = `<div class="spread">${title('영화 DB 관리')}${btn('＋ 영화 추가', 'admin-movie-add')}</div><input placeholder="영화 제목 검색" style="max-width:320px">${table(['번호', '영화제목(한국어)', '영화제목(원제)', '장르', '제작년도', '제작국가', '상영일', '상영 등급', '관리'], [['1', '어벤져스: 엔드게임', 'Avengers: Endgame', 'SF/액션', '2019', '미국', '2019.04.24', '12세 이상 관람가'], ['2', '기생충', 'Parasite', '스릴러/코미디', '2019', '대한민국', '2019.05.30', '15세 이상 관람가'], ['3', '겨울왕국 2', 'Frozen 2', '애니메이션', '2019', '미국', '2019.11.21', '전체 관람가']].map(r => [...r, btn('관리', 'admin-movie-edit', 'small secondary')]))}${pages()}`;
else if (s === 'admin-inquiries')
    body = `<div class="spread">${title('문의관리')}${status('답변 대기 5건', 'orange')}</div><select style="max-width:180px"><option>전체</option><option>답변 대기</option><option>답변 완료</option></select>${table(['번호', '문의 접수자 ID', '분류', '제목', '상태', '관리'], inquiries.map(r => [...r, status('답변 대기', 'orange'), btn('답변하기', 'admin-answer', 'small secondary')]))}${pages()}`;
else
    body = `${title('공지사항 관리')}${table(['번호', '제목', '작성일', '조회수', '관리'], notices.map(r => [...r, btn('상세보기', 'admin-notice-detail', 'small secondary')]))}${pages()}`; return wrap(body, true); }
// [JS 안내] 관리자 영화 추가/수정, 문의 답변, 공지 상세 팝업의 기존 시안 템플릿입니다. 실제 저장 버튼은 담당 백엔드에 연결하세요.
function adminModal(s) { let b = adminBase(); if (s === 'admin-movie-edit' || s === 'admin-movie-add') {
    let edit = s.endsWith('edit');
    return modal(b, edit ? '영화 관리 팝업' : '영화 추가 팝업', `<form class="form two" data-form="demo">${field('영화 제목(한국)', '', 'text', edit ? '어벤져스: 엔드게임' : '')}${field('영화 제목(원제)', '', 'text', edit ? 'Avengers: Endgame' : '')}${field('장르', '', 'text', edit ? 'SF/액션' : '')}${field('제작년도', '', 'number', edit ? '2019' : '')}${field('상영일', '', 'date', edit ? '2019-04-24' : '')}${field('제작국가', '', 'text', edit ? '미국' : '')}${field('상영 등급', '', 'text', edit ? '12세 이상 관람가' : '')}<label class="field">영화 포스터<input type="file" accept="image/*"></label><div class="row full"><button class="btn">${edit ? '수정' : '추가'}</button>${edit ? action('삭제', 'demo', 'danger') : ''}${btn('취소', 'admin-movies', 'secondary')}</div></form>`, true);
} if (s === 'admin-answer')
    return modal(b, '문의 답변 팝업', `<form class="form two" data-form="demo">${field('문의 ID', '', 'text', '1', 'readonly')}${field('분류', '', 'text', '건의', 'readonly')}${field('문의 접수 ID', '', 'text', 'user01', 'readonly')}${field('문의 제목', '', 'text', '영화 DB 추가 요청', 'readonly')}${area('문의 내용', '', '등록되어 있는 영화의 종류가 너무 적어요.')}${area('답변 입력', '답변을 입력하세요')}<div class="row full"><button class="btn">답변 전달</button>${action('문의 삭제', 'demo', 'danger')}${btn('취소', 'admin-inquiries', 'secondary')}</div></form>`, true); return modal(b, '공지 상세 팝업', `<form class="form" data-form="demo">${field('번호', '', 'text', '1', 'readonly')}${field('작성일', '', 'date', '2026-11-19')}${field('제목', '', 'text', '공지사항입니다.')}${area('글 내용', '', '공지사항입니다.')}<div class="row"><button class="btn">수정</button>${action('삭제', 'demo', 'danger')}${btn('취소', 'admin-notices', 'secondary')}</div></form>`, true); }
// [JS 안내] 페이지 ID에 따라 화면 템플릿을 선택하는 분기 함수입니다. 정적 HTML을 사용하는 화면과 구별하여 수정하세요.
function render(s) { switch (s) {
    case 'home': return home();
    case 'loading': return home() + `<div class="overlay"><div class="panel empty" style="min-height:0"><div><div class="spinner"></div><p>영화 목록을 불러오는 중입니다.</p><div style="margin-top:16px">${btn('닫기', 'home', 'secondary small')}</div></div></div></div>`;
    case 'search': return search();
    case 'genres': return wrap(`${title('영화 장르', '좋아하는 장르를 찾아보세요.')}${genreGrid()}`);
    case 'genre': return genrePage();
    case 'results': return results(false);
    case 'person-results': return results(true);
    case 'person-films': return filmographyPage();
    case 'detail': return detail();
    case 'credits': return wrap(`${title('출연 / 제작', selectedTitle())}${dataNote()}${creditList(true)}${btn('돌아가기', 'detail', 'secondary')}`);
    case 'movie-info': return movieInfo();
    case 'login':
    case 'signup':
    case 'find-id':
    case 'find-password': return authForm(s);
    case 'login-error':
    case 'id-error':
    case 'password-error': return modal(authForm(backFor(s)), '입력 확인', `<p class="danger-text">${s === 'login-error' ? '아이디 또는 비밀번호가 틀렸습니다.' : s === 'id-error' ? '이름 또는 이메일을 확인해주세요.' : '입력이 잘못되었습니다. 다시 확인해주세요.'}</p>${btn('닫기', backFor(s))}`);
    case 'withdraw': return auth('회원탈퇴', '아직 팝콘이 안 식었는데...', `<div class="stack" style="margin-top:24px;text-align:center"><div style="font-size:64px">🍿</div><h2>정말 탈퇴하실 건가요?</h2>${btn('탈퇴하기', 'withdraw-confirm', 'danger')}${btn('취소하기', 'mypage', 'secondary')}</div>`);
    case 'withdraw-confirm': return auth('회원탈퇴', '본인 확인 후 탈퇴를 진행합니다.', `<form class="form" data-form="demo">${field('아이디')}${field('비밀번호', '', 'password')}<button class="btn danger">탈퇴하기</button>${btn('취소하기', 'mypage', 'secondary')}</form>`);
    case 'ai': return ai();
    case 'mypage': return mypage();
    case 'account': return accountWrap(`${title('계정 정보')}${profileSettings()}<section class="panel"><form class="form two" data-form="demo">${field('아이디', '', 'text', 'popcorn', 'readonly')}${field('이름', '', 'text', '영화광')}${field('이메일', '', 'email', 'popcorn@example.com')}${field('닉네임', '', 'text', '영화광')}${field('새 비밀번호', '', 'password')}${field('비밀번호 확인', '', 'password')}<div class="row full"><button class="btn">수정하기</button>${btn('돌아가기', 'mypage', 'secondary')}</div></form></section>`);
    case 'recommendations': return accountWrap(`${title('추천 리스트', 'AI의 추천 채팅 리스트')}<div class="grid links-grid">${['SF 영화 추천', '주말에 볼 영화', '감동적인 영화 추천', '공포 영화 추천', '놀란 감독의 영화'].map((t, i) => `<div class="panel stack"><span class="purple-text">✦ 추천 채팅 ${i + 1}</span><h3>${t}</h3>${btn('바로가기', 'ai', 'purple')}</div>`).join('')}</div>`);
    case 'watchlist': return accountWrap(`${title('관심가는 영화', '영화광님의 관심을 끄는 영화')}${grid([0, 1, 2, 3, 4, 5, 6, 7])}`);
    case 'favorites':
    case 'favorite-people': return favorites(s === 'favorite-people');
    case 'add-movie':
    case 'add-person': {
        let p = s === 'add-person';
        return modal(favorites(p), p ? '배우 선택' : '영화 선택', `<form class="search-large" data-form="demo"><input placeholder="${p ? '배우 이름' : '영화 제목'} 입력"><button class="btn">검색</button></form><div class="grid ${p ? 'people-list' : 'movies'}">${[0, 1, 2, 3].map(i => `<div class="panel" style="padding:10px">${p ? person(i) : movie(i)}<div style="margin-top:12px">${action('추가하기', 'demo', 'small')}</div></div>`).join('')}</div>${btn('닫기', p ? 'favorite-people' : 'favorites', 'secondary')}`, true);
    }
    case 'board':
    case 'notices': return board(s === 'notices');
    case 'post-new':
    case 'post-edit':
    case 'post-detail':
    case 'post-own': return post(s);
    case 'post-error': return modal(post('post-new'), '필수 입력 확인', `<p class="danger-text">글 내용 및 제목은 필수입니다.</p>${btn('닫기', 'post-new')}`);
    case 'support': return support();
    case 'faq': return wrap(`${title('자주 묻는 질문', 'FAQ · 구성 예시')}<section class="panel stack">${[['영화를 어떻게 검색하나요?', '헤더의 검색창에서 영화 또는 인물을 검색하세요.'], ['AI 추천은 어떻게 사용하나요?', 'AI 추천 메뉴에서 원하는 영화의 특징을 질문하세요.'], ['영화 정보가 잘못되어 있어요.', '문의 작성 메뉴에서 수정 요청을 보내주세요.']].map(([a, b]) => `<details><summary>${a}</summary><p class="muted" style="margin-top:10px">${b}</p></details>`).join('')}</section>${btn('돌아가기', 'support', 'secondary')}`);
    case 'inquiry':
    case 'suggestion': return inquiry(s);
    case 'inquiry-list': return wrap(`${title('문의 내역', '영화광님의 문의 내역 확인')} ${table(['문의 제목', '문의 일자', '답변 상태'], inquiries.map((r, i) => [r[3], `2026.11.${24 - i}`, status(i % 2 ? '답변 대기' : '답변 완료', i % 2 ? 'orange' : 'green')]))}${pages()}${btn('문의 작성', 'inquiry')}`);
    case 'admin':
    case 'admin-users':
    case 'admin-movies':
    case 'admin-inquiries':
    case 'admin-notices': return adminBase();
    case 'admin-movie-add':
    case 'admin-movie-edit':
    case 'admin-answer':
    case 'admin-notice-detail': return adminModal(s);
    case 'forbidden': return wrap(`<section class="panel empty"><div><div style="font-size:54px;color:var(--red)">⚠</div><h1>403</h1><h2>관리자가 아니시네요?</h2><p class="muted">이 페이지에 접근할 권한이 없습니다.</p><div style="margin-top:18px">${btn('메인페이지로', 'home')}</div></div></section>`);
    default: return home();
} }
