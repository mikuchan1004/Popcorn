/**
 * [AI 추천 화면 연동] 담당 파일: static/js/ai-ui.js
 * - ai.html: POST /api/ai/recommend 연동
 * - 기존 검토 모드(/test) 및 다른 화면과 충돌하지 않도록 화면 ID를 검사합니다.
 */
(() => {
    'use strict';

    // 검토 모드(/test)에서는 기존 review-events.js만 동작하도록 양보
    if (window.popcornReview) return;

    const screenId = document.body?.dataset?.screenId || '';
    if (screenId !== 'ai') return;

    const form = document.querySelector('form[data-form="chat"]');
    const input = form?.querySelector('input');
    const submitBtn = form?.querySelector('button');
    const responseBox = document.getElementById('chatResponse');
    const newChatBtn = document.querySelector('button[data-action="new-chat"]');
    const chatSection = document.querySelector('section.panel.chat');
    const sideAside = document.querySelector('aside.panel.side');

    if (!form || !input || !responseBox) return;

    function escapeHtml(text) {
        return String(text ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function buildDetailUrl(movieId) {
        const id = encodeURIComponent(String(movieId));
        if (typeof pageURL === 'function') {
            return pageURL(`detail?kmrd_movie=${id}`) || `detail.html?kmrd_movie=${id}`;
        }
        return `detail.html?kmrd_movie=${id}`;
    }

    function clearLiveResult() {
        chatSection?.querySelectorAll('[data-ai-live="true"]').forEach(el => el.remove());
        responseBox.querySelectorAll('[data-ai-live="true"]').forEach(el => el.remove());
    }

    function renderInitialMessage() {
        clearLiveResult();
        const wrap = document.createElement('div');
        wrap.dataset.aiLive = 'true';
        wrap.innerHTML = '<p class="muted">보고 싶은 장르나 분위기를 입력해 보세요. 예) SF 우주 영화 추천해줘</p>';
        responseBox.appendChild(wrap);
    }

    function renderUserBubble(promptText) {
        if (!chatSection) return;
        const bubble = document.createElement('div');
        bubble.className = 'bubble';
        bubble.dataset.aiLive = 'true';
        bubble.textContent = promptText;
        chatSection.insertBefore(bubble, responseBox);
    }

    function renderLoading() {
        responseBox.querySelectorAll('[data-ai-live="true"]').forEach(el => el.remove());
        const wrap = document.createElement('div');
        wrap.dataset.aiLive = 'true';
        wrap.innerHTML = '<h3 class="purple-text">✦ POPCORN AI</h3><p class="muted" style="margin:10px 0 16px">어울리는 영화를 찾고 있어요...</p>';
        responseBox.appendChild(wrap);
    }

    function renderError(message) {
        responseBox.querySelectorAll('[data-ai-live="true"]').forEach(el => el.remove());
        const wrap = document.createElement('div');
        wrap.dataset.aiLive = 'true';
        wrap.innerHTML = `<h3 class="purple-text">✦ POPCORN AI</h3><p style="margin:10px 0 16px; color:#f87171;">${escapeHtml(message)}</p>`;
        responseBox.appendChild(wrap);
    }

    function renderResult(data) {
        responseBox.querySelectorAll('[data-ai-live="true"]').forEach(el => el.remove());

        const items = Array.isArray(data.items) ? data.items : [];
        const savedNote = data.saved_count > 0
            ? `<p class="muted" style="margin:-8px 0 14px; font-size:13px;">추천 결과 ${data.saved_count}편이 내 추천 리스트에 저장되었어요.</p>`
            : '';

        const cardsHtml = items.map((item, idx) => {
            const palettes = [
                ['#993e25', '#d19b57'],
                ['#254344', '#80a4a3'],
                ['#303449', '#a8b7cd'],
                ['#4a2545', '#b57ba6'],
                ['#1f3a52', '#6fa3c7'],
                ['#3d3522', '#c2a86b'],
            ];
            const [p1, p2] = palettes[idx % palettes.length];
            const movieId = item.kmrd_movie_id || item.movie_id;
            const href = buildDetailUrl(movieId);
            const genreText = Array.isArray(item.genres) && item.genres.length > 0
                ? item.genres.slice(0, 2).join(', ')
                : '영화';
            const ratingHtml = item.rating_average != null
                ? ` <span class="gold">★ ${Number(item.rating_average).toFixed(1)}</span>`
                : '';
            const posterTitle = item.original_title && item.original_title !== '[UNKNOWN_TITLE_EN]'
                ? item.original_title
                : item.title;

            return `
                <a class="movie" href="${escapeHtml(href)}">
                    <div class="poster" data-artwork="${escapeHtml(movieId)}" style="--p1:${p1};--p2:${p2}">
                        <b>${escapeHtml(posterTitle)}</b>
                        <small>POPCORN · MOVIE</small>
                    </div>
                    <h3>${escapeHtml(item.title)}</h3>
                    <small>${escapeHtml(item.year || '-')} · ${escapeHtml(genreText)}${ratingHtml}</small>
                </a>
            `;
        }).join('');

      const wrap = document.createElement('div');
        wrap.dataset.aiLive = 'true';
        wrap.innerHTML = `
            <h3 class="purple-text">✦ POPCORN AI</h3>
            <p style="margin:10px 0 16px">${escapeHtml(data.reply || '추천 영화를 골랐어요.')}</p>
            ${savedNote}
            <div class="grid movies">${cardsHtml || '<p class="muted">조건에 맞는 영화가 없어요.</p>'}</div>
        `;
        responseBox.appendChild(wrap);

        // 실제 영화 포스터 비동기 연동 (/api/catalog/artwork -> /api/images/proxy)
        wrap.querySelectorAll('.poster[data-artwork]').forEach((posterEl) => {
            const movieId = posterEl.dataset.artwork;
            const title = posterEl.querySelector('b')?.textContent || '영화 포스터';
            if (!movieId) return;
            fetch(`/api/catalog/artwork?movie_id=${encodeURIComponent(movieId)}`, {
                credentials: 'same-origin',
            })
                .then((res) => (res.ok ? res.json() : null))
                .then((art) => {
                    const url = art && art.poster_url ? String(art.poster_url).trim() : '';
                    if (!url) return;
                    const img = document.createElement('img');
                    img.alt = title;
                    img.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:inherit;z-index:1;';
                    img.onload = () => {
                        posterEl.style.position = 'relative';
                        posterEl.style.overflow = 'hidden';
                        posterEl.appendChild(img);
                    };
                    img.onerror = () => img.remove();
                    img.src = (url.startsWith('/assets/uploads/') && !url.includes('..'))
                        ? url
                        : `/api/images/proxy?url=${encodeURIComponent(url)}`;
                })
                .catch(() => {});
        });
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const prompt = (input.value || '').trim();
        if (!prompt) {
            renderError('추천 요청 내용을 입력해 주세요.');
            input.focus();
            return;
        }

        clearLiveResult();
        renderUserBubble(prompt);
        renderLoading();

        if (submitBtn) submitBtn.disabled = true;
        try {
            const res = await fetch('/api/ai/recommend', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({ prompt, limit: 6 }),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) {
                renderError(data.detail || `요청 처리에 실패했어요. (${res.status})`);
                return;
            }
            renderResult(data);
            loadChatHistory(false);
            input.value = '';
        } catch (err) {
            renderError('서버와 연결할 수 없어요. FastAPI 서버가 실행 중인지 확인해 주세요.');
        } finally {
            if (submitBtn) submitBtn.disabled = false;
            input.focus();
        }
    });

    if (newChatBtn) {
        newChatBtn.addEventListener('click', (e) => {
            e.preventDefault();
            renderInitialMessage();
            input.value = '';
            input.focus();
        });
    }

 function renderChatSidebar(chats) {
        if (!sideAside) return;
        const historyHost = sideAside.querySelector('#mobile-chat-history') || sideAside;
        sideAside.querySelectorAll('[data-ai-history="true"]').forEach(el => el.remove());

        if (!chats.length) {
            const empty = document.createElement('p');
            empty.className = 'muted';
            empty.dataset.aiHistory = 'true';
            empty.style.cssText = 'font-size:12px;margin:4px 0 0;';
            empty.textContent = '저장된 채팅 기록이 없어요.';
            historyHost.appendChild(empty);
            return;
        }

        chats.forEach((chat) => {
            const a = document.createElement('a');
            a.href = '#';
            a.dataset.aiHistory = 'true';
            a.textContent = chat.prompt.length > 18 ? `${chat.prompt.slice(0, 18)}…` : chat.prompt;
            a.title = chat.prompt;
            a.addEventListener('click', (e) => {
                e.preventDefault();
                clearLiveResult();
                renderUserBubble(chat.prompt);
                renderResult(chat);
            });
            historyHost.appendChild(a);
        });
    }

    async function loadChatHistory(restoreLatest = true) {
        try {
            const res = await fetch('/api/ai/chats?limit=20', {
                method: 'GET',
                credentials: 'same-origin',
            });
            if (!res.ok) {
                if (restoreLatest) renderInitialMessage();
                return;
            }
            const data = await res.json().catch(() => ({}));
            const chats = Array.isArray(data.items) ? data.items : [];
            renderChatSidebar(chats);

            if (restoreLatest) {
                if (chats.length > 0) {
                    clearLiveResult();
                    renderUserBubble(chats[0].prompt);
                    renderResult(chats[0]);
                } else {
                    renderInitialMessage();
                }
            }
        } catch {
            if (restoreLatest) renderInitialMessage();
        }
    }

    // 페이지 진입 시 DB 채팅 기록 불러오기 및 최근 대화 복원
    loadChatHistory(true);
})();

/**
 * [추천 리스트 화면 연동] recommendations.html ↔ GET /api/ai/history
 */
(() => {
    'use strict';

    // 검토 모드(/test)에서는 기존 review-events.js만 동작하도록 양보
    if (window.popcornReview) return;

    const screenId = document.body?.dataset?.screenId || '';
    if (screenId !== 'recommendations') return;

    const grid = document.querySelector('.grid.links-grid');
    if (!grid) return;

    function escapeHtml(text) {
        return String(text ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function resolveUrl(target, fallback) {
        if (typeof pageURL === 'function') {
            return pageURL(target) || fallback;
        }
        return fallback;
    }

    function clearLiveCards() {
        grid.querySelectorAll('[data-ai-live="true"]').forEach(el => el.remove());
    }

    function renderNoticeCard(eyebrow, title, desc, btnText, btnHref) {
        clearLiveCards();
        const card = document.createElement('div');
        card.className = 'panel stack';
        card.dataset.aiLive = 'true';
        card.innerHTML = `
            <span class="purple-text">${escapeHtml(eyebrow)}</span>
            <h3>${escapeHtml(title)}</h3>
            <p class="muted">${escapeHtml(desc)}</p>
            ${btnText && btnHref ? `<a class="btn purple" href="${escapeHtml(btnHref)}">${escapeHtml(btnText)}</a>` : ''}
        `;
        grid.appendChild(card);
    }

    async function loadRecommendationHistory() {
        renderNoticeCard('✦ 추천 리스트', '불러오는 중...', '내 AI 추천 기록을 확인하고 있어요.', '', '');

        try {
            const res = await fetch('/api/ai/history?limit=20', {
                method: 'GET',
                credentials: 'same-origin',
            });

            if (res.status === 401) {
                renderNoticeCard(
                    '✦ 로그인 필요',
                    '로그인 후 추천 기록을 확인할 수 있어요',
                    'AI 추천 채팅에서 추천받은 영화가 이 곳에 자동으로 저장됩니다.',
                    '로그인 하러 가기',
                    resolveUrl('login', 'login.html')
                );
                return;
            }

            const data = await res.json().catch(() => ({}));
            if (!res.ok) {
                renderNoticeCard(
                    '✦ 안내',
                    '추천 기록을 불러오지 못했어요',
                    data.detail || `오류가 발생했어요. (${res.status})`,
                    'AI 추천 채팅으로 이동',
                    resolveUrl('ai', 'ai.html')
                );
                return;
            }

            const items = Array.isArray(data.items) ? data.items : [];
            if (items.length === 0) {
                renderNoticeCard(
                    '✦ 추천 기록 없음',
                    '아직 저장된 AI 추천 영화가 없어요',
                    'AI 추천 채팅에서 보고 싶은 영화를 물어보시면 자동으로 기록됩니다.',
                    'AI 추천 받으러 가기',
                    resolveUrl('ai', 'ai.html')
                );
                return;
            }

            clearLiveCards();
            items.forEach((item, idx) => {
                const movieId = item.kmrd_movie_id || item.movie_id;
                const detailHref = resolveUrl(
                    `detail?kmrd_movie=${encodeURIComponent(String(movieId))}`,
                    `detail.html?kmrd_movie=${encodeURIComponent(String(movieId))}`
                );
                const genreText = Array.isArray(item.genres) && item.genres.length > 0
                    ? item.genres.slice(0, 3).join(', ')
                    : '장르 정보 없음';
                const metaText = `${item.year || '-'} · ${genreText}`;
                const dateText = item.created_at ? item.created_at.slice(0, 16) : '';

               const palettes = [
                    ['#993e25', '#d19b57'],
                    ['#254344', '#80a4a3'],
                    ['#303449', '#a8b7cd'],
                    ['#4a2545', '#b57ba6'],
                    ['#1f3a52', '#6fa3c7'],
                    ['#3d3522', '#c2a86b'],
                ];
                const [p1, p2] = palettes[idx % palettes.length];
                const posterTitle = item.original_title && item.original_title !== '[UNKNOWN_TITLE_EN]'
                    ? item.original_title
                    : item.title;

                const card = document.createElement('div');
                card.className = 'panel stack';
                card.dataset.aiLive = 'true';
                card.innerHTML = `
                    <span class="purple-text">✦ 추천 영화 ${idx + 1}${dateText ? ` · ${escapeHtml(dateText)}` : ''}</span>
                    <div class="poster" data-artwork="${escapeHtml(movieId)}" style="--p1:${p1};--p2:${p2};max-width:180px;">
                        <b>${escapeHtml(posterTitle)}</b>
                        <small>POPCORN · MOVIE</small>
                    </div>
                    <h3>${escapeHtml(item.title)}</h3>
                    <p class="muted">${escapeHtml(metaText)}</p>
                    <a class="btn purple" href="${escapeHtml(detailHref)}">영화 상세 보기</a>
                `;
                grid.appendChild(card);

                const posterEl = card.querySelector('.poster[data-artwork]');
                if (posterEl && movieId) {
                    fetch(`/api/catalog/artwork?movie_id=${encodeURIComponent(String(movieId))}`, {
                        credentials: 'same-origin',
                    })
                        .then((res) => (res.ok ? res.json() : null))
                        .then((art) => {
                            const url = art && art.poster_url ? String(art.poster_url).trim() : '';
                            if (!url) return;
                            const img = document.createElement('img');
                            img.alt = item.title || '영화 포스터';
                            img.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:inherit;z-index:1;';
                            img.onload = () => {
                                posterEl.style.position = 'relative';
                                posterEl.style.overflow = 'hidden';
                                posterEl.appendChild(img);
                            };
                            img.onerror = () => img.remove();
                            img.src = `/api/images/proxy?url=${encodeURIComponent(url)}`;
                        })
                        .catch(() => {});
                }
            });
        } catch (err) {
            renderNoticeCard(
                '✦ 연결 오류',
                '서버와 연결할 수 없어요',
                'FastAPI 서버가 실행 중인지 확인해 주세요.',
                '다시 시도',
                location.href
            );
        }
    }

    loadRecommendationHistory();
})();