/**
 * 사용자 프로필 이미지와 브라우저 저장
 * 기존 코드 실행 순서를 유지한 공통 파일입니다. 다른 파일과 전역 함수/변수를 공유합니다.
 * [학습] 기존 [JS 안내] 주석을 따라 읽고, DB 작업은 해당 API를 서버에 구현합니다.
 */
// [JS 안내] 브라우저에 저장하는 시안용 사용자 프로필 사진의 키입니다. 검토/미리보기와 일반 상태의 키를 구분하며 실제 회원 DB가 아닙니다.
const USER_AVATAR_KEY = 'popcorn.demo.user-avatar.v1' + (popcornReview ? '.review' : '');
// [JS 안내] 사용자 기본 프로필 SVG 아이콘입니다. 배우 프로필 사진과 별개입니다.
const userIcon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/></svg>';
// [JS 안내] 브라우저에 저장된 JPEG 데이터가 올바른 형식과 길이인지 검사해 불러옵니다.
let userAvatar = '';
try {
    const v = localStorage.getItem(USER_AVATAR_KEY) || '';
    if (/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(v) && v.length < 500000)
        userAvatar = v;
}
catch { }
// [JS 안내] 등록된 사용자 사진이 있으면 이미지, 없으면 기본 아이콘을 반환합니다.
const avatarContent = () => userAvatar ? `<img src="${esc(userAvatar)}" alt="">` : userIcon;
// [JS 안내] 사용자 프로필 표시 요소를 생성합니다. data-user-avatar는 동기화 코드에서 사용합니다.
const avatarMarkup = (cls = '') => `<span class="user-avatar ${cls}" data-user-avatar>${avatarContent()}</span>`;
// [JS 안내] 현재 페이지의 사용자 프로필 표시 요소를 갱신합니다. 팀에서 직접 관리하는 요소는 제외합니다.
function syncUserAvatar() { document.querySelectorAll('[data-user-avatar]').forEach(el => { if (!backendOwned(el))
    el.innerHTML = avatarContent(); }); }
