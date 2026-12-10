/**
 * PC·모바일 반응형 메뉴
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// v1.0: responsive menus, six-card previews and modal isolation.
// [JS 안내] 화면 너비가 800px 이하인지 감지하는 미디어 쿼리입니다. 모바일 메뉴 기준 변경 시 CSS와 함께 확인하세요.
const mobileMedia = matchMedia('(max-width: 800px)');
// [JS 안내] 현재 화면이 모바일형 배치 조건에 해당하는지 반환합니다.
function compactMode() { return mobileMedia.matches; }
// [JS 안내] 모바일용 메뉴 및 예시 카드 표시를 조정하는 함수의 시작입니다. 아래 세부 처리를 확인하세요.
function responsiveMenus() {
    // [JS 안내] body에 compact-ui 클래스를 추가 또는 제거하여 CSS의 반응형 스타일을 적용합니다.
    document.body.classList.toggle('compact-ui', compactMode());
    // [JS 안내] AI 채팅의 왼쪽 과거 채팅 메뉴를 찾습니다.
    const chatSide = document.querySelector('#app .chat-layout > .side');
    // [JS 안내] 팀 관리 영역이 아니며 모바일 메뉴가 아직 없을 때만 생성합니다.
    if (chatSide && !backendOwned(chatSide) && !chatSide.querySelector('.history-toggle')) {
        // [JS 안내] 기존 채팅 기록 제목과 링크를 찾아 배열에 저장합니다.
        const label = chatSide.querySelector('small'), links = [...chatSide.querySelectorAll('a[data-action="chat-history"]')];
        // [JS 안내] 모바일 채팅 기록 펼치기/접기 버튼과 목록을 생성하고 클릭에 따라 상태를 변경합니다.
        if (label) {
            label.classList.add('history-desktop-label');
            const toggle = document.createElement('button');
            toggle.type = 'button';
            toggle.className = 'history-toggle btn secondary';
            toggle.setAttribute('aria-expanded', 'false');
            toggle.setAttribute('aria-controls', 'mobile-chat-history');
            toggle.textContent = '과거 채팅 기록 ▾';
            label.after(toggle);
            const list = document.createElement('div');
            list.className = 'history-links';
            list.id = 'mobile-chat-history';
            toggle.after(list);
            links.forEach(a => list.append(a));
            toggle.onclick = () => { const open = toggle.getAttribute('aria-expanded') !== 'true'; toggle.setAttribute('aria-expanded', String(open)); toggle.textContent = '과거 채팅 기록 ' + (open ? '▴' : '▾'); list.classList.toggle('expanded', open); };
        }
    }
    // [JS 안내] 마이페이지의 왼쪽 메뉴 영역을 찾습니다.
    const accountSide = document.querySelector('#app .account-layout > .side');
    // [JS 안내] 팀 관리 영역과 중복 생성 여부를 검사합니다.
    if (accountSide && !backendOwned(accountSide) && !accountSide.querySelector('.account-mobile-menu')) {
        // [JS 안내] 기존 메뉴 링크로 모바일 선택 상자(select)를 만들고 선택 변경 시 페이지를 이동합니다.
        const links = [...accountSide.querySelectorAll('a[data-nav]')];
        if (links.length) {
            const label = document.createElement('label');
            label.className = 'account-mobile-menu';
            const select = document.createElement('select');
            select.setAttribute('aria-label', '마이페이지 메뉴');
            links.forEach(a => { const option = document.createElement('option'); option.value = a.dataset.nav; option.textContent = a.textContent; select.append(option); });
            select.value = links.find(a => a.classList.contains('active'))?.dataset.nav || links[0].dataset.nav;
            select.onchange = () => navigate(select.value);
            label.append(select);
            accountSide.prepend(label);
        }
    }
    // [JS 안내] 메인 또는 로딩 화면에서 각 영화 섹션을 순회합니다. 기존 시안 카드 보정 로직입니다.
    if (['home', 'loading'].includes(screen))
        document.querySelectorAll('#app main > section').forEach(sec => {
            // [JS 안내] 섹션 제목과 영화 그리드가 있는지, 이미 처리했는지 검사합니다.
            const heading = sec.querySelector('h2'), gridEl = sec.querySelector('.movies');
            if (!heading || !gridEl || gridEl.dataset.mobileSix)
                return;
            // [JS 안내] 제목에서 장르명을 읽고 장르 배열에 있는지 검사한 뒤 처리 완료 표시를 설정합니다.
            const genre = heading.textContent.replace(/ 영화$/, '').trim();
            if (!genres.includes(genre))
                return;
            gridEl.dataset.mobileSix = '1';
            // [JS 안내] 현재 그리드 안에 이미 표시된 영화 ID들을 중복 방지용 Set에 저장합니다.
            const current = new Set([...gridEl.querySelectorAll('[data-artwork]')].map(n => Number(n.dataset.artwork)));
            // [JS 안내] 예시 영화 중 현재 장르에 맞는 카드 번호만 추립니다.
            const matching = movies.map((_, i) => i).filter(i => genreTags[i].includes(genre));
            // Keep desktop examples unchanged. On mobile, show only actual catalog-tag matches, up to six.
            // [JS 안내] 장르에 맞지 않는 기존 예시 카드는 모바일 숨김용 클래스로 구분합니다.
            [...gridEl.children].forEach(card => { const id = Number(card.querySelector('[data-artwork]')?.dataset.artwork); if (!matching.includes(tmdbIds.indexOf(id)))
                card.classList.add('desktop-genre-example'); });
            // [JS 안내] 현재 표시된 장르 일치 영화의 개수를 계산합니다.
            let count = [...current].filter(id => matching.includes(tmdbIds.indexOf(id))).length;
            // [JS 안내] 중복을 피하면서 최대 6개까지 예시 카드를 보충합니다. 실제 영화 목록 생성 규칙은 kmrd-ui.js도 확인하세요.
            for (const i of matching) {
                if (count >= 6)
                    break;
                if (current.has(tmdbIds[i]))
                    continue;
                const t = document.createElement('template');
                t.innerHTML = movie(i);
                const card = t.content.firstElementChild;
                card.classList.add('mobile-extra');
                gridEl.append(card);
                count++;
            }
        });
    // [JS 안내] 검색 화면의 장르 카드에 모바일용 예시 카드를 필요한 경우 한 번만 추가합니다.
    if (screen === 'search') {
        const gridEl = document.querySelector('#app main .genres');
        if (gridEl && !gridEl.dataset.mobileSix) {
            gridEl.dataset.mobileSix = '1';
            const t = document.createElement('template');
            t.innerHTML = genreGrid(6);
            const card = t.content.querySelector('.genres').lastElementChild;
            card.classList.add('mobile-extra');
            gridEl.append(card);
        }
    }
    // [JS 안내] 새로 만든 메뉴와 카드 링크도 실제 주소로 정리합니다.
    rewriteLinks();
}
