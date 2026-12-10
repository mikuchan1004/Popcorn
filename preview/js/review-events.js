// [학습] UI 검토 전용 이벤트입니다. 실제 DB 처리 코드와 섞지 않습니다.
/* Only loaded from the same-origin /test review iframe. No production event hooks. */
function installReviewEvents() {
    if (!popcornReview)
        return;
    document.addEventListener('click', e => {
        if (e.defaultPrevented || backendOwned(e.target))
            return;
        const p = e.target.closest('[data-page]');
        if (p) {
            e.preventDefault();
            p.parentElement.querySelectorAll('a').forEach(a => a.classList.remove('active'));
            p.classList.add('active');
            toast('페이지 이동 UI 예시입니다.');
            return;
        }
        const a = e.target.closest('[data-action]');
        if (!a)
            return;
        const k = a.dataset.action;
        if (!['demo', 'save', 'remove', 'remove-card', 'new-chat', 'chat-history', 'more'].includes(k) && !k.startsWith('star:'))
            return;
        e.preventDefault();
        if (k.startsWith('star:')) {
            rating = +k.split(':')[1];
            show(screen, source);
            toast('예시 평점 ' + rating + '점');
        }
        else if (k === 'save') {
            saved = !saved;
            show(screen, source);
            toast(saved ? '관심목록 추가 (예시)' : '관심목록 해제 (예시)');
        }
        else if (k === 'remove' || k === 'remove-card') {
            a.closest(k === 'remove' ? '.recent-item' : '.panel')?.remove();
            toast('미리보기에서만 제거했습니다.');
        }
        else if (k === 'new-chat') {
            document.querySelector('.bubble')?.remove();
            $('#chatResponse').innerHTML = '<p class="muted">영화에 대해 질문해 보세요. (UI 예시)</p>';
        }
        else if (k === 'chat-history') {
            show('ai');
            toast('채팅 기록 예시');
        }
        else if (k === 'more') {
            toast('더보기 버튼 UI 예시입니다.');
        }
        else
            toast('디자인 검토용 버튼입니다. 실제 데이터는 변경되지 않습니다.');
    });
    document.addEventListener('submit', e => {
        if (e.defaultPrevented || backendOwned(e.target))
            return;
        const f = e.target.closest('form[data-form]');
        if (!f)
            return;
        const k = f.dataset.form;
        if (!['login', 'find-id', 'find-password', 'chat', 'post', 'demo'].includes(k))
            return;
        e.preventDefault();
        if (['login', 'find-id', 'find-password'].includes(k))
            navigate(({ login: 'login-error', 'find-id': 'id-error', 'find-password': 'password-error' })[k]);
        else if (k === 'chat')
            toast('팀의 머신러닝 연동 대기 중입니다.');
        else if (k === 'post') {
            const inputs = f.querySelectorAll('input[type=text],textarea');
            if ([...inputs].some(i => !i.value.trim()))
                navigate('post-error');
            else
                toast('입력 완료 · 실제 저장은 하지 않습니다.');
        }
        else
            toast('디자인 검토용 양식입니다. 실제 저장은 하지 않습니다.');
    });
}