// [JS 안내] 사진 데이터를 localStorage에 저장하거나 제거하고 화면을 갱신합니다. 실제 회원별 DB 저장은 별도 개발 대상입니다.
function storeUserAvatar(value) { try {
    if (value)
        localStorage.setItem(USER_AVATAR_KEY, value);
    else
        localStorage.removeItem(USER_AVATAR_KEY);
    userAvatar = value;
    syncUserAvatar();
    return true;
}
catch {
    toast('브라우저 저장 공간 또는 권한을 확인해 주세요.');
    return false;
} }
// [JS 안내] 프로필 이미지 설정 영역의 화면 템플릿입니다.
function profileSettings() { return `<section class="panel spread user-profile-settings"><div class="person">${avatarMarkup('account-avatar')}<div><h2>프로필 이미지</h2><small>이미지를 직접 등록하거나 기본 아이콘을 사용할 수 있습니다.</small></div></div><div class="row">${action('프로필 이미지 변경', 'user-avatar-edit', 'secondary')}${action('기본 이미지로 변경', 'user-avatar-reset', 'small secondary')}</div></section>`; }
// [JS 안내] 프로필 이미지 편집 대화상자를 만들고 파일 선택·미리보기·저장·취소를 처리합니다. 실제 회원 인증 및 저장은 별도 연동해야 합니다.
function editUserAvatar() { if (document.querySelector('#user-avatar-dialog'))
    return; const d = document.createElement('dialog'); d.id = 'user-avatar-dialog'; d.className = 'user-avatar-dialog'; d.innerHTML = `<div class="stack"><div class="spread"><h2 id="avatar-dialog-title">프로필 이미지 변경</h2><button type="button" class="btn secondary small" data-close aria-label="닫기">×</button></div><label class="field">이미지 선택 (JPG, PNG, WEBP · 최대 10MB)<input type="file" accept="image/jpeg,image/png,image/webp" data-file></label><canvas width="256" height="256" aria-label="원형 프로필 이미지 미리보기"></canvas><p class="muted">확대와 위치를 조절해 원하는 영역을 선택하세요.</p><label class="field">확대<input type="range" min="1" max="3" step="0.05" value="1" data-zoom disabled></label><label class="field">좌우 위치<input type="range" min="0" max="100" value="50" data-x disabled></label><label class="field">상하 위치<input type="range" min="0" max="100" value="50" data-y disabled></label><p role="status" data-message class="muted"></p><div class="row"><button type="button" class="btn" data-save disabled>저장하기</button><button type="button" class="btn secondary" data-close>취소</button></div></div>`; d.setAttribute('aria-labelledby', 'avatar-dialog-title'); document.body.append(d); const q = s => d.querySelector(s), canvas = q('canvas'), ctx = canvas.getContext('2d'), controls = [q('[data-zoom]'), q('[data-x]'), q('[data-y]')]; let image = null, objectURL = '', request = 0; ctx.fillStyle = '#252833'; ctx.fillRect(0, 0, 256, 256); if (userAvatar) {
    const previous = new Image();
    previous.onload = () => { if (!image)
        ctx.drawImage(previous, 0, 0, 256, 256); };
    previous.src = userAvatar;
} function draw() { if (!image)
    return; const scale = Math.max(256 / image.naturalWidth, 256 / image.naturalHeight) * Number(controls[0].value), w = image.naturalWidth * scale, h = image.naturalHeight * scale; ctx.fillStyle = '#252833'; ctx.fillRect(0, 0, 256, 256); ctx.drawImage(image, -(w - 256) * Number(controls[1].value) / 100, -(h - 256) * Number(controls[2].value) / 100, w, h); } controls.forEach(c => c.oninput = draw); q('[data-file]').onchange = () => { const file = q('[data-file]').files[0]; if (!file)
    return; const current = ++request; image = null; q('[data-save]').disabled = true; controls.forEach(c => c.disabled = true); if (objectURL) {
    URL.revokeObjectURL(objectURL);
    objectURL = '';
} if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 10 * 1024 * 1024) {
    q('[data-message]').textContent = 'JPG, PNG, WEBP 형식의 10MB 이하 이미지를 선택하세요.';
    return;
} objectURL = URL.createObjectURL(file); const im = new Image(); im.onload = () => { if (current !== request || !d.isConnected)
    return; if (!im.naturalWidth || !im.naturalHeight || im.naturalWidth * im.naturalHeight > 50000000) {
    q('[data-message]').textContent = '이미지 크기가 너무 큽니다.';
    return;
} image = im; controls.forEach((c, i) => { c.disabled = false; c.value = i ? 50 : 1; }); draw(); q('[data-save]').disabled = false; q('[data-message]').textContent = '저장하면 이 브라우저에 적용됩니다.'; }; im.onerror = () => { if (current === request && d.isConnected)
    q('[data-message]').textContent = '이미지 파일을 읽지 못했습니다.'; }; im.src = objectURL; }; q('[data-save]').onclick = () => { if (image && storeUserAvatar(canvas.toDataURL('image/jpeg', .88))) {
    d.close();
    toast('프로필 이미지가 변경되었습니다.');
} }; d.querySelectorAll('[data-close]').forEach(b => b.onclick = () => d.close()); d.addEventListener('close', () => { request++; if (objectURL)
    URL.revokeObjectURL(objectURL); d.remove(); }, { once: true }); d.showModal(); }
// [JS 안내] 다른 탭에서 브라우저 프로필 저장값이 변경되면 현재 화면도 갱신합니다.
window.addEventListener('storage', e => { if (e.key === USER_AVATAR_KEY || e.key === null) {
    const v = e.key === null ? '' : e.newValue || '';
    userAvatar = /^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(v) && v.length < 500000 ? v : '';
    syncUserAvatar();
} });
