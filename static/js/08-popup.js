/**
 * 팝업 배경 잠금 및 포커스
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// [JS 안내] 현재 팝업 및 기존 스크롤·포커스 상태를 보관하는 변수입니다.
let popupLock = null;
// [JS 안내] 열린 dialog, 기존 overlay, API 로딩 요소를 찾아 현재 활성 팝업을 반환합니다.
function activePopup() { return document.querySelector('dialog[open]') || document.querySelector('#app .overlay') || document.querySelector('#popcorn-api-loading'); }
// [JS 안내] 팝업 내부에서 키보드로 선택 가능한 요소만 찾습니다. 화면에 보이지 않거나 inert인 요소는 제외합니다.
function focusableIn(el) { return [...el.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')].filter(x => x.getClientRects().length && !x.closest('[inert]')); }
// [JS 안내] 팝업이 열리거나 닫힐 때 배경 조작을 제한하거나 해제하는 함수입니다.
function syncPopupLock() {
    // [JS 안내] 현재 팝업이 이전과 같으면 중복 처리하지 않습니다.
    const pop = activePopup();
    if (popupLock?.pop === pop)
        return;
    // [JS 안내] 이전 팝업이 닫혔다면 배경 비활성화와 스크롤 잠금을 해제하고 원래 포커스를 복원합니다.
    if (popupLock) {
        const old = popupLock;
        popupLock = null;
        old.inert.forEach(el => el.inert = false);
        document.documentElement.classList.remove('popup-lock');
        document.body.classList.remove('popup-lock');
        document.body.style.top = old.top;
        window.scrollTo(0, old.y);
        if (old.focus?.isConnected)
            old.focus.focus({ preventScroll: true });
    }
    // [JS 안내] 활성 팝업이 없으면 추가 작업 없이 종료합니다.
    if (!pop)
        return;
    // [JS 안내] 팝업을 열기 전 스크롤 위치, 포커스, 비활성화할 요소 목록을 준비합니다.
    const y = window.scrollY, oldFocus = document.activeElement, inert = [];
    // [JS 안내] 팝업 주변 요소를 inert로 지정하여 클릭·키보드 조작을 막습니다. 스크립트와 스타일은 제외합니다.
    for (let el = pop; el && el !== document.body; el = el.parentElement) {
        for (const sibling of el.parentElement.children) {
            if (sibling !== el && !sibling.inert && !['SCRIPT', 'STYLE'].includes(sibling.tagName)) {
                sibling.inert = true;
                inert.push(sibling);
            }
        }
    }
    // [JS 안내] 기존 상태를 저장하고 popup-lock 클래스로 배경 스크롤을 차단합니다.
    popupLock = { pop, y, top: document.body.style.top, inert, focus: oldFocus };
    document.body.style.top = `-${y}px`;
    document.documentElement.classList.add('popup-lock');
    document.body.classList.add('popup-lock');
    // [JS 안내] overlay 내부 요소에 대화상자 역할과 키보드 포커스를 지정합니다.
    if (pop.classList.contains('overlay')) {
        const inner = pop.querySelector('.modal') || pop.firstElementChild;
        if (inner) {
            inner.setAttribute('tabindex', '-1');
            inner.setAttribute('role', 'dialog');
            inner.setAttribute('aria-modal', 'true');
            if (screen === 'loading')
                inner.setAttribute('aria-label', '영화 목록 로딩');
            inner.focus({ preventScroll: true });
        }
    }
}
// [JS 안내] 별도 HTML로 만들어진 팝업 및 로딩 화면의 페이지 ID 목록입니다.
const popupPages = new Set(['loading', 'login-error', 'id-error', 'password-error', 'post-error', 'add-movie', 'add-person', 'admin-movie-add', 'admin-movie-edit', 'admin-answer', 'admin-notice-detail']);
// [JS 안내] 팝업에서 돌아올 위치를 기록하는 브라우저 세션 저장 키입니다. 검토 상태를 분리합니다.
const popupReturnKey = 'popcorn.popup.return.v1' + (popcornReview ? '.review' : '');
// [JS 안내] 복원할 스크롤 위치를 임시 보관합니다.
let restoredPopupY = null;
// [JS 안내] 팝업이 아닌 화면으로 돌아오면 저장된 스크롤 위치를 복구하고 사용한 기록을 제거합니다.
function restorePopupReturn() { if (popupPages.has(screen))
    return; try {
    const saved = JSON.parse(sessionStorage.getItem(popupReturnKey) || 'null');
    if (saved?.page === screen && Number.isFinite(saved.y)) {
        restoredPopupY = saved.y;
        sessionStorage.removeItem(popupReturnKey);
        requestAnimationFrame(() => window.scrollTo(0, restoredPopupY));
    }
}
catch { } }
// [JS 안내] 일반 화면에서 팝업 페이지로 이동할 때 현재 페이지와 스크롤 위치를 저장합니다.
function rememberPopupReturn(target) { const destination = target?.split('?')[0]; if (!popupPages.has(screen) && popupPages.has(destination)) {
    try {
        sessionStorage.setItem(popupReturnKey, JSON.stringify({ page: screen, y: window.scrollY }));
    }
    catch { }
} }
// [JS 안내] 캡처 단계에서 팝업 바깥 클릭을 막고 팝업 이동 시 돌아올 위치를 기록합니다.
document.addEventListener('click', e => { const pop = activePopup(); if (pop && !pop.contains(e.target)) {
    e.preventDefault();
    e.stopImmediatePropagation();
    return;
} if (!pop && !backendOwned(e.target)) {
    const a = e.target.closest('a[data-nav]');
    if (a)
        rememberPopupReturn(a.dataset.nav);
} }, true);
// [JS 안내] 팝업에서 Tab 키가 배경 요소로 이동하지 않도록 포커스 순환을 제한합니다.
document.addEventListener('keydown', e => { const pop = activePopup(); if (!pop)
    return; if (e.key === 'Tab' && pop.classList.contains('overlay')) {
    const items = focusableIn(pop);
    if (!items.length) {
        e.preventDefault();
        return;
    }
    const i = items.indexOf(document.activeElement);
    if (i === -1 || (e.shiftKey && i === 0) || (!e.shiftKey && i === items.length - 1)) {
        e.preventDefault();
        items[e.shiftKey ? items.length - 1 : 0].focus();
    }
} }, true);
// [JS 안내] 포커스가 팝업 밖으로 벗어나면 팝업 내부로 되돌립니다.
document.addEventListener('focusin', e => { const pop = activePopup(); if (pop && !pop.contains(e.target)) {
    (focusableIn(pop)[0] || pop.querySelector('.modal,.panel') || pop).focus({ preventScroll: true });
} }, true);
// [JS 안내] 팝업 추가·제거 또는 open 속성 변경을 관찰해 배경 잠금 상태를 자동 갱신합니다.
new MutationObserver(syncPopupLock).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['open'] });
// [JS 안내] 화면 크기가 변경되면 모바일 메뉴와 이미지 처리를 갱신합니다.
mobileMedia.addEventListener('change', () => { responsiveMenus(); hydrateArtwork(); });
