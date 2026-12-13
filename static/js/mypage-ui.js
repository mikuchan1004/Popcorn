/**
 * 마이페이지 전용 프런트엔드 연동 스크립트 (STEP 14-04)
 * - 대상: mypage.html, account.html (이후 favorites, watchlist, favorite-people 확장)
 * - 검토 모드(/test) 및 기존 HTML/CSS 디자인과 충돌하지 않도록 분리 구성
 */
(() => {
  'use strict';

  // 검토 모드(/test)에서는 실제 API 덮어쓰기를 중단해 기존 미리보기와 충돌 방지
  if (window.popcornReview || /(?:^|\/)test(?:\/|$)/i.test(location.pathname)) {
    return;
  }

  const pageName = (() => {
    const file = (location.pathname.split('/').pop() || '').toLowerCase();
    return file.endsWith('.html') ? file.slice(0, -5) : file;
  })();

if (!['mypage', 'account', 'favorites', 'watchlist', 'favorite-people', 'add-movie', 'add-person', 'detail', 'person-films'].includes(pageName)) {
    return;
  }

  const escHtml = (value) =>
    String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');

  const notify = (msg) => {
    if (typeof window.toast === 'function') {
      window.toast(msg);
    } else {
      alert(msg);
    }
  };

  async function apiJson(url, options = {}) {
    const res = await fetch(url, {
      credentials: 'same-origin',
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
    });
    let data = {};
    try {
      data = await res.json();
    } catch {
      data = {};
    }
    return { ok: res.ok, status: res.status, data };
  }

  function renderAuthRequiredNotice(container, message) {
    if (!container) return;
    let box = container.querySelector('[data-mypage-auth-notice]');
    if (!box) {
      box = document.createElement('div');
      box.className = 'panel stack';
      box.setAttribute('data-mypage-auth-notice', '1');
      container.prepend(box);
    }
    box.innerHTML = `
      <h2>로그인이 필요합니다</h2>
      <p class="muted">${escHtml(message || '마이페이지 정보를 확인하려면 먼저 로그인해 주세요.')}</p>
      <div class="row">
        <a class="btn" href="login.html">로그인하러 가기</a>
        <a class="btn secondary" href="index.html">메인으로</a>
      </div>
    `;
  }

function loadMoviePoster(posterEl, movieId, title) {
    if (!posterEl || !movieId) return;
    apiJson(`/api/catalog/artwork?movie_id=${encodeURIComponent(String(movieId))}`, { method: 'GET' })
      .then((res) => {
        const posterUrl = res.ok && res.data ? res.data.poster_url : '';
        if (posterUrl && posterEl.isConnected) {
          const img = document.createElement('img');
          img.src = `/api/images/proxy?url=${encodeURIComponent(posterUrl)}`;
          img.alt = title || '영화 포스터';
          img.onload = () => {
            posterEl.innerHTML = '';
            posterEl.classList.add('has-poster');
            posterEl.appendChild(img);
          };
        }
      })
      .catch(() => {});
  }

  function buildMovieCard(item) {
    const rawId = String(item.kmrd_movie_id || item.movie_id || '');
    const movieId = encodeURIComponent(rawId);
    const title = escHtml(item.title || '제목 없음');
    const orig = escHtml(item.original_title || item.title || 'MOVIE');
    const year = item.year ? escHtml(item.year) : '연도 미상';
    const grade = item.grade ? ` · ${escHtml(item.grade)}` : '';
    const a = document.createElement('a');
    a.className = 'movie';
    a.setAttribute('data-mypage-dynamic', '1');
    a.href = `detail.html?kmrd_movie=${movieId}`;
    a.innerHTML = `
      <div class="poster" data-artwork="${escHtml(rawId)}" style="--p1:#293b51;--p2:#6b5b95">
        <b>${orig}</b>
        <small>POPCORN · MOVIE</small>
      </div>
      <h3>${title}</h3>
      <small>${year}${grade}</small>
    `;
    loadMoviePoster(a.querySelector('.poster'), rawId, item.title);
    return a;
  }

  function buildMovieCard(item) {
    const movieId = encodeURIComponent(String(item.kmrd_movie_id || item.movie_id || ''));
    const title = escHtml(item.title || '제목 없음');
    const orig = escHtml(item.original_title || item.title || 'MOVIE');
    const year = item.year ? escHtml(item.year) : '연도 미상';
    const grade = item.grade ? ` · ${escHtml(item.grade)}` : '';
    const a = document.createElement('a');
    a.className = 'movie';
    a.setAttribute('data-mypage-dynamic', '1');
    a.href = `detail.html?kmrd_movie=${movieId}`;
    a.innerHTML = `
      <div class="poster" data-artwork="${escHtml(item.kmrd_movie_id || item.movie_id || '')}" style="--p1:#293b51;--p2:#6b5b95">
        <b>${orig}</b>
        <small>POPCORN · MOVIE</small>
      </div>
      <h3>${title}</h3>
      <small>${year}${grade}</small>
    `;
    return a;
  }

  // 1) 마이페이지 메인 (mypage.html)
  async function initMypageHome() {
    const rightCol = document.querySelector('main .account-layout > .stack');
    if (!rightCol) return;

    const greetingEl = rightCol.querySelector('p.muted[data-review-text]');
    const infoCard = rightCol.querySelector('.panel.spread');
    const nameEl = infoCard ? infoCard.querySelector('h2') : null;
    const subEl = infoCard ? infoCard.querySelector('small') : null;
    const watchGrid = rightCol.querySelector('section .grid.movies');

    const profileRes = await apiJson('/api/mypage/profile', { method: 'GET' });
    if (profileRes.status === 401) {
      if (greetingEl) greetingEl.textContent = '로그인 후 나의 영화 취향과 기록을 확인할 수 있습니다.';
      if (nameEl) nameEl.textContent = '로그인이 필요합니다';
      if (subEl) subEl.textContent = '회원 전용 영역입니다.';
      renderAuthRequiredNotice(rightCol, '로그인 후 마이페이지 정보를 확인할 수 있습니다.');
      return;
    }
    if (!profileRes.ok) {
      if (subEl) subEl.textContent = profileRes.data.detail || '프로필 정보를 불러오지 못했습니다.';
      return;
    }

    const p = profileRes.data || {};
    const counts = p.counts || {};
    if (greetingEl) {
      greetingEl.textContent = `어서오세요! ${p.nickname || p.name || p.username}님.`;
    }
    if (nameEl) {
      nameEl.textContent = `${p.nickname || p.name || p.username}님`;
    }
    if (subEl) {
      subEl.textContent = `${p.email || ''} · @${p.username || ''} · 찜 ${counts.favorites || 0} · 관심 ${counts.watchlist || 0} · 배우 ${counts.favorite_people || 0} · 별점 ${counts.ratings || 0}`;
    }

    // 관심가는 영화(워치리스트) 미리보기 최대 5편
    if (watchGrid) {
      watchGrid.querySelectorAll('[data-mypage-dynamic]').forEach((el) => el.remove());
      const watchRes = await apiJson('/api/mypage/watchlist', { method: 'GET' });
      const items = watchRes.ok && Array.isArray(watchRes.data.items) ? watchRes.data.items.slice(0, 5) : [];

      if (items.length === 0) {
        const empty = document.createElement('div');
        empty.className = 'panel';
        empty.setAttribute('data-mypage-dynamic', '1');
        empty.style.gridColumn = '1 / -1';
        empty.innerHTML = '<p class="muted">아직 등록된 관심가는 영화가 없습니다. 영화 상세 페이지에서 관심 영화를 추가해 보세요.</p>';
        watchGrid.appendChild(empty);
      } else {
        items.forEach((item) => watchGrid.appendChild(buildMovieCard(item)));
      }
    }
  }

  // 2) 계정 정보 수정 (account.html)
  async function initAccountPage() {
    const rightCol = document.querySelector('main .account-layout > .stack');
    const form = rightCol ? rightCol.querySelector('form.form.two') : null;
    if (!rightCol || !form) return;

    // 기존 데모 폼 핸들러(data-form="demo")와 충돌 방지
    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const inputs = form.querySelectorAll('input');
    const [idInput, nameInput, emailInput, nickInput, pwInput, pwConfirmInput] = inputs;
    const submitBtn = form.querySelector('button.btn');

    let statusEl = form.querySelector('[data-account-status]');
    if (!statusEl) {
      statusEl = document.createElement('p');
      statusEl.className = 'muted full';
      statusEl.setAttribute('data-account-status', '1');
      statusEl.setAttribute('role', 'status');
      const btnRow = form.querySelector('.row.full');
      if (btnRow) {
        form.insertBefore(statusEl, btnRow);
      } else {
        form.appendChild(statusEl);
      }
    }

    const profileRes = await apiJson('/api/mypage/profile', { method: 'GET' });
    if (profileRes.status === 401) {
      renderAuthRequiredNotice(rightCol, '계정 정보를 확인하고 수정하려면 먼저 로그인해 주세요.');
      inputs.forEach((el) => {
        el.disabled = true;
      });
      if (submitBtn) submitBtn.disabled = true;
      return;
    }
    if (!profileRes.ok) {
      statusEl.textContent = profileRes.data.detail || '계정 정보를 불러오지 못했습니다.';
      return;
    }

    const p = profileRes.data || {};
    if (idInput) idInput.value = p.username || '';
    if (nameInput) nameInput.value = p.name || '';
    if (emailInput) emailInput.value = p.email || '';
    if (nickInput) nickInput.value = p.nickname || '';
    if (pwInput) pwInput.value = '';
    if (pwConfirmInput) pwConfirmInput.value = '';

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const nameVal = (nameInput ? nameInput.value : '').trim();
      const emailVal = (emailInput ? emailInput.value : '').trim();
      const nickVal = (nickInput ? nickInput.value : '').trim();
      const newPw = pwInput ? pwInput.value : '';
      const confirmPw = pwConfirmInput ? pwConfirmInput.value : '';

      if (!nameVal || !emailVal || !nickVal) {
        statusEl.textContent = '이름, 이메일, 닉네임을 모두 입력해 주세요.';
        return;
      }
      if (newPw || confirmPw) {
        if (newPw !== confirmPw) {
          statusEl.textContent = '새 비밀번호와 비밀번호 확인이 일치하지 않습니다.';
          return;
        }
      }

      const payload = {
        name: nameVal,
        email: emailVal,
        nickname: nickVal,
      };
      if (newPw) {
        payload.new_password = newPw;
      }

      if (submitBtn) submitBtn.disabled = true;
      statusEl.textContent = '계정 정보를 저장하는 중입니다...';

      try {
        const res = await apiJson('/api/mypage/profile', {
          method: 'PATCH',
          body: JSON.stringify(payload),
        });
        if (!res.ok) {
          statusEl.textContent = res.data.detail || '계정 정보 수정에 실패했습니다.';
          return;
        }
        if (pwInput) pwInput.value = '';
        if (pwConfirmInput) pwConfirmInput.value = '';
        statusEl.textContent = '계정 정보가 성공적으로 수정되었습니다.';
        notify('계정 정보가 수정되었습니다.');
      } catch {
        statusEl.textContent = '서버 통신 중 오류가 발생했습니다.';
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }

function buildRemovableMovieCard(item, deleteUrlPrefix, emptyTarget, emptyText) {
    const rawId = String(item.kmrd_movie_id || item.movie_id || '');
    const movieId = encodeURIComponent(rawId);
    const title = escHtml(item.title || '제목 없음');
    const orig = escHtml(item.original_title || item.title || 'MOVIE');
    const year = item.year ? escHtml(item.year) : '연도 미상';
    const grade = item.grade ? ` · ${escHtml(item.grade)}` : '';

    const panel = document.createElement('div');
    panel.className = 'panel';
    panel.style.padding = '12px';
    panel.setAttribute('data-mypage-dynamic', '1');
    panel.innerHTML = `
      <a class="movie" href="detail.html?kmrd_movie=${movieId}">
        <div class="poster" data-artwork="${escHtml(rawId)}" style="--p1:#293b51;--p2:#6b5b95">
          <b>${orig}</b>
          <small>POPCORN · MOVIE</small>
        </div>
        <h3>${title}</h3>
        <small>${year}${grade}</small>
      </a>
      <div class="row" style="margin-top:12px">
        <a class="btn small secondary" href="detail.html?kmrd_movie=${movieId}">바로가기</a>
        <button class="btn small danger" type="button" data-remove-id="${escHtml(rawId)}">삭제하기</button>
      </div>
    `;

    const delBtn = panel.querySelector('button[data-remove-id]');
    if (delBtn) {
      delBtn.addEventListener('click', async () => {
        if (!rawId) return;
        delBtn.disabled = true;
        try {
          const res = await apiJson(`${deleteUrlPrefix}/${movieId}`, { method: 'DELETE' });
          if (!res.ok) {
            notify(res.data.detail || '삭제에 실패했습니다.');
            delBtn.disabled = false;
            return;
          }
          panel.remove();
          notify('목록에서 삭제되었습니다.');
          if (emptyTarget && !emptyTarget.querySelector('[data-mypage-dynamic]')) {
            const empty = document.createElement('div');
            empty.className = 'panel';
            empty.setAttribute('data-mypage-dynamic', '1');
            empty.style.gridColumn = '1 / -1';
            empty.innerHTML = `<p class="muted">${escHtml(emptyText)}</p>`;
            emptyTarget.appendChild(empty);
          }
        } catch {
          notify('서버 통신 중 오류가 발생했습니다.');
          delBtn.disabled = false;
        }
      });
    }
    loadMoviePoster(panel.querySelector('.poster'), rawId, item.title);
    return panel;
  }

  // 3) 좋아하는 영화 (favorites.html) & 관심가는 영화 (watchlist.html)
  async function initMovieListPage(apiPath, emptyText) {
    const rightCol = document.querySelector('main .account-layout > .stack');
    const grid = rightCol ? rightCol.querySelector('.grid.movies') : null;
    if (!rightCol || !grid) return;

  grid.querySelectorAll('[data-mypage-dynamic]').forEach((el) => el.remove());

    if (pageName === 'watchlist' && !rightCol.querySelector('[data-watchlist-add-bar]')) {
      const bar = document.createElement('div');
      bar.className = 'spread';
      bar.setAttribute('data-watchlist-add-bar', '1');
      bar.innerHTML = '<span></span><a class="btn" href="add-movie.html?target=watchlist">＋ 추가하기</a>';
      rightCol.insertBefore(bar, grid);
    }
    
    const res = await apiJson(apiPath, { method: 'GET' });
    if (res.status === 401) {
      renderAuthRequiredNotice(rightCol, '목록을 확인하려면 먼저 로그인해 주세요.');
      return;
    }
    if (!res.ok) {
      const errBox = document.createElement('div');
      errBox.className = 'panel';
      errBox.setAttribute('data-mypage-dynamic', '1');
      errBox.style.gridColumn = '1 / -1';
      errBox.innerHTML = `<p class="muted">${escHtml(res.data.detail || '목록을 불러오지 못했습니다.')}</p>`;
      grid.appendChild(errBox);
      return;
    }

    const items = Array.isArray(res.data.items) ? res.data.items : [];
    if (items.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'panel';
      empty.setAttribute('data-mypage-dynamic', '1');
      empty.style.gridColumn = '1 / -1';
      empty.innerHTML = `<p class="muted">${escHtml(emptyText)}</p>`;
      grid.appendChild(empty);
      return;
    }

    items.forEach((item) => {
      grid.appendChild(buildRemovableMovieCard(item, apiPath, grid, emptyText));
    });
  }

  // 4) 좋아하는 배우 (favorite-people.html)
  async function initFavoritePeoplePage() {
    const rightCol = document.querySelector('main .account-layout > .stack');
    const grid = rightCol ? rightCol.querySelector('.grid.people-list') : null;
    if (!rightCol || !grid) return;

    grid.querySelectorAll(':scope > :not([data-review-only])').forEach((el) => el.remove());

    const res = await apiJson('/api/mypage/favorite-people', { method: 'GET' });
    if (res.status === 401) {
      renderAuthRequiredNotice(rightCol, '좋아하는 배우 목록을 확인하려면 먼저 로그인해 주세요.');
      return;
    }
    if (!res.ok) {
      const errBox = document.createElement('div');
      errBox.className = 'panel';
      errBox.setAttribute('data-mypage-dynamic', '1');
      errBox.style.gridColumn = '1 / -1';
      errBox.innerHTML = `<p class="muted">${escHtml(res.data.detail || '관심 인물 목록을 불러오지 못했습니다.')}</p>`;
      grid.appendChild(errBox);
      return;
    }
    grid.querySelectorAll(':scope > :not([data-review-only])').forEach((el) => el.remove());
    const emptyText = '아직 등록된 좋아하는 배우·감독이 없습니다.';
    const items = Array.isArray(res.data.items) ? res.data.items : [];
    if (items.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'panel';
      empty.setAttribute('data-mypage-dynamic', '1');
      empty.style.gridColumn = '1 / -1';
      empty.innerHTML = `<p class="muted">${escHtml(emptyText)}</p>`;
      grid.appendChild(empty);
      return;
    }

    items.forEach((item) => {
      const rawId = String(item.kmrd_person_id || item.person_id || item.people_id || '');
      const personId = encodeURIComponent(rawId);
      const name = escHtml(item.name || item.korean || '이름 없음');
      const sub = escHtml(item.original || item.original_name || '영화인');

      const panel = document.createElement('div');
      panel.className = 'panel';
      panel.style.padding = '12px';
      panel.setAttribute('data-mypage-dynamic', '1');
      panel.innerHTML = `
        <div class="person">
          <div class="avatar person-avatar" data-profile-id="${escHtml(rawId)}" data-profile-url="">
            <span class="profile-placeholder">
              <svg aria-hidden="true" viewBox="0 0 32 32"><circle cx="16" cy="10" fill="currentColor" r="6"></circle><path d="M4 30v-4a12 12 0 0 1 24 0v4z" fill="currentColor"></path></svg>
              <span>준비중</span>
            </span>
          </div>
          <div class="person-label">
            <b>${name}</b><br/>
            <small>${sub}</small>
          </div>
        </div>
        <div class="row" style="margin-top:12px">
          <a class="btn small secondary" href="person-films.html?kmrd_person=${personId}">바로가기</a>
          <button class="btn small danger" type="button" data-remove-id="${escHtml(rawId)}">삭제하기</button>
        </div>
      `;

      const delBtn = panel.querySelector('button[data-remove-id]');
      if (delBtn) {
        delBtn.addEventListener('click', async () => {
          if (!rawId) return;
          delBtn.disabled = true;
          try {
            const delRes = await apiJson(`/api/mypage/favorite-people/${personId}`, { method: 'DELETE' });
            if (!delRes.ok) {
              notify(delRes.data.detail || '삭제에 실패했습니다.');
              delBtn.disabled = false;
              return;
            }
            panel.remove();
            notify('관심 인물에서 삭제되었습니다.');
            if (!grid.querySelector('[data-mypage-dynamic]')) {
              const empty = document.createElement('div');
              empty.className = 'panel';
              empty.setAttribute('data-mypage-dynamic', '1');
              empty.style.gridColumn = '1 / -1';
              empty.innerHTML = `<p class="muted">${escHtml(emptyText)}</p>`;
              grid.appendChild(empty);
            }
          } catch {
            notify('서버 통신 중 오류가 발생했습니다.');
            delBtn.disabled = false;
          }
        });
      }
     grid.appendChild(panel);

      // 인물 프로필 사진 조회 (/api/catalog/person-profile)
      if (rawId) {
        const avatarEl = panel.querySelector('.person-avatar');
        apiJson(`/api/catalog/person-profile?person_id=${personId}`, { method: 'GET' })
          .then((pRes) => {
            const profileUrl = pRes.ok && pRes.data ? pRes.data.profile_url : '';
            if (profileUrl && avatarEl && avatarEl.isConnected) {
              const img = document.createElement('img');
              img.src = `/api/images/proxy?url=${encodeURIComponent(profileUrl)}`;
              img.alt = item.name || item.korean || '인물 프로필';
              img.onload = () => {
                avatarEl.innerHTML = '';
                avatarEl.classList.add('has-photo');
                avatarEl.appendChild(img);
              };
            }
          })
          .catch(() => {});
      }
    });
  }

// 5) 영화 검색·추가 팝업 (add-movie.html — favorites / watchlist 공용)
  async function initAddMovieModal() {
    const modal = document.querySelector('.overlay .modal');
    if (!modal) return;

    const params = new URLSearchParams(location.search);
    const isWatchlist = params.get('target') === 'watchlist';
    const postUrl = isWatchlist ? '/api/mypage/watchlist' : '/api/mypage/favorites';
    const backHref = isWatchlist ? 'watchlist.html' : 'favorites.html';

    const titleEl = modal.querySelector('h2');
    if (titleEl && isWatchlist) {
      titleEl.textContent = '관심가는 영화 선택';
    }
    modal.querySelectorAll('a[data-nav="favorites"]').forEach((a) => {
      a.href = backHref;
    });

    const form = modal.querySelector('form.search-large');
    const input = form ? form.querySelector('input') : null;
    const grid = modal.querySelector('.grid.movies');
    if (!form || !input || !grid) return;

    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const renderMessage = (msg) => {
      grid.querySelectorAll('[data-mypage-dynamic]').forEach((el) => el.remove());
      const box = document.createElement('div');
      box.className = 'panel';
      box.setAttribute('data-mypage-dynamic', '1');
      box.style.gridColumn = '1 / -1';
      box.innerHTML = `<p class="muted">${escHtml(msg)}</p>`;
      grid.appendChild(box);
    };

    renderMessage('영화 제목을 입력하고 검색을 눌러 추가할 영화를 찾아보세요.');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const q = (input.value || '').trim();
      if (!q) {
        renderMessage('검색할 영화 제목을 입력해 주세요.');
        input.focus();
        return;
      }

      renderMessage('영화를 검색하는 중입니다...');
      try {
        const res = await apiJson(`/api/catalog/search?kind=movies&q=${encodeURIComponent(q)}&size=12`, { method: 'GET' });
        if (!res.ok) {
          renderMessage(res.data.detail || '영화 검색에 실패했습니다.');
          return;
        }
        const items = Array.isArray(res.data.items) ? res.data.items : [];
        if (items.length === 0) {
          renderMessage('검색 결과가 없습니다. 다른 제목으로 검색해 보세요.');
          return;
        }

        grid.querySelectorAll('[data-mypage-dynamic]').forEach((el) => el.remove());
        items.forEach((item) => {
          const rawId = String(item.kmrd_movie_id || item.movie_id || '');
          const movieId = encodeURIComponent(rawId);
          const title = escHtml(item.title || '제목 없음');
          const orig = escHtml(item.original_title || item.title || 'MOVIE');
          const year = item.year ? escHtml(item.year) : '연도 미상';
          const grade = item.grade ? ` · ${escHtml(item.grade)}` : '';

          const panel = document.createElement('div');
          panel.className = 'panel';
          panel.style.padding = '10px';
          panel.setAttribute('data-mypage-dynamic', '1');
          panel.innerHTML = `
            <a class="movie" href="detail.html?kmrd_movie=${movieId}">
              <div class="poster" data-artwork="${escHtml(rawId)}" style="--p1:#293b51;--p2:#6b5b95">
                <b>${orig}</b>
                <small>POPCORN · MOVIE</small>
              </div>
              <h3>${title}</h3>
              <small>${year}${grade}</small>
            </a>
            <div style="margin-top:12px">
              <button class="btn small" type="button" data-add-movie-id="${escHtml(rawId)}">추가하기</button>
            </div>
          `;

          const addBtn = panel.querySelector('button[data-add-movie-id]');
          if (addBtn) {
            addBtn.addEventListener('click', async () => {
              if (!rawId) return;
              addBtn.disabled = true;
              addBtn.textContent = '추가 중...';
              try {
                const addRes = await apiJson(postUrl, {
                  method: 'POST',
                  body: JSON.stringify({ movie_id: rawId }),
                });
                if (addRes.status === 401) {
                  notify('로그인 후 추가할 수 있습니다.');
                  addBtn.disabled = false;
                  addBtn.textContent = '추가하기';
                  return;
                }
                if (!addRes.ok) {
                  notify(addRes.data.detail || '영화 추가에 실패했습니다.');
                  addBtn.disabled = false;
                  addBtn.textContent = '추가하기';
                  return;
                }
                addBtn.textContent = '추가됨 ✓';
                addBtn.className = 'btn small secondary';
                notify(isWatchlist ? '관심가는 영화에 추가되었습니다.' : '좋아하는 영화에 추가되었습니다.');
              } catch {
                notify('서버 통신 중 오류가 발생했습니다.');
                addBtn.disabled = false;
                addBtn.textContent = '추가하기';
              }
            });
          }
      grid.appendChild(panel);

          // 인물 프로필 사진 조회 (/api/catalog/person-profile -> /api/images/proxy)
          if (rawId) {
            const avatarEl = panel.querySelector('.person-avatar');
            apiJson(`/api/catalog/person-profile?person_id=${encodeURIComponent(rawId)}`, { method: 'GET' })
              .then((pRes) => {
                const profileUrl = pRes.ok && pRes.data ? pRes.data.profile_url : '';
                if (profileUrl && avatarEl && avatarEl.isConnected) {
                  const img = document.createElement('img');
                  img.alt = item.name || '인물 프로필';
                  img.onload = () => {
                    avatarEl.innerHTML = '';
                    avatarEl.classList.add('has-photo');
                    avatarEl.appendChild(img);
                  };
                  img.src = `/api/images/proxy?url=${encodeURIComponent(profileUrl)}`;
                }
              })
              .catch(() => {});
          }
        });
      } catch {
        renderMessage('서버와 연결할 수 없습니다.');
      }
    });
  }

  // 6) 배우 검색·추가 팝업 (add-person.html)
  async function initAddPersonModal() {
    const modal = document.querySelector('.overlay .modal');
    if (!modal) return;

    const form = modal.querySelector('form.search-large');
    const input = form ? form.querySelector('input') : null;
    const grid = modal.querySelector('.grid.people-list');
    if (!form || !input || !grid) return;

    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const renderMessage = (msg) => {
      grid.querySelectorAll('[data-mypage-dynamic]').forEach((el) => el.remove());
      const box = document.createElement('div');
      box.className = 'panel';
      box.setAttribute('data-mypage-dynamic', '1');
      box.style.gridColumn = '1 / -1';
      box.innerHTML = `<p class="muted">${escHtml(msg)}</p>`;
      grid.appendChild(box);
    };

    renderMessage('배우·감독 이름을 입력하고 검색을 눌러 추가할 인물을 찾아보세요.');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const q = (input.value || '').trim();
      if (!q) {
        renderMessage('검색할 배우 이름을 입력해 주세요.');
        input.focus();
        return;
      }

      renderMessage('인물을 검색하는 중입니다...');
      try {
        const res = await apiJson(`/api/catalog/search?kind=people&q=${encodeURIComponent(q)}&size=12`, { method: 'GET' });
        if (!res.ok) {
          renderMessage(res.data.detail || '인물 검색에 실패했습니다.');
          return;
        }
        const items = Array.isArray(res.data.items) ? res.data.items : [];
        if (items.length === 0) {
          renderMessage('검색 결과가 없습니다. 다른 이름으로 검색해 보세요.');
          return;
        }

        grid.querySelectorAll('[data-mypage-dynamic]').forEach((el) => el.remove());
        items.forEach((item) => {
          const rawId = String(item.kmrd_person_id || item.person_id || '');
          const name = escHtml(item.name || '이름 없음');
          const sub = escHtml(item.original_name || '영화인');

          const panel = document.createElement('div');
          panel.className = 'panel';
          panel.style.padding = '10px';
          panel.setAttribute('data-mypage-dynamic', '1');
          panel.innerHTML = `
            <div class="person">
              <div class="avatar person-avatar" data-profile-id="${escHtml(rawId)}" data-profile-url="">
                <span class="profile-placeholder">
                  <svg aria-hidden="true" viewBox="0 0 32 32"><circle cx="16" cy="10" fill="currentColor" r="6"></circle><path d="M4 30v-4a12 12 0 0 1 24 0v4z" fill="currentColor"></path></svg>
                  <span>준비중</span>
                </span>
              </div>
              <div class="person-label">
                <b>${name}</b><br/>
                <small>${sub}</small>
              </div>
            </div>
            <div style="margin-top:12px">
              <button class="btn small" type="button" data-add-person-id="${escHtml(rawId)}">추가하기</button>
            </div>
          `;

          const addBtn = panel.querySelector('button[data-add-person-id]');
          if (addBtn) {
            addBtn.addEventListener('click', async () => {
              if (!rawId) return;
              addBtn.disabled = true;
              addBtn.textContent = '추가 중...';
              try {
                const addRes = await apiJson('/api/mypage/favorite-people', {
                  method: 'POST',
                  body: JSON.stringify({ person_id: rawId }),
                });
                if (addRes.status === 401) {
                  notify('로그인 후 추가할 수 있습니다.');
                  addBtn.disabled = false;
                  addBtn.textContent = '추가하기';
                  return;
                }
                if (!addRes.ok) {
                  notify(addRes.data.detail || '관심 인물 추가에 실패했습니다.');
                  addBtn.disabled = false;
                  addBtn.textContent = '추가하기';
                  return;
                }
                addBtn.textContent = '추가됨 ✓';
                addBtn.className = 'btn small secondary';
                notify('좋아하는 배우에 추가되었습니다.');
              } catch {
                notify('서버 통신 중 오류가 발생했습니다.');
                addBtn.disabled = false;
                addBtn.textContent = '추가하기';
              }
            });
          }
        grid.appendChild(panel);

          // 인물 프로필 사진 조회 (/api/catalog/person-profile -> /api/images/proxy)
          if (rawId) {
            const avatarEl = panel.querySelector('.person-avatar');
            apiJson(`/api/catalog/person-profile?person_id=${encodeURIComponent(rawId)}`, { method: 'GET' })
              .then((pRes) => {
                const profileUrl = pRes.ok && pRes.data ? pRes.data.profile_url : '';
                if (profileUrl && avatarEl && avatarEl.isConnected) {
                  const img = document.createElement('img');
                  img.alt = item.name || '인물 프로필';
                  img.onload = () => {
                    avatarEl.innerHTML = '';
                    avatarEl.classList.add('has-photo');
                    avatarEl.appendChild(img);
                  };
                  img.onerror = () => img.remove();
                  img.src = `/api/images/proxy?url=${encodeURIComponent(profileUrl)}`;
                }
              })
              .catch(() => {});
          }
        });
      } catch {
        renderMessage('서버와 연결할 수 없습니다.');
      }
    });
  }

  // 5) 영화 상세 화면 관심목록·나의 평점 연동 (detail.html)
  function initDetailActions() {
    const movieId = new URLSearchParams(location.search).get('kmrd_movie');
    if (!movieId) return;

    const mainEl = document.querySelector('main');
    if (!mainEl) return;

    let boundBtn = null;

    async function bindControls() {
      const saveBtn = mainEl.querySelector('button[data-action="save"]');
      const starBtns = Array.from(mainEl.querySelectorAll('button.star[data-action^="star:"]'));
      const scoreEl = mainEl.querySelector('.stars b');
      if (!saveBtn || saveBtn === boundBtn) return;
      boundBtn = saveBtn;

      let loggedIn = true;
      let isWatchlist = false;
      let myStars = 0;

      const renderState = () => {
        saveBtn.textContent = isWatchlist ? '✓ 관심 등록됨' : '＋ 관심목록 추가';
        starBtns.forEach((btn, idx) => {
          btn.classList.toggle('off', idx + 1 > myStars);
        });
        if (scoreEl) {
          scoreEl.textContent = myStars > 0 ? `${myStars}.0` : '미등록';
        }
      };

      try {
        const [watchRes, rateRes] = await Promise.all([
          apiJson('/api/mypage/watchlist', { method: 'GET' }),
          apiJson('/api/mypage/ratings', { method: 'GET' }),
        ]);

        if (watchRes.status === 401 || rateRes.status === 401) {
          loggedIn = false;
        } else {
          if (watchRes.ok && Array.isArray(watchRes.data.items)) {
            isWatchlist = watchRes.data.items.some(
              (item) => String(item.kmrd_movie_id || item.movie_id) === String(movieId)
            );
          }
          if (rateRes.ok && Array.isArray(rateRes.data.items)) {
            const found = rateRes.data.items.find(
              (item) => String(item.kmrd_movie_id || item.movie_id) === String(movieId)
            );
            if (found && Number(found.rate) > 0) {
              myStars = Math.max(1, Math.min(5, Math.round(Number(found.rate) / 2)));
            }
          }
          renderState();
        }
      } catch {
        // 초기 조회 실패 시 기본 UI 유지
      }

      saveBtn.addEventListener('click', async (e) => {
        e.preventDefault();
        e.stopImmediatePropagation();
        if (!loggedIn) {
          notify('관심목록 기능은 로그인 후 이용할 수 있습니다.');
          return;
        }
        saveBtn.disabled = true;
        try {
          const res = isWatchlist
            ? await apiJson(`/api/mypage/watchlist/${encodeURIComponent(movieId)}`, { method: 'DELETE' })
            : await apiJson('/api/mypage/watchlist', {
                method: 'POST',
                body: JSON.stringify({ movie_id: String(movieId) }),
              });
          if (res.status === 401) {
            loggedIn = false;
            notify('로그인 후 이용할 수 있습니다.');
            return;
          }
          if (!res.ok) {
            notify(res.data.detail || '관심목록 처리에 실패했습니다.');
            return;
          }
          isWatchlist = !isWatchlist;
          renderState();
          notify(isWatchlist ? '관심가는 영화에 추가했습니다.' : '관심가는 영화에서 해제했습니다.');
        } catch {
          notify('서버 통신 중 오류가 발생했습니다.');
        } finally {
          saveBtn.disabled = false;
        }
      });

      starBtns.forEach((btn) => {
        btn.addEventListener('click', async (e) => {
          e.preventDefault();
          e.stopImmediatePropagation();
          if (!loggedIn) {
            notify('별점 등록은 로그인 후 이용할 수 있습니다.');
            return;
          }
          const star = Number((btn.getAttribute('data-action') || '').split(':')[1]);
          if (!star || star < 1 || star > 5) return;
          const res = await apiJson('/api/mypage/ratings', {
            method: 'POST',
            body: JSON.stringify({ movie_id: String(movieId), rate: star * 2 }),
          });
          if (res.status === 401) {
            loggedIn = false;
            notify('로그인 후 이용할 수 있습니다.');
            return;
          }
          if (!res.ok) {
            notify(res.data.detail || '별점 저장에 실패했습니다.');
            return;
          }
          myStars = star;
          renderState();
          notify(`나의 평점 ${star}.0점이 저장되었습니다.`);
        });
      });
    }

    bindControls();
    const observer = new MutationObserver(() => bindControls());
    observer.observe(mainEl, { childList: true, subtree: true });
  }

  // 6) 인물 참여작 화면 좋아하는 인물 버튼 연동 (person-films.html)
  function initPersonFavoriteAction() {
    const params = new URLSearchParams(location.search);
    const personId = params.get('kmrd_person') || params.get('person');
    if (!personId) return;

    const mainEl = document.querySelector('main');
    if (!mainEl) return;

    let boundBtn = null;
    let loggedIn = true;
    let isFav = false;
    let initialized = false;

    const renderBtn = (btn) => {
      if (!btn) return;
      btn.textContent = isFav ? '♥ 좋아하는 인물 해제' : '♡ 좋아하는 인물 추가';
    };

    async function loadInitialState(btn) {
      if (initialized) {
        renderBtn(btn);
        return;
      }
      initialized = true;
      try {
        const res = await apiJson('/api/mypage/favorite-people', { method: 'GET' });
        if (res.status === 401) {
          loggedIn = false;
          isFav = false;
        } else if (res.ok && Array.isArray(res.data.items)) {
          isFav = res.data.items.some(
            (item) => String(item.kmrd_person_id || item.person_id) === String(personId)
          );
        }
      } catch {
        // 초기 조회 실패 시 기본 상태 유지
      }
      renderBtn(boundBtn || btn);
    }

    function bindButton() {
      const btn = mainEl.querySelector('#kfav');
      if (!btn || btn === boundBtn) return;
      boundBtn = btn;

      renderBtn(btn);
      loadInitialState(btn);

      // 기존 kmrd-ui.js의 로컬 onclick 핸들러를 실제 DB API 호출로 대체
      btn.onclick = async (e) => {
        e.preventDefault();
        e.stopImmediatePropagation();
        if (!loggedIn) {
          notify('좋아하는 인물 기능은 로그인 후 이용할 수 있습니다.');
          return;
        }
        btn.disabled = true;
        try {
          const res = isFav
            ? await apiJson(`/api/mypage/favorite-people/${encodeURIComponent(personId)}`, {
                method: 'DELETE',
              })
            : await apiJson('/api/mypage/favorite-people', {
                method: 'POST',
                body: JSON.stringify({ person_id: String(personId) }),
              });

          if (res.status === 401) {
            loggedIn = false;
            notify('로그인 후 이용할 수 있습니다.');
            return;
          }
          if (!res.ok) {
            notify(res.data.detail || '좋아하는 인물 처리에 실패했습니다.');
            return;
          }
          isFav = !isFav;
          renderBtn(btn);
          notify(isFav ? '좋아하는 배우에 추가했습니다.' : '좋아하는 배우에서 해제했습니다.');
        } catch {
          notify('서버 통신 중 오류가 발생했습니다.');
        } finally {
          btn.disabled = false;
        }
      };
    }

    bindButton();
    const observer = new MutationObserver(() => bindButton());
    observer.observe(mainEl, { childList: true, subtree: true });
  }

  function start() {
    if (pageName === 'mypage') {
      initMypageHome();
    } else if (pageName === 'account') {
      initAccountPage();
    } else if (pageName === 'favorites') {
      initMovieListPage('/api/mypage/favorites', '아직 등록된 좋아하는 영화가 없습니다.');
    } else if (pageName === 'watchlist') {
      initMovieListPage('/api/mypage/watchlist', '아직 등록된 관심가는 영화가 없습니다.');
    } else if (pageName === 'favorite-people') {
      initFavoritePeoplePage();
    } else if (pageName === 'add-movie') {
      initAddMovieModal();
    } else if (pageName === 'add-person') {
      initAddPersonModal();
    } else if (pageName === 'detail') {
      initDetailActions();
    } else if (pageName === 'person-films') {
      initPersonFavoriteAction();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();