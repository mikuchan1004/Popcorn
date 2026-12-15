/* v1.0.22: form validation and team auth bridge. No credentials stored in browser. */
(() => {
    'use strict';
    const $ = (s, r = document) => r.querySelector(s), review = popcornReview, page = document.body.dataset.screenId;
    const path = name => window.popcornAssetBase + name + '.html';
    const policy = { id: /^[A-Za-z0-9_]{4,20}$/, password: p => p.length >= 8 && p.length <= 20 && /[A-Za-z]/.test(p) && /\d/.test(p) && /[^A-Za-z0-9\s]/.test(p) && !/\s/.test(p) };
    function el(tag, text, cls) { const n = document.createElement(tag); if (text)
        n.textContent = text; if (cls)
        n.className = cls; return n; }
    function dialog(title, body, buttons) {
        return new Promise(resolve => {
            const d = el('dialog', '', 'auth-dialog');
            d.setAttribute('aria-label', title);
            d.append(el('h2', title), body);
            const row = el('div', '', 'row auth-dialog-actions');
            d.append(row);
            let result = false;
            for (const b of buttons) {
                const btn = el('button', b.label, 'btn ' + (b.cls || ''));
                btn.type = 'button';
                btn.onclick = () => { result = b.value; d.close(); };
                row.append(btn);
            }
            d.addEventListener('cancel', e => { e.preventDefault(); d.close(); });
            d.addEventListener('close', () => { d.remove(); resolve(result); }, { once: true });
            document.body.append(d);
            d.showModal();
            row.firstElementChild?.focus();
        });
    }
    const alert = (title, msg) => dialog(title, el('p', msg), [{ label: '확인', value: true }]);
    const confirm = msg => dialog('회원탈퇴 확인', el('p', msg), [{ label: '취소', value: false, cls: 'secondary' }, { label: '탈퇴하기', value: true, cls: 'danger' }]);
    // [학습] action은 API의 마지막 경로, data는 요청 JSON입니다. data가 없으면 GET, 있으면 POST입니다. 서버는 실제 세션/비밀번호 검증을 구현해야 합니다.
    async function call(action, data) { const ctrl = new AbortController(), timer = setTimeout(() => ctrl.abort(), 15000); try {
        const r = await (window.popcornPreviewFetch || fetch)('/api/auth/' + action, { method: data === undefined ? 'GET' : 'POST', credentials: 'same-origin', cache: 'no-store', headers: data === undefined ? { Accept: 'application/json' } : { Accept: 'application/json', 'Content-Type': 'application/json' }, body: data === undefined ? undefined : JSON.stringify(data), signal: ctrl.signal });
        let j = await r.json().catch(() => ({}));
        if (!r.ok) {
            let e = new Error('auth');
            e.status = r.status;
            e.detail = typeof j.detail === 'string' ? j.detail : '';
            throw e;
        }
        return j;
    }
    finally {
        clearTimeout(timer);
    } }
    function errorMessage(e) { if (e.detail)
        return e.detail; return e.status === 503 ? '회원 인증 서버가 아직 연결되지 않았습니다.' : e.status === 401 ? '아이디 또는 비밀번호가 일치하지 않습니다.' : e.status === 404 ? '일치하는 회원 정보를 찾을 수 없습니다.' : e.status === 409 ? '이미 사용 중인 아이디입니다.' : e.status === 422 ? '입력 조건을 다시 확인해 주세요.' : '일시적인 오류가 발생했습니다. 다시 시도해 주세요.'; }
    function fail(field, msg, title = '입력 확인') { field?.setAttribute('aria-invalid', 'true'); return alert(title, msg).then(() => field?.focus()); }
    function busy(form, on) { form.dataset.authBusy = String(on); form.querySelectorAll('button').forEach(b => b.disabled = on); }
    function values(form) { return Object.fromEntries(new FormData(form)); }
    // [학습] submit 기본 이동을 막고 입력을 읽어 담당 함수에 넘깁니다. 서버도 반드시 입력을 다시 검증합니다.
    function bindForm(form, handler) { if (!form || form.hasAttribute('data-backend-owned'))
        return; form.noValidate = true; form.removeAttribute('data-form'); form.addEventListener('input', e => e.target.removeAttribute('aria-invalid')); form.addEventListener('submit', async (e) => { if (e.defaultPrevented || form.hasAttribute('data-backend-owned'))
        return; e.preventDefault(); if (form.dataset.authBusy === 'true')
        return; busy(form, true); try {
        await handler(values(form));
    }
    finally {
        busy(form, false);
    } }); }
    // [학습] 현재 화면 ID별로 로그인, 가입, 탈퇴 이벤트를 연결합니다. 검토 모드는 DB에 저장하지 않습니다.
    function init() {
        const form = $('main form[data-auth-form]');
        if (page === 'login') {
            if (new URLSearchParams(location.search).get('warning') === 'required') {
                history.replaceState(null, '', path('login'));
                alert('로그인이 필요합니다.', '로그인 후 이용할 수 있는 서비스입니다.');
            }
            bindForm(form, async (v) => { if (!v.username.trim() && !v.password)
                return fail(form.username, '아이디와 비밀번호를 입력해 주세요.'); if (!v.username.trim())
                return fail(form.username, '아이디를 입력해 주세요.'); if (!v.password)
                return fail(form.password, '비밀번호를 입력해 주세요.'); if (/\s/.test(v.username) || v.username.length > 128 || v.password.length > 1024)
                return fail(form.username, '입력 형식을 확인해 주세요.'); try {
                if (review) {
                    await alert('로그인 실패', '아이디 또는 비밀번호가 일치하지 않습니다. (UI 검토)');
                    return;
                }
                const r = await call('login', { username: v.username.trim(), password: v.password });
                if (r.authenticated !== true)
                    throw Object.assign(new Error(), { status: 401 });
                location.replace(path('index'));
            }
            catch (e) {
                await alert('로그인 실패', errorMessage(e));
                if (e.status === 401) {
                    form.password.value = '';
                    form.password.focus();
                }
            } });
        }
        if (page === 'signup' && form && !form.hasAttribute('data-backend-owned')) {
            let checkedId = '', selections = { movies: new Map(), people: new Map() };
            const id = form.username, pw = form.password, pc = form.password_confirm, check = $('[data-auth-check-id]', form), status = $('[data-id-status]', form);
            id.addEventListener('input', () => { checkedId = ''; status.textContent = '아이디 중복확인이 필요합니다.'; status.className = 'muted'; });
            function pwState() { const p = pw.value, rules = [p.length >= 8 && p.length <= 20, /[A-Za-z]/.test(p), /\d/.test(p), /[^A-Za-z0-9\s]/.test(p), p.length > 0 && !/\s/.test(p)]; form.querySelectorAll('[data-pw-rule]').forEach((n, i) => { n.classList.toggle('met', rules[i]); n.textContent = (rules[i] ? '✓ ' : '○ ') + n.dataset.pwRule; }); const m = $('[data-pw-match]', form); m.textContent = pc.value ? (p === pc.value ? '비밀번호가 일치합니다.' : '비밀번호가 일치하지 않습니다.') : '비밀번호를 다시 입력해 주세요.'; m.className = pc.value ? (p === pc.value ? 'auth-good' : 'auth-bad') : 'muted'; }
            pw.addEventListener('input', pwState);
            pc.addEventListener('input', pwState);
            pwState();
            check.onclick = async () => { const current = id.value; if (!current)
                return fail(id, '아이디를 입력해 주세요.'); if (!policy.id.test(current))
                return fail(id, '아이디는 영문·숫자·밑줄 4~20자로 입력해 주세요.'); check.disabled = true; try {
                const r = review ? { available: current !== 'popcorn' } : await call('check-id', { username: current });
                if (id.value !== current)
                    return;
                if (r.available === true) {
                    checkedId = current;
                    status.textContent = '사용 가능한 아이디입니다.';
                    status.className = 'auth-good';
                    await alert('아이디 중복확인', status.textContent + (review ? ' (UI 검토)' : ''));
                }
                else if (r.available === false) {
                    checkedId = '';
                    status.textContent = '이미 사용 중인 아이디입니다.';
                    status.className = 'auth-bad';
                    await alert('아이디 중복확인', status.textContent);
                }
                else
                    throw Object.assign(new Error(), { status: 503 });
            }
            catch (e) {
                checkedId = '';
                await alert('중복확인 실패', errorMessage(e));
            }
            finally {
                check.disabled = false;
            } };
            function renderSelection(kind) { const host = $('[data-auth-selected="' + kind + '"]', form); host.replaceChildren(); for (const [key, item] of selections[kind]) {
                const b = el('button', item + ' ×', 'btn secondary small');
                b.type = 'button';
                b.onclick = () => { selections[kind].delete(key); renderSelection(kind); };
                host.append(b);
            } if (!host.childElementCount)
                host.append(el('small', '선택하지 않음', 'muted')); }
            function picker(kind) { const draft = new Map(selections[kind]), d = el('dialog', '', 'auth-dialog auth-picker'), title = kind === 'movies' ? '좋아하는 영화 선택' : '좋아하는 배우 선택'; d.setAttribute('aria-label', title); d.append(el('h2', title)); const bar = el('form', '', 'row auth-picker-search'), q = el('input'); q.placeholder = kind === 'movies' ? '영화 제목 검색' : '배우 이름 검색'; q.setAttribute('aria-label', q.placeholder); const search = el('button', '검색', 'btn'); bar.append(q, search); d.append(bar); const info = el('p', '검색어를 입력해 주세요.', 'muted'), list = el('div', '', 'auth-picker-list'), pager = el('div', '', 'row'), prev = el('button', '‹ 이전', 'btn secondary small'), next = el('button', '다음 ›', 'btn secondary small'), count = el('span', '', 'muted'); prev.type = next.type = 'button'; pager.append(prev, next, count); prev.disabled = next.disabled = true; d.append(info, list, pager); const bottom = el('div', '', 'row auth-dialog-actions'), cancel = el('button', '취소', 'btn secondary'), save = el('button', '선택 완료', 'btn'); cancel.type = save.type = 'button'; bottom.append(cancel, save); d.append(bottom); let seq = 0, currentPage = 1, query = '', controller; const update = () => save.textContent = '선택 완료 (' + draft.size + ')'; update(); async function load(p) { if (!query)
                return; controller?.abort(); controller = new AbortController(); const n = ++seq, timer = setTimeout(() => controller.abort(), 15000); info.textContent = '검색 중입니다…'; list.replaceChildren(); prev.disabled = next.disabled = true; try {
                const res = await (window.popcornPreviewFetch || fetch)('/api/catalog/search?' + new URLSearchParams({ q: query, kind, page: String(p), size: '12' }), { cache: 'no-store', signal: controller.signal });
                if (!res.ok)
                    throw Error();
                const data = await res.json();
                if (n !== seq || !d.open)
                    return;
                if (data.source !== 'KMRD')
                    throw Error();
                currentPage = p;
                info.textContent = data.items.length ? '검색 결과' : '검색 결과가 없습니다.';
                for (const item of data.items) {
                    const key = String(kind === 'movies' ? item.kmrd_movie_id : item.kmrd_person_id), name = kind === 'movies' ? item.title : item.name;
                    if (!key || key === 'undefined' || !name)
                        continue;
                    const label = el('label', '', 'auth-picker-item'), cb = el('input');
                    cb.type = 'checkbox';
                    cb.checked = draft.has(key);
                    cb.onchange = () => { if (cb.checked)
                        draft.set(key, name);
                    else
                        draft.delete(key); update(); };
                    const text = el('span', name + (kind === 'movies' && item.year ? ' (' + item.year + ')' : ''));
                    label.append(cb, text);
                    list.append(label);
                }
                prev.disabled = p <= 1;
                next.disabled = p * 12 >= data.total;
                count.textContent = p + ' / ' + Math.max(1, Math.ceil(data.total / 12));
            }
            catch (e) {
                if (n === seq && d.open)
                    info.textContent = '검색에 실패했습니다. 서버를 확인해 주세요.';
            }
            finally {
                clearTimeout(timer);
            } } bar.onsubmit = e => { e.preventDefault(); query = q.value.trim(); if (!query) {
                info.textContent = '검색어를 입력해 주세요.';
                return;
            } load(1); }; prev.onclick = () => load(currentPage - 1); next.onclick = () => load(currentPage + 1); cancel.onclick = () => d.close(); save.onclick = () => { selections[kind] = draft; renderSelection(kind); d.close(); }; d.addEventListener('close', () => { seq++; controller?.abort(); d.remove(); }, { once: true }); document.body.append(d); d.showModal(); q.focus(); }
            for (const kind of ['movies', 'people']) {
                $('[data-auth-pick="' + kind + '"]', form).onclick = () => picker(kind);
                renderSelection(kind);
            }
            bindForm(form, async (v) => { for (const [key, label] of [['name', '이름'], ['email', '이메일'], ['username', '아이디'], ['password', '비밀번호'], ['password_confirm', '비밀번호 확인'], ['nickname', '닉네임']])
                if (!String(v[key] || '').trim())
                    return fail(form.elements[key], label + '을(를) 입력해 주세요.'); if (!form.email.validity.valid)
                return fail(form.email, '올바른 이메일 주소를 입력해 주세요.'); if (!policy.id.test(v.username))
                return fail(id, '아이디 생성 조건을 확인해 주세요.'); if (checkedId !== v.username)
                return fail(id, '아이디 중복확인을 진행해 주세요.'); if (!policy.password(v.password))
                return fail(pw, '비밀번호 생성 조건을 충족하지 않았습니다.'); if (v.password !== v.password_confirm)
                return fail(pc, '비밀번호가 일치하지 않습니다.'); if (!form.terms.checked)
                return fail(form.terms, '필수 약관에 동의해 주세요.'); try {
                if (review) {
                    await alert('회원가입 확인', 'UI 검토: 실제 회원정보는 저장하지 않습니다.');
                    return;
                }
                const r = await call('signup', { name: v.name, email: v.email, username: v.username, password: v.password, nickname: v.nickname, terms: true, favorite_movie_ids: [...selections.movies.keys()], favorite_person_ids: [...selections.people.keys()] });
                if (r.ok !== true)
                    throw Object.assign(new Error(), { status: 503 });
                await alert('회원가입 완료', '로그인해 주세요.');
                location.replace(path('login'));
            }
            catch (e) {
                await alert('회원가입 실패', errorMessage(e));
            } });
        }
        if (page === 'find-id')
            bindForm(form, async (v) => { const name = String(v.name || '').trim(), email = String(v.email || '').trim(); if (!name)
                return fail(form.name, '이름을 입력해 주세요.'); if (!email || !form.email.validity.valid)
                return fail(form.email, '올바른 이메일 주소를 입력해 주세요.'); try {
                if (review) {
                    await alert('아이디 찾기 (UI 검토)', '예시 아이디: pop****');
                    return;
                }
                const r = await call('find-id', { name, email });
                const list = Array.isArray(r.masked_usernames) && r.masked_usernames.length ? r.masked_usernames : [r.masked_username].filter(Boolean);
                const box = el('div');
                box.append(el('p', '가입된 아이디를 찾았습니다.'));
                box.append(el('p', list.join(', '), 'auth-good'));
                const goLogin = await dialog('아이디 찾기 결과', box, [{ label: '닫기', value: false, cls: 'secondary' }, { label: '로그인하러 가기', value: true }]);
                if (goLogin)
                    location.replace(path('login'));
            }
            catch (e) {
                await alert('아이디 찾기 실패', errorMessage(e));
            } });
        if (page === 'find-password')
            bindForm(form, async (v) => { const name = String(v.name || '').trim(), email = String(v.email || '').trim(), username = String(v.username || '').trim(); if (!name)
                return fail(form.name, '이름을 입력해 주세요.'); if (!email || !form.email.validity.valid)
                return fail(form.email, '올바른 이메일 주소를 입력해 주세요.'); if (!username)
                return fail(form.username, '아이디를 입력해 주세요.'); try {
                if (review) {
                    await alert('비밀번호 찾기 (UI 검토)', '본인 확인 UI 예시입니다.');
                    return;
                }
                const r = await call('find-password', { name, email, username });
                if (!r.verified || !r.reset_token)
                    throw Object.assign(new Error(), { status: 404 });
                const changed = await new Promise(resolve => {
                    const d = el('dialog', '', 'auth-dialog');
                    d.setAttribute('aria-label', '새 비밀번호 설정');
                    d.append(el('h2', '새 비밀번호 설정'), el('p', '영문·숫자·특수문자 포함 8~20자(공백 제외)로 입력해 주세요.', 'muted'));
                    const pw1 = el('input'), pw2 = el('input'), err = el('p', '', 'auth-bad');
                    pw1.type = pw2.type = 'password';
                    pw1.placeholder = '새 비밀번호';
                    pw2.placeholder = '새 비밀번호 확인';
                    pw1.style.marginTop = '8px';
                    pw2.style.marginTop = '8px';
                    err.style.minHeight = '1.2em';
                    d.append(pw1, pw2, err);
                    const row = el('div', '', 'row auth-dialog-actions');
                    const cancelBtn = el('button', '취소', 'btn secondary'), submitBtn = el('button', '비밀번호 변경', 'btn');
                    cancelBtn.type = submitBtn.type = 'button';
                    row.append(cancelBtn, submitBtn);
                    d.append(row);
                    let done = false;
                    cancelBtn.onclick = () => d.close();
                    submitBtn.onclick = async () => {
                        const p1 = pw1.value, p2 = pw2.value;
                        if (!policy.password(p1)) {
                            err.textContent = '비밀번호 조건(영문·숫자·특수문자 포함 8~20자, 공백 제외)을 확인해 주세요.';
                            pw1.focus();
                            return;
                        }
                        if (p1 !== p2) {
                            err.textContent = '비밀번호가 일치하지 않습니다.';
                            pw2.focus();
                            return;
                        }
                        submitBtn.disabled = true;
                        err.textContent = '';
                        try {
                            await call('reset-password', { reset_token: r.reset_token, new_password: p1 });
                            done = true;
                            d.close();
                        }
                        catch (ex) {
                            err.textContent = errorMessage(ex);
                            submitBtn.disabled = false;
                        }
                    };
                    d.addEventListener('cancel', e => { e.preventDefault(); d.close(); });
                    d.addEventListener('close', () => { d.remove(); resolve(done); }, { once: true });
                    document.body.append(d);
                    d.showModal();
                    pw1.focus();
                });
                if (changed) {
                    await alert('비밀번호 변경 완료', '새 비밀번호로 로그인해 주세요.');
                    location.replace(path('login'));
                }
            }
            catch (e) {
                await alert('비밀번호 찾기 실패', errorMessage(e));
            } });
        if (page === 'withdraw-confirm')
            bindForm(form, async (v) => { if (!v.username.trim())
                return fail(form.username, '아이디를 입력해 주세요.'); if (!v.password)
                return fail(form.password, '비밀번호를 입력해 주세요.'); if (!await confirm('정말 회원탈퇴 하시겠습니까? 탈퇴 후에는 계정 이용 및 복구가 어려울 수 있습니다.'))
                return; try {
                if (review) {
                    await alert('회원탈퇴 확인', 'UI 검토: 실제 탈퇴는 진행하지 않습니다.');
                    return;
                }
                const r = await call('withdraw', { username: v.username, password: v.password });
                if (r.ok !== true)
                    throw Object.assign(new Error(), { status: 503 });
                await alert('회원탈퇴 완료', '회원탈퇴가 완료되었습니다.');
                location.replace(path('login'));
            }
            catch (e) {
                await alert('회원탈퇴 실패', errorMessage(e));
            } });
        document.querySelectorAll('[data-auth-logout]').forEach(b => b.addEventListener('click', async (e) => { if (e.defaultPrevented || b.hasAttribute('data-backend-owned'))
            return; e.preventDefault(); try {
            if (!review) {
                const r = await call('logout', {});
                if (r.ok !== true)
                    throw Object.assign(new Error(), { status: 503 });
            }
            location.replace(path('login'));
        }
        catch (e) {
            await alert('로그아웃 실패', errorMessage(e));
        } }));
        if (!review && page?.startsWith('admin') && location.protocol !== 'file:') {
            async function session() { try {
                const r = await call('session');
                if (r.authenticated !== true)
                    throw Object.assign(new Error(), { status: 401 });
                if (page.startsWith('admin') && String(r.role || '').trim().toLowerCase() !== 'admin') {
                    location.replace(path('forbidden'));
                    return;
                }
                document.querySelector('#app')?.style.removeProperty('visibility');
            }
            catch (e) {
                location.replace(path('login') + '?warning=required');
            } }
            window.addEventListener('pagehide', () => { const app = document.querySelector('#app'); if (app)
                app.style.visibility = 'hidden'; });
            window.addEventListener('pageshow', e => { if (e.persisted)
                session(); });
            document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible')
                session(); });
        }
    }
    if (document.readyState === 'loading')
        document.addEventListener('DOMContentLoaded', init, { once: true });
    else
        init();
})();
