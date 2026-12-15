/**
 * 관리자 전용 프런트엔드 연동 스크립트 (STEP 14-07)
 * - 대상: admin.html, admin-users.html (이후 admin-inquiries, admin-notices 확장)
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

  // 일반 페이지에서 관리자(role=admin) 로그인 상태일 때만 헤더·마이페이지에 관리자 이동 버튼 노출
  async function injectAdminShortcutIfAdmin() {
    if (pageName.startsWith('admin')) return;
    try {
      const res = await fetch('/api/auth/session', { credentials: 'same-origin' });
      if (!res.ok) return;
      const data = await res.json();
      if (!data || !data.authenticated || String(data.role || '').trim().toLowerCase() !== 'admin') {
        return;
      }

      const nav = document.querySelector('header.header nav.nav');
      if (nav && !nav.querySelector('[data-admin-shortcut]')) {
        const a = document.createElement('a');
        a.href = 'admin.html';
        a.textContent = '관리자';
        a.setAttribute('data-admin-shortcut', '1');
        nav.appendChild(a);
      }

      if (pageName === 'mypage') {
        const btnRow = document.querySelector('main .account-layout .panel.spread .row');
        if (btnRow && !btnRow.querySelector('[data-admin-shortcut]')) {
          const btn = document.createElement('a');
          btn.className = 'btn';
          btn.href = 'admin.html';
          btn.textContent = '관리자 페이지';
          btn.setAttribute('data-admin-shortcut', '1');
          btnRow.appendChild(btn);
        }
      }
    } catch {
      // 세션 조회 실패 시 조용히 무시
    }
  }

  if (!['admin', 'admin-users', 'admin-inquiries', 'admin-notices', 'admin-movies', 'admin-movie-add', 'admin-movie-edit', 'admin-answer', 'admin-notice-detail'].includes(pageName)) {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', injectAdminShortcutIfAdmin);
    } else {
      injectAdminShortcutIfAdmin();
    }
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

  const formatDate = (raw) => {
    const str = String(raw || '').trim();
    if (!str) return '-';
    return str.slice(0, 10).replace(/-/g, '.');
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

  function renderAdminAuthNotice(main, status, detail) {
    if (!main) return;
    let box = main.querySelector('[data-admin-auth-notice]');
    if (!box) {
      box = document.createElement('div');
      box.className = 'panel stack';
      box.setAttribute('data-admin-auth-notice', '1');
      main.prepend(box);
    }
    const title = status === 401 ? '관리자 로그인이 필요합니다' : '관리자 권한이 필요합니다';
    const msg =
      detail ||
      (status === 401
        ? '관리자 기능을 사용하려면 먼저 관리자 계정으로 로그인해 주세요.'
        : '일반 회원 계정으로는 관리자 페이지에 접근할 수 없습니다.');
    box.innerHTML = `
      <h2>${escHtml(title)}</h2>
      <p class="muted">${escHtml(msg)}</p>
      <div class="row">
        <a class="btn" href="login.html">로그인 페이지로</a>
        <a class="btn secondary" href="index.html">메인으로</a>
      </div>
    `;
  }

  async function ensureAdminSession(container, clearContainer = false) {
    try {
      const res = await apiJson('/api/auth/session', { method: 'GET' });
      if (res.ok && res.data && res.data.authenticated && String(res.data.role || '').trim().toLowerCase() === 'admin') {
        return true;
      }
      const status = res.ok && res.data && res.data.authenticated ? 403 : 401;
      if (container) {
        if (clearContainer) container.innerHTML = '';
        renderAdminAuthNotice(container, status);
      }
      return false;
    } catch {
      if (container) {
        if (clearContainer) container.innerHTML = '';
        renderAdminAuthNotice(container, 401);
      }
      return false;
    }
  }

  function renderPagination(paginationEl, total, page, size, onMove) {
    if (!paginationEl) return;
    paginationEl.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());

    const totalPages = Math.max(1, Math.ceil(total / size));
    const startPage = Math.max(1, page - 2);
    const endPage = Math.min(totalPages, startPage + 4);

    const addBtn = (label, targetPage, isActive = false, disabled = false) => {
      const a = document.createElement('a');
      a.href = '#';
      a.textContent = label;
      a.setAttribute('data-admin-dynamic', '1');
      if (isActive) a.className = 'active';
      if (disabled) {
        a.style.opacity = '0.4';
        a.style.pointerEvents = 'none';
      } else {
        a.addEventListener('click', (e) => {
          e.preventDefault();
          onMove(targetPage);
        });
      }
      paginationEl.appendChild(a);
    };

    addBtn('«', 1, false, page <= 1);
    addBtn('‹', Math.max(1, page - 1), false, page <= 1);
    for (let p = startPage; p <= endPage; p += 1) {
      addBtn(String(p), p, p === page, false);
    }
    addBtn('›', Math.min(totalPages, page + 1), false, page >= totalPages);
    addBtn('»', totalPages, false, page >= totalPages);
  }

  // 1) 관리자 대시보드 (admin.html)
  async function initAdminDashboard() {
    const main = document.querySelector('main');
    const kpiStrongs = document.querySelectorAll('main .grid.kpis .panel.kpi strong');
    const tbody = document.querySelector('main table tbody');
    if (!main) return;

    const summaryRes = await apiJson('/api/admin/summary', { method: 'GET' });
    if (summaryRes.status === 401 || summaryRes.status === 403) {
      renderAdminAuthNotice(main, summaryRes.status, summaryRes.data.detail);
      return;
    }
    if (!summaryRes.ok) {
      notify(summaryRes.data.detail || '대시보드 요약 정보를 불러오지 못했습니다.');
      return;
    }

    const s = summaryRes.data || {};
    if (kpiStrongs[0]) kpiStrongs[0].textContent = `${Number(s.total_users || 0).toLocaleString()}명`;
    if (kpiStrongs[1]) kpiStrongs[1].textContent = `${Number(s.pending_inquiries || 0).toLocaleString()}건`;

    // 보유 영화 DB 건수 + 최근 공지/게시글 5개 병렬 조회
    const [movieRes, noticeRes, postRes] = await Promise.all([
      apiJson('/api/catalog/search?kind=movies&size=1', { method: 'GET' }),
      apiJson('/api/support/notices?page=1&size=5', { method: 'GET' }),
      apiJson('/api/board/posts?page=1&size=5', { method: 'GET' }),
    ]);

    if (kpiStrongs[2]) {
      const movieTotal = movieRes.ok ? Number(movieRes.data.total || 0) : 0;
      kpiStrongs[2].textContent = movieTotal > 0 ? `${movieTotal.toLocaleString()}편` : '—';
    }

    if (!tbody) return;
    tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());

    const notices = (noticeRes.ok && Array.isArray(noticeRes.data.items) ? noticeRes.data.items : []).map((n) => ({
      id: n.notice_id || n.id,
      kind: '공지',
      authorId: n.login_id || (n.user_id ? `#${n.user_id}` : '-'),
      nickname: n.author || '관리자',
      title: n.title || '(제목 없음)',
      createdAt: n.created_at || '',
      href: `admin-notices.html?id=${encodeURIComponent(String(n.notice_id || n.id || ''))}`,
    }));

    const posts = (postRes.ok && Array.isArray(postRes.data.items) ? postRes.data.items : []).map((p) => ({
      id: p.post_id || p.id,
      kind: '자유게시판',
      authorId: p.login_id || (p.user_id ? `#${p.user_id}` : '-'),
      nickname: p.author || '회원',
      title: p.title || '(제목 없음)',
      createdAt: p.created_at || '',
      href: `post-detail.html?id=${encodeURIComponent(String(p.post_id || p.id || ''))}`,
    }));

    const merged = [...notices, ...posts]
      .sort((a, b) => String(b.createdAt).localeCompare(String(a.createdAt)))
      .slice(0, 5);

    if (merged.length === 0) {
      const emptyTr = document.createElement('tr');
      emptyTr.setAttribute('data-admin-dynamic', '1');
      emptyTr.innerHTML = '<td colspan="6" class="muted">최근 등록된 공지사항이나 게시글이 없습니다.</td>';
      tbody.appendChild(emptyTr);
      return;
    }

    merged.forEach((row) => {
      const tr = document.createElement('tr');
      tr.setAttribute('data-admin-dynamic', '1');
      tr.innerHTML = `
        <td>${escHtml(row.id)}</td>
        <td>${escHtml(row.kind)}</td>
        <td>${escHtml(row.authorId)}</td>
        <td>${escHtml(row.nickname)}</td>
        <td><a href="${escHtml(row.href)}">${escHtml(row.title)}</a></td>
        <td>${escHtml(formatDate(row.createdAt))}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  // 2) 회원 관리 (admin-users.html)
  async function initAdminUsersPage() {
    const main = document.querySelector('main');
    const tbody = document.querySelector('main table tbody');
    const paginationEl = document.querySelector('main .pagination');
    const spreadEl = document.querySelector('main .spread');
    const searchInput = document.querySelector('main .spread input');
    if (!main || !tbody) return;

    let currentPage = 1;
    let currentQuery = '';
    let currentStatus = 'all';
    const pageSize = 10;

    if (spreadEl && !spreadEl.querySelector('[data-admin-status-filter]')) {
      const statusSelect = document.createElement('select');
      statusSelect.setAttribute('data-admin-status-filter', '1');
      statusSelect.style.maxWidth = '160px';
      statusSelect.innerHTML = `
        <option value="all">전체 상태</option>
        <option value="active">정상</option>
        <option value="warned">경고</option>
        <option value="suspended">정지</option>
      `;
      statusSelect.addEventListener('change', () => {
        currentStatus = statusSelect.value || 'all';
        currentPage = 1;
        loadUsers();
      });
      const firstChild = spreadEl.firstElementChild;
      if (firstChild && firstChild.tagName === 'SPAN' && !firstChild.textContent.trim()) {
        spreadEl.replaceChild(statusSelect, firstChild);
      } else {
        spreadEl.prepend(statusSelect);
      }
    }

    if (searchInput) {
      if (spreadEl && !spreadEl.querySelector('[data-admin-user-search]')) {
        const searchWrap = document.createElement('div');
        searchWrap.className = 'row';
        searchInput.parentElement.insertBefore(searchWrap, searchInput);
        searchWrap.appendChild(searchInput);

        const searchBtn = document.createElement('button');
        searchBtn.className = 'btn small secondary';
        searchBtn.type = 'button';
        searchBtn.textContent = '검색';
        searchBtn.setAttribute('data-admin-user-search', '1');
        searchBtn.addEventListener('click', () => {
          currentQuery = (searchInput.value || '').trim();
          currentPage = 1;
          loadUsers();
        });
        searchWrap.appendChild(searchBtn);
      }

      searchInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          currentQuery = (searchInput.value || '').trim();
          currentPage = 1;
          loadUsers();
        }
      });
    }

    async function runUserAction(userId, action, label) {
      if (action === 'suspend' && !confirm('이 회원을 정지 상태로 전환하시겠습니까?')) return;
      if (action === 'promote_admin' && !confirm('이 회원에게 관리자 권한을 부여하시겠습니까?')) return;
      if (action === 'demote_member' && !confirm('이 회원의 관리자 권한을 해제하시겠습니까?')) return;
      const res = await apiJson(`/api/admin/users/${encodeURIComponent(String(userId))}/status`, {
        method: 'POST',
        body: JSON.stringify({ action }),
      });
      if (!res.ok) {
        notify(res.data.detail || `${label} 처리에 실패했습니다.`);
        return;
      }
      notify(`${label} 처리가 완료되었습니다.`);
      loadUsers();
    }

    async function loadUsers() {
      tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());

      const loadingTr = document.createElement('tr');
      loadingTr.setAttribute('data-admin-dynamic', '1');
      loadingTr.innerHTML = '<td colspan="6" class="muted">회원 목록을 불러오는 중입니다...</td>';
      tbody.appendChild(loadingTr);

      const qs = new URLSearchParams({
        page: String(currentPage),
        size: String(pageSize),
      });
      if (currentQuery) qs.set('q', currentQuery);
      if (currentStatus && currentStatus !== 'all') qs.set('status', currentStatus);

      try {
        const res = await apiJson(`/api/admin/users?${qs.toString()}`, { method: 'GET' });
        tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());

        if (res.status === 401 || res.status === 403) {
          renderAdminAuthNotice(main, res.status, res.data.detail);
          return;
        }
        if (!res.ok) {
          const errTr = document.createElement('tr');
          errTr.setAttribute('data-admin-dynamic', '1');
          errTr.innerHTML = `<td colspan="6" class="muted">${escHtml(res.data.detail || '회원 목록을 불러오지 못했습니다.')}</td>`;
          tbody.appendChild(errTr);
          return;
        }

        const items = Array.isArray(res.data.items) ? res.data.items : [];
        const total = Number(res.data.total || 0);

        if (items.length === 0) {
          const emptyTr = document.createElement('tr');
          emptyTr.setAttribute('data-admin-dynamic', '1');
          emptyTr.innerHTML = '<td colspan="6" class="muted">조건에 맞는 회원이 없습니다.</td>';
          tbody.appendChild(emptyTr);
        } else {
          items.forEach((u) => {
            const statusId = Number(u.user_status_id || 1);
            const statusClass = statusId === 3 ? 'status red' : statusId === 2 ? 'status orange' : 'status green';
            const statusLabel = u.status_name || (statusId === 3 ? '정지' : statusId === 2 ? '경고' : '정상');
            const isAdmin = String(u.role || '').toLowerCase() === 'admin';
            const roleTag = isAdmin ? ' (관리자)' : '';

            const tr = document.createElement('tr');
            tr.setAttribute('data-admin-dynamic', '1');
            tr.innerHTML = `
              <td>${escHtml(u.login_id || u.username)}${escHtml(roleTag)}</td>
              <td>${escHtml(u.name || '')} <small class="muted">(${escHtml(u.nickname || '')})</small></td>
              <td>${escHtml(u.email || '')}</td>
              <td><span class="${statusClass}">${escHtml(statusLabel)}</span></td>
              <td>${escHtml(u.warning_count ?? 0)}</td>
              <td>
                <div class="row">
                  <button class="btn small secondary" type="button" data-user-act="warn">경고 추가</button>
                  <button class="btn small secondary" type="button" data-user-act="unwarn">경고 제거</button>
                  <button class="btn small ${statusId === 3 ? 'secondary' : 'danger'}" type="button" data-user-act="${statusId === 3 ? 'unsuspend' : 'suspend'}">${statusId === 3 ? '정지 해제' : '회원정지'}</button>
                  <button class="btn small secondary" type="button" data-user-act="${isAdmin ? 'demote_member' : 'promote_admin'}">${isAdmin ? '권한 해제' : '관리자 지정'}</button>
                </div>
              </td>
            `;

            tr.querySelectorAll('button[data-user-act]').forEach((btn) => {
              const act = btn.getAttribute('data-user-act');
              btn.addEventListener('click', () => {
                runUserAction(u.user_id, act, btn.textContent.trim());
              });
            });

            tbody.appendChild(tr);
          });
        }

        renderPagination(paginationEl, total, currentPage, pageSize, (p) => {
          currentPage = p;
          loadUsers();
        });
      } catch {
        tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());
        const errTr = document.createElement('tr');
        errTr.setAttribute('data-admin-dynamic', '1');
        errTr.innerHTML = '<td colspan="6" class="muted">서버 통신 중 오류가 발생했습니다.</td>';
        tbody.appendChild(errTr);
      }
    }

    loadUsers();
  }

  // 3) 관리자 문의 관리 및 답변 (admin-inquiries.html)
  async function initAdminInquiriesPage() {
    const main = document.querySelector('main');
    const tbody = document.querySelector('main table tbody');
    const paginationEl = document.querySelector('main .pagination');
    const selectEl = document.querySelector('main select');
    const badgeEl = document.querySelector('main .spread .status');
    if (!main || !tbody) return;

    let currentPage = 1;
    const pageSize = 10;

    const mapStatusParam = (val) => {
      const t = String(val || '').trim();
      if (t === '답변 대기') return 'pending';
      if (t === '답변 완료') return 'answered';
      return '';
    };

    if (selectEl) {
      selectEl.addEventListener('change', () => {
        currentPage = 1;
        loadInquiries();
      });
    }

    async function loadInquiries() {
      tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());

      const loadingTr = document.createElement('tr');
      loadingTr.setAttribute('data-admin-dynamic', '1');
      loadingTr.innerHTML = '<td colspan="6" class="muted">문의 목록을 불러오는 중입니다...</td>';
      tbody.appendChild(loadingTr);

      const qs = new URLSearchParams({
        page: String(currentPage),
        size: String(pageSize),
      });
      const st = mapStatusParam(selectEl ? selectEl.value : '');
      if (st) qs.set('status', st);

      try {
        const res = await apiJson(`/api/admin/inquiries?${qs.toString()}`, { method: 'GET' });
        tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());

        if (res.status === 401 || res.status === 403) {
          renderAdminAuthNotice(main, res.status, res.data.detail);
          return;
        }
        if (!res.ok) {
          const errTr = document.createElement('tr');
          errTr.setAttribute('data-admin-dynamic', '1');
          errTr.innerHTML = `<td colspan="6" class="muted">${escHtml(res.data.detail || '문의 목록을 불러오지 못했습니다.')}</td>`;
          tbody.appendChild(errTr);
          return;
        }

        const items = Array.isArray(res.data.items) ? res.data.items : [];
        const total = Number(res.data.total || 0);
        const pendingCount =
          res.data.pending_count !== undefined && res.data.pending_count !== null
            ? Number(res.data.pending_count || 0)
            : items.filter(
                (x) => Number(x.inquiry_status_id) === 1 || x.status_name === '답변 대기'
              ).length;
        if (badgeEl) {
          badgeEl.textContent = `답변 대기 ${pendingCount.toLocaleString()}건`;
        }

        if (items.length === 0) {
          const emptyTr = document.createElement('tr');
          emptyTr.setAttribute('data-admin-dynamic', '1');
          emptyTr.innerHTML = '<td colspan="6" class="muted">조회된 문의가 없습니다.</td>';
          tbody.appendChild(emptyTr);
        } else {
          items.forEach((item) => {
            const isDone = Number(item.inquiry_status_id) === 2 || item.status_name === '답변 완료';
            const badgeClass = isDone ? 'status green' : 'status orange';
            const badgeText = item.status_name || (isDone ? '답변 완료' : '답변 대기');
            const sender = item.nickname || item.user_nickname || item.username || `#${item.user_id}`;

            const tr = document.createElement('tr');
            tr.setAttribute('data-admin-dynamic', '1');
            tr.innerHTML = `
              <td>${escHtml(item.inquiry_id || item.id)}</td>
              <td>${escHtml(sender)}</td>
              <td>${escHtml(item.category || '일반 문의')}</td>
              <td>${escHtml(item.title || '(제목 없음)')}</td>
              <td><span class="${badgeClass}">${escHtml(badgeText)}</span></td>
              <td><button class="btn small secondary" type="button" data-ans-toggle="1">${isDone ? '답변 수정' : '답변하기'}</button></td>
            `;

            const ansTr = document.createElement('tr');
            ansTr.setAttribute('data-admin-dynamic', '1');
            ansTr.style.display = 'none';
            ansTr.innerHTML = `
              <td colspan="6" style="padding:16px; background:rgba(255,255,255,0.03);">
                <div class="stack" style="gap:10px">
                  <div><strong>문의 내용</strong><p style="white-space:pre-wrap; margin-top:4px">${escHtml(item.content || '')}</p></div>
                  <label class="field">
                    <span>관리자 답변</span>
                    <textarea rows="3" placeholder="답변 내용을 입력해 주세요." data-ans-input="1">${escHtml(item.answer || '')}</textarea>
                  </label>
                  <div class="row">
                    <button class="btn small" type="button" data-ans-save="1">답변 저장</button>
                    <button class="btn small secondary" type="button" data-ans-cancel="1">닫기</button>
                  </div>
                </div>
              </td>
            `;

            const toggleBtn = tr.querySelector('button[data-ans-toggle]');
            const cancelBtn = ansTr.querySelector('button[data-ans-cancel]');
            const saveBtn = ansTr.querySelector('button[data-ans-save]');
            const textarea = ansTr.querySelector('textarea[data-ans-input]');

            if (toggleBtn) {
              toggleBtn.addEventListener('click', () => {
                ansTr.style.display = ansTr.style.display === 'none' ? '' : 'none';
                if (ansTr.style.display !== 'none' && textarea) textarea.focus();
              });
            }
            if (cancelBtn) {
              cancelBtn.addEventListener('click', () => {
                ansTr.style.display = 'none';
              });
            }
            if (saveBtn) {
              saveBtn.addEventListener('click', async () => {
                const ansText = (textarea ? textarea.value : '').trim();
                if (!ansText) {
                  notify('답변 내용을 입력해 주세요.');
                  return;
                }
                saveBtn.disabled = true;
                try {
                  const saveRes = await apiJson(
                    `/api/admin/inquiries/${encodeURIComponent(String(item.inquiry_id || item.id))}/answer`,
                    {
                      method: 'POST',
                      body: JSON.stringify({ answer: ansText }),
                    }
                  );
                  if (!saveRes.ok) {
                    notify(saveRes.data.detail || '답변 저장에 실패했습니다.');
                    saveBtn.disabled = false;
                    return;
                  }
                  notify('답변이 등록되었습니다.');
                  loadInquiries();
                } catch {
                  notify('서버 통신 중 오류가 발생했습니다.');
                  saveBtn.disabled = false;
                }
              });
            }

            tbody.appendChild(tr);
            tbody.appendChild(ansTr);
          });
        }

        renderPagination(paginationEl, total, currentPage, pageSize, (p) => {
          currentPage = p;
          loadInquiries();
        });
      } catch {
        tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());
        const errTr = document.createElement('tr');
        errTr.setAttribute('data-admin-dynamic', '1');
        errTr.innerHTML = '<td colspan="6" class="muted">서버 통신 중 오류가 발생했습니다.</td>';
        tbody.appendChild(errTr);
      }
    }

    loadInquiries();
  }

  // 4) 관리자 공지사항 등록·목록·삭제 (admin-notices.html)
  async function initAdminNoticesPage() {
    const main = document.querySelector('main');
    const tbody = document.querySelector('main table tbody');
    const paginationEl = document.querySelector('main .pagination');
    const tableWrap = document.querySelector('main .table-wrap');
    if (!main || !tbody) return;
    if (!(await ensureAdminSession(main, true))) return;

    let currentPage = 1;
    const pageSize = 10;
    const targetNoticeId = (new URLSearchParams(location.search).get('id') || '').trim();
    let handledTargetNotice = false;

    if (tableWrap && !main.querySelector('[data-admin-notice-form]')) {
      const sec = document.createElement('section');
      sec.className = 'panel stack';
      sec.setAttribute('data-admin-notice-form', '1');
      sec.innerHTML = `
        <h2>새 공지사항 등록</h2>
        <form class="form" data-backend-owned="1">
          <div class="field">
            <label>공지 제목</label>
            <input type="text" placeholder="공지사항 제목을 입력해 주세요." required />
          </div>
          <div class="field full">
            <label>공지 내용</label>
            <textarea rows="3" placeholder="공지사항 내용을 입력해 주세요." required></textarea>
          </div>
          <div class="row">
            <button class="btn" type="submit">공지 등록</button>
          </div>
        </form>
      `;
      main.insertBefore(sec, tableWrap);

      const nForm = sec.querySelector('form');
      const nTitle = sec.querySelector('input[type="text"]');
      const nContent = sec.querySelector('textarea');
      const nBtn = sec.querySelector('button[type="submit"]');

      nForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const title = (nTitle ? nTitle.value : '').trim();
        const content = (nContent ? nContent.value : '').trim();
        if (!title || !content) {
          notify('공지 제목과 내용을 모두 입력해 주세요.');
          return;
        }
        if (nBtn) nBtn.disabled = true;
        try {
          const res = await apiJson('/api/admin/notices', {
            method: 'POST',
            body: JSON.stringify({ title, content }),
          });
          if (res.status === 401 || res.status === 403) {
            renderAdminAuthNotice(main, res.status, res.data.detail);
            return;
          }
          if (!res.ok) {
            notify(res.data.detail || '공지 등록에 실패했습니다.');
            return;
          }
          if (nTitle) nTitle.value = '';
          if (nContent) nContent.value = '';
          notify('공지사항이 등록되었습니다.');
          currentPage = 1;
          loadAdminNotices();
        } catch {
          notify('서버 통신 중 오류가 발생했습니다.');
        } finally {
          if (nBtn) nBtn.disabled = false;
        }
      });
    }

    async function loadAdminNotices() {
      tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());

      const loadingTr = document.createElement('tr');
      loadingTr.setAttribute('data-admin-dynamic', '1');
      loadingTr.innerHTML = '<td colspan="5" class="muted">공지사항을 불러오는 중입니다...</td>';
      tbody.appendChild(loadingTr);

      try {
        const res = await apiJson(`/api/support/notices?page=${currentPage}&size=${pageSize}`, { method: 'GET' });
        tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());

        if (!res.ok) {
          const errTr = document.createElement('tr');
          errTr.setAttribute('data-admin-dynamic', '1');
          errTr.innerHTML = `<td colspan="5" class="muted">${escHtml(res.data.detail || '공지사항을 불러오지 못했습니다.')}</td>`;
          tbody.appendChild(errTr);
          return;
        }

        const items = Array.isArray(res.data.items) ? res.data.items : [];
        const total = Number(res.data.total || 0);

        if (items.length === 0) {
          const emptyTr = document.createElement('tr');
          emptyTr.setAttribute('data-admin-dynamic', '1');
          emptyTr.innerHTML = '<td colspan="5" class="muted">등록된 공지사항이 없습니다.</td>';
          tbody.appendChild(emptyTr);
        } else {
          items.forEach((notice) => {
            const nid = notice.notice_id || notice.id;
            const tr = document.createElement('tr');
            tr.setAttribute('data-admin-dynamic', '1');
            tr.innerHTML = `
              <td>${escHtml(nid)}</td>
              <td>${escHtml(notice.title || '(제목 없음)')}</td>
              <td>${escHtml(formatDate(notice.created_at))}</td>
              <td>${escHtml(notice.views ?? notice.view_count ?? 0)}</td>
              <td>
                <div class="row">
                  <button class="btn small secondary" type="button" data-notice-view="1">내용 보기</button>
                  <button class="btn small secondary" type="button" data-notice-edit="1">수정</button>
                  <button class="btn small danger" type="button" data-notice-del="1">삭제</button>
                </div>
              </td>
            `;

            const bodyTr = document.createElement('tr');
            bodyTr.setAttribute('data-admin-dynamic', '1');
            bodyTr.style.display = 'none';
            bodyTr.innerHTML = `
              <td colspan="5" style="white-space:pre-wrap; padding:16px; background:rgba(255,255,255,0.03);">
                ${escHtml(notice.content || '')}
              </td>
            `;

            const editTr = document.createElement('tr');
            editTr.setAttribute('data-admin-dynamic', '1');
            editTr.style.display = 'none';
            editTr.innerHTML = `
              <td colspan="5" style="padding:16px; background:rgba(255,255,255,0.03);">
                <div class="stack" style="gap:10px">
                  <label class="field">
                    <span>공지 제목</span>
                    <input type="text" data-notice-edit-title="1" value="${escHtml(notice.title || '')}" />
                  </label>
                  <label class="field">
                    <span>공지 내용</span>
                    <textarea rows="4" data-notice-edit-content="1">${escHtml(notice.content || '')}</textarea>
                  </label>
                  <div class="row">
                    <button class="btn small" type="button" data-notice-edit-save="1">수정 저장</button>
                    <button class="btn small secondary" type="button" data-notice-edit-cancel="1">취소</button>
                  </div>
                </div>
              </td>
            `;

            const viewBtn = tr.querySelector('button[data-notice-view]');
            if (viewBtn) {
              viewBtn.addEventListener('click', () => {
                editTr.style.display = 'none';
                bodyTr.style.display = bodyTr.style.display === 'none' ? '' : 'none';
              });
            }

            const editBtn = tr.querySelector('button[data-notice-edit]');
            const editTitleInput = editTr.querySelector('input[data-notice-edit-title]');
            const editContentInput = editTr.querySelector('textarea[data-notice-edit-content]');
            const editSaveBtn = editTr.querySelector('button[data-notice-edit-save]');
            const editCancelBtn = editTr.querySelector('button[data-notice-edit-cancel]');

            if (editBtn) {
              editBtn.addEventListener('click', () => {
                bodyTr.style.display = 'none';
                editTr.style.display = editTr.style.display === 'none' ? '' : 'none';
                if (editTr.style.display !== 'none' && editTitleInput) editTitleInput.focus();
              });
            }

            if (editCancelBtn) {
              editCancelBtn.addEventListener('click', () => {
                editTr.style.display = 'none';
              });
            }

            if (editSaveBtn) {
              editSaveBtn.addEventListener('click', async () => {
                const newTitle = (editTitleInput ? editTitleInput.value : '').trim();
                const newContent = (editContentInput ? editContentInput.value : '').trim();
                if (!newTitle || !newContent) {
                  notify('공지 제목과 내용을 모두 입력해 주세요.');
                  return;
                }
                editSaveBtn.disabled = true;
                try {
                  const editRes = await apiJson(`/api/admin/notices/${encodeURIComponent(String(nid))}`, {
                    method: 'PUT',
                    body: JSON.stringify({ title: newTitle, content: newContent }),
                  });
                  if (editRes.status === 401 || editRes.status === 403) {
                    renderAdminAuthNotice(main, editRes.status, editRes.data.detail);
                    return;
                  }
                  if (!editRes.ok) {
                    notify(editRes.data.detail || '공지 수정에 실패했습니다.');
                    editSaveBtn.disabled = false;
                    return;
                  }
                  notify('공지사항이 수정되었습니다.');
                  loadAdminNotices();
                } catch {
                  notify('서버 통신 중 오류가 발생했습니다.');
                  editSaveBtn.disabled = false;
                }
              });
            }

            const delBtn = tr.querySelector('button[data-notice-del]');
            if (delBtn) {
              delBtn.addEventListener('click', async () => {
                if (!confirm('이 공지사항을 삭제하시겠습니까?')) return;
                delBtn.disabled = true;
                try {
                  const delRes = await apiJson(`/api/admin/notices/${encodeURIComponent(String(nid))}`, {
                    method: 'DELETE',
                  });
                  if (!delRes.ok) {
                    notify(delRes.data.detail || '공지 삭제에 실패했습니다.');
                    delBtn.disabled = false;
                    return;
                  }
                  notify('공지사항이 삭제되었습니다.');
                  loadAdminNotices();
                } catch {
                  notify('서버 통신 중 오류가 발생했습니다.');
                  delBtn.disabled = false;
                }
              });
            }

            tbody.appendChild(tr);
            tbody.appendChild(bodyTr);
            tbody.appendChild(editTr);
            if (!handledTargetNotice && targetNoticeId && String(nid) === targetNoticeId) {
              bodyTr.style.display = '';
              handledTargetNotice = true;
              setTimeout(() => tr.scrollIntoView({ behavior: 'smooth', block: 'center' }), 50);
            }
          });
        }

        renderPagination(paginationEl, total, currentPage, pageSize, (p) => {
          currentPage = p;
          loadAdminNotices();
        });
      } catch {
        tbody.querySelectorAll('[data-admin-dynamic]').forEach((el) => el.remove());
        const errTr = document.createElement('tr');
        errTr.setAttribute('data-admin-dynamic', '1');
        errTr.innerHTML = '<td colspan="5" class="muted">서버 통신 중 오류가 발생했습니다.</td>';
        tbody.appendChild(errTr);
      }
    }

    loadAdminNotices();
  }

  function readMovieModalFields(form) {
    const inputs = Array.from(form.querySelectorAll('input'));
    return {
      titleEl: inputs[0] || null,
      origEl: inputs[1] || null,
      genresEl: inputs[2] || null,
      yearEl: inputs[3] || null,
      dateEl: inputs[4] || null,
      countriesEl: inputs[5] || null,
      gradeEl: inputs[6] || null,
      posterEl: form.querySelector('input[type="file"]') || inputs[7] || null,
    };
  }

  function showAdminMsg(msg) {
    if (typeof window.toast === 'function') window.toast(msg);
    else alert(msg);
  }

  function readFileAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      if (!file) {
        resolve('');
        return;
      }
      if (!String(file.type || '').startsWith('image/')) {
        reject(new Error('이미지 파일(JPG, PNG, WEBP, GIF)만 업로드할 수 있습니다.'));
        return;
      }
      if (file.size > 5 * 1024 * 1024) {
        reject(new Error('이미지 크기는 5MB 이하여야 합니다.'));
        return;
      }
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ''));
      reader.onerror = () => reject(new Error('파일을 읽지 못했습니다.'));
      reader.readAsDataURL(file);
    });
  }

  async function uploadPosterImage(movieId, file) {
    const dataUrl = await readFileAsDataUrl(file);
    if (!dataUrl) return null;
    const res = await apiJson('/api/images/upload', {
      method: 'POST',
      body: JSON.stringify({
        purpose: 'poster',
        movie_id: Number(movieId),
        filename: file.name || 'poster.jpg',
        data_url: dataUrl,
      }),
    });
    if (!res.ok) {
      throw new Error(res.data?.detail || '포스터 이미지 업로드에 실패했습니다.');
    }
    return res.data?.url || '';
  }

  function attachPosterPreview(fileInput, initialUrl = '') {
    if (!fileInput || !fileInput.parentElement) return () => {};
    let wrap = fileInput.parentElement.querySelector('[data-poster-preview]');
    if (!wrap) {
      wrap = document.createElement('div');
      wrap.setAttribute('data-poster-preview', '1');
      wrap.style.marginTop = '8px';
      fileInput.parentElement.appendChild(wrap);
    }
    const setPreview = (src, label = '') => {
      wrap.innerHTML = '';
      if (!src) return;
      const img = document.createElement('img');
      img.src = src;
      img.alt = label || '포스터 미리보기';
      img.style.maxHeight = '120px';
      img.style.borderRadius = '6px';
      img.style.display = 'block';
      wrap.appendChild(img);
    };
    if (initialUrl) setPreview(initialUrl, '현재 포스터');
    fileInput.addEventListener('change', () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      readFileAsDataUrl(file)
        .then((url) => setPreview(url, '선택한 포스터'))
        .catch((err) => {
          showAdminMsg(err.message || '이미지 파일을 확인해 주세요.');
          fileInput.value = '';
        });
    });
    return setPreview;
  }

  // 4-1) 관리자 영화 DB 관리 (admin-movies.html)
  async function initAdminMoviesPage() {
    const main = document.querySelector('main');
    if (!main) return;
    const ok = await ensureAdminSession(main, true);
    if (!ok) {
      main.setAttribute('data-backend-owned', '1');
    }
  }

  // 5) 영화 추가 팝업 (admin-movie-add.html)
  async function initAdminMovieAddModal() {
    const modal = document.querySelector('.overlay .modal');
    if (!(await ensureAdminSession(modal || document.querySelector('main'), true))) return;
    const form = document.querySelector('.overlay .modal form');
    if (!form) return;
    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const f = readMovieModalFields(form);
    const submitBtn = form.querySelector('button.btn:not(.danger):not(.secondary)');
    attachPosterPreview(f.posterEl);

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const title = (f.titleEl?.value || '').trim();
      if (!title) {
        showAdminMsg('영화 제목(한국)을 입력해 주세요.');
        f.titleEl?.focus();
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = '추가 중...';
      }
      try {
        const res = await fetch('/api/admin/movies', {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({
            title,
            original_title: (f.origEl?.value || '').trim(),
            genres: (f.genresEl?.value || '').trim(),
            year: (f.yearEl?.value || '').trim(),
            release_date: (f.dateEl?.value || '').trim(),
            countries: (f.countriesEl?.value || '').trim(),
            grade: (f.gradeEl?.value || '').trim(),
          }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          showAdminMsg(data.detail || '영화 등록에 실패했습니다.');
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = '추가';
          }
          return;
        }
        const posterFile = f.posterEl?.files && f.posterEl.files[0];
        if (posterFile) {
          try {
            await uploadPosterImage(data.movie_id, posterFile);
          } catch (upErr) {
            showAdminMsg(`영화는 등록되었으나 포스터 업로드에 실패했습니다: ${upErr.message}`);
            location.href = 'admin-movies.html';
            return;
          }
        }
        showAdminMsg(`영화가 등록되었습니다. (번호: ${data.movie_id})`);
        location.href = 'admin-movies.html';
      } catch {
        showAdminMsg('서버 통신 중 오류가 발생했습니다.');
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = '추가';
        }
      }
    });
  }

  // 6) 영화 수정·삭제 팝업 (admin-movie-edit.html)
  async function initAdminMovieEditModal() {
    const modal = document.querySelector('.overlay .modal');
    if (!(await ensureAdminSession(modal || document.querySelector('main'), true))) return;
    const form = document.querySelector('.overlay .modal form');
    if (!form) return;
    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const movieId = (new URLSearchParams(location.search).get('movie_id') || '').trim();
    const f = readMovieModalFields(form);
    const submitBtn = form.querySelector('button.btn:not(.danger):not(.secondary)');
    const delBtn = form.querySelector('button.btn.danger');
    if (delBtn) {
      delBtn.setAttribute('data-backend-owned', '1');
      delBtn.removeAttribute('data-action');
    }

    if (!movieId) {
      showAdminMsg('영화 번호(movie_id)가 없습니다. 목록에서 수정 버튼을 눌러 진입해 주세요.');
      return;
    }

    try {
      const res = await fetch(`/api/admin/movies/${encodeURIComponent(movieId)}`, {
        method: 'GET',
        credentials: 'same-origin',
        headers: { Accept: 'application/json' },
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showAdminMsg(data.detail || '영화 정보를 불러오지 못했습니다.');
        return;
      }
      if (f.titleEl) f.titleEl.value = data.title || '';
      if (f.origEl) f.origEl.value = data.original_title || '';
      if (f.genresEl) f.genresEl.value = Array.isArray(data.genres) ? data.genres.join('/') : '';
      if (f.yearEl) f.yearEl.value = data.year || '';
      if (f.dateEl) f.dateEl.value = data.release_date || '';
      if (f.countriesEl) f.countriesEl.value = Array.isArray(data.countries) ? data.countries.join('/') : '';
      if (f.gradeEl) f.gradeEl.value = (data.grade && data.grade !== 'UNKNOWN') ? data.grade : '';
    } catch {
      showAdminMsg('영화 정보 조회 중 오류가 발생했습니다.');
    }

    const setPosterPreview = attachPosterPreview(f.posterEl);
    apiJson(`/api/catalog/artwork?movie_id=${encodeURIComponent(movieId)}`, { method: 'GET' })
      .then((artRes) => {
        if (artRes.ok && artRes.data && artRes.data.poster_url) {
          setPosterPreview(artRes.data.poster_url, '현재 포스터');
        }
      })
      .catch(() => {});

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const title = (f.titleEl?.value || '').trim();
      if (!title) {
        showAdminMsg('영화 제목(한국)을 입력해 주세요.');
        f.titleEl?.focus();
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = '수정 중...';
      }
      try {
        const res = await fetch(`/api/admin/movies/${encodeURIComponent(movieId)}`, {
          method: 'PUT',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({
            title,
            original_title: (f.origEl?.value || '').trim(),
            genres: (f.genresEl?.value || '').trim(),
            year: (f.yearEl?.value || '').trim(),
            release_date: (f.dateEl?.value || '').trim(),
            countries: (f.countriesEl?.value || '').trim(),
            grade: (f.gradeEl?.value || '').trim(),
          }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          showAdminMsg(data.detail || '영화 수정에 실패했습니다.');
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = '수정';
          }
          return;
        }
        const posterFile = f.posterEl?.files && f.posterEl.files[0];
        if (posterFile) {
          try {
            await uploadPosterImage(movieId, posterFile);
          } catch (upErr) {
            showAdminMsg(`영화 정보는 수정되었으나 포스터 업로드에 실패했습니다: ${upErr.message}`);
            location.href = 'admin-movies.html';
            return;
          }
        }
        showAdminMsg('영화 정보가 수정되었습니다.');
        location.href = 'admin-movies.html';
      } catch {
        showAdminMsg('서버 통신 중 오류가 발생했습니다.');
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = '수정';
        }
      }
    });

    if (delBtn) {
      delBtn.addEventListener('click', async (e) => {
        e.preventDefault();
        e.stopImmediatePropagation();
        if (!confirm(`영화 번호 #${movieId}을(를) 정말 삭제하시겠습니까?\n(삭제 후 복구할 수 없습니다.)`)) {
          return;
        }
        delBtn.disabled = true;
        delBtn.textContent = '삭제 중...';
        try {
          const res = await fetch(`/api/admin/movies/${encodeURIComponent(movieId)}`, {
            method: 'DELETE',
            credentials: 'same-origin',
            headers: { Accept: 'application/json' },
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok) {
            showAdminMsg(data.detail || '영화 삭제에 실패했습니다.');
            delBtn.disabled = false;
            delBtn.textContent = '삭제';
            return;
          }
          showAdminMsg('영화가 삭제되었습니다.');
          location.href = 'admin-movies.html';
        } catch {
          showAdminMsg('서버 통신 중 오류가 발생했습니다.');
          delBtn.disabled = false;
          delBtn.textContent = '삭제';
        }
      });
    }
  }

  // 7) 문의 답변 팝업 (admin-answer.html)
  async function initAdminAnswerModal() {
    const modal = document.querySelector('.overlay .modal');
    if (!(await ensureAdminSession(modal || document.querySelector('main'), true))) return;
    const form = document.querySelector('.overlay .modal form');
    if (!form) return;
    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const params = new URLSearchParams(location.search);
    const inquiryId = (params.get('id') || params.get('inquiry_id') || '').trim();
    const inputs = Array.from(form.querySelectorAll('input'));
    const textareas = Array.from(form.querySelectorAll('textarea'));
    const idEl = inputs[0] || null;
    const categoryEl = inputs[1] || null;
    const senderEl = inputs[2] || null;
    const titleEl = inputs[3] || null;
    const contentEl = textareas[0] || null;
    const answerEl = textareas[1] || null;
    if (contentEl) contentEl.readOnly = true;

    const submitBtn = form.querySelector('button.btn:not(.danger):not(.secondary)');
    const delBtn = form.querySelector('button.btn.danger');
    if (delBtn) {
      delBtn.setAttribute('data-backend-owned', '1');
      delBtn.removeAttribute('data-action');
    }

    if (!inquiryId) {
      showAdminMsg('문의 번호가 없습니다. 문의관리 목록에서 선택해 주세요.');
      location.href = 'admin-inquiries.html';
      return;
    }

    try {
      const res = await apiJson(`/api/admin/inquiries/${encodeURIComponent(inquiryId)}`, { method: 'GET' });
      if (res.status === 401 || res.status === 403) {
        renderAdminAuthNotice(modal || document.querySelector('main'), res.status, res.data.detail);
        return;
      }
      if (!res.ok) {
        showAdminMsg(res.data.detail || '문의 정보를 불러오지 못했습니다.');
        return;
      }
      const d = res.data || {};
      if (idEl) idEl.value = String(d.inquiry_id || d.id || inquiryId);
      if (categoryEl) categoryEl.value = d.category || '일반 문의';
      if (senderEl) senderEl.value = d.nickname || d.username || (d.user_id ? `#${d.user_id}` : '');
      if (titleEl) titleEl.value = d.title || '';
      if (contentEl) contentEl.value = d.content || '';
      if (answerEl) answerEl.value = d.answer || '';
    } catch {
      showAdminMsg('문의 정보 조회 중 오류가 발생했습니다.');
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const answerText = (answerEl?.value || '').trim();
      if (!answerText) {
        showAdminMsg('답변 내용을 입력해 주세요.');
        answerEl?.focus();
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = '전달 중...';
      }
      try {
        const res = await apiJson(`/api/admin/inquiries/${encodeURIComponent(inquiryId)}/answer`, {
          method: 'POST',
          body: JSON.stringify({ answer: answerText }),
        });
        if (!res.ok) {
          showAdminMsg(res.data.detail || '답변 등록에 실패했습니다.');
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = '답변 전달';
          }
          return;
        }
        showAdminMsg('답변이 등록되었습니다.');
        location.href = 'admin-inquiries.html';
      } catch {
        showAdminMsg('서버 통신 중 오류가 발생했습니다.');
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = '답변 전달';
        }
      }
    });

    if (delBtn) {
      delBtn.addEventListener('click', async (e) => {
        e.preventDefault();
        e.stopImmediatePropagation();
        if (!confirm(`문의 #${inquiryId}을(를) 정말 삭제하시겠습니까?`)) return;
        delBtn.disabled = true;
        delBtn.textContent = '삭제 중...';
        try {
          const res = await apiJson(`/api/admin/inquiries/${encodeURIComponent(inquiryId)}`, {
            method: 'DELETE',
          });
          if (!res.ok) {
            showAdminMsg(res.data.detail || '문의 삭제에 실패했습니다.');
            delBtn.disabled = false;
            delBtn.textContent = '문의 삭제';
            return;
          }
          showAdminMsg('문의가 삭제되었습니다.');
          location.href = 'admin-inquiries.html';
        } catch {
          showAdminMsg('서버 통신 중 오류가 발생했습니다.');
          delBtn.disabled = false;
          delBtn.textContent = '문의 삭제';
        }
      });
    }
  }

  // 8) 공지 상세·수정·삭제 팝업 (admin-notice-detail.html)
  async function initAdminNoticeDetailModal() {
    const modal = document.querySelector('.overlay .modal');
    if (!(await ensureAdminSession(modal || document.querySelector('main'), true))) return;
    const form = document.querySelector('.overlay .modal form');
    if (!form) return;
    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const params = new URLSearchParams(location.search);
    const noticeId = (params.get('id') || params.get('notice_id') || '').trim();
    const inputs = Array.from(form.querySelectorAll('input'));
    const idEl = inputs[0] || null;
    const dateEl = inputs[1] || null;
    const titleEl = inputs[2] || null;
    const contentEl = form.querySelector('textarea');
    if (dateEl) dateEl.readOnly = true;

    const submitBtn = form.querySelector('button.btn:not(.danger):not(.secondary)');
    const delBtn = form.querySelector('button.btn.danger');
    if (delBtn) {
      delBtn.setAttribute('data-backend-owned', '1');
      delBtn.removeAttribute('data-action');
    }

    if (!noticeId) {
      showAdminMsg('공지 번호가 없습니다. 공지사항 목록에서 선택해 주세요.');
      location.href = 'admin-notices.html';
      return;
    }

    try {
      const res = await apiJson(`/api/admin/notices/${encodeURIComponent(noticeId)}`, { method: 'GET' });
      if (res.status === 401 || res.status === 403) {
        renderAdminAuthNotice(modal || document.querySelector('main'), res.status, res.data.detail);
        return;
      }
      if (!res.ok) {
        showAdminMsg(res.data.detail || '공지사항을 불러오지 못했습니다.');
        return;
      }
      const d = res.data || {};
      if (idEl) idEl.value = String(d.notice_id || d.id || noticeId);
      if (dateEl) dateEl.value = String(d.created_at || '').slice(0, 10);
      if (titleEl) titleEl.value = d.title || '';
      if (contentEl) contentEl.value = d.content || '';
    } catch {
      showAdminMsg('공지사항 조회 중 오류가 발생했습니다.');
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const newTitle = (titleEl?.value || '').trim();
      const newContent = (contentEl?.value || '').trim();
      if (!newTitle || !newContent) {
        showAdminMsg('공지 제목과 내용을 모두 입력해 주세요.');
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = '수정 중...';
      }
      try {
        const res = await apiJson(`/api/admin/notices/${encodeURIComponent(noticeId)}`, {
          method: 'PUT',
          body: JSON.stringify({ title: newTitle, content: newContent }),
        });
        if (!res.ok) {
          showAdminMsg(res.data.detail || '공지 수정에 실패했습니다.');
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = '수정';
          }
          return;
        }
        showAdminMsg('공지사항이 수정되었습니다.');
        location.href = 'admin-notices.html';
      } catch {
        showAdminMsg('서버 통신 중 오류가 발생했습니다.');
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = '수정';
        }
      }
    });

    if (delBtn) {
      delBtn.addEventListener('click', async (e) => {
        e.preventDefault();
        e.stopImmediatePropagation();
        if (!confirm(`공지사항 #${noticeId}을(를) 정말 삭제하시겠습니까?`)) return;
        delBtn.disabled = true;
        delBtn.textContent = '삭제 중...';
        try {
          const res = await apiJson(`/api/admin/notices/${encodeURIComponent(noticeId)}`, {
            method: 'DELETE',
          });
          if (!res.ok) {
            showAdminMsg(res.data.detail || '공지 삭제에 실패했습니다.');
            delBtn.disabled = false;
            delBtn.textContent = '삭제';
            return;
          }
          showAdminMsg('공지사항이 삭제되었습니다.');
          location.href = 'admin-notices.html';
        } catch {
          showAdminMsg('서버 통신 중 오류가 발생했습니다.');
          delBtn.disabled = false;
          delBtn.textContent = '삭제';
        }
      });
    }
  }

  function start() {
    if (pageName === 'admin') {
      initAdminDashboard();
    } else if (pageName === 'admin-users') {
      initAdminUsersPage();
    } else if (pageName === 'admin-inquiries') {
      initAdminInquiriesPage();
    } else if (pageName === 'admin-notices') {
      initAdminNoticesPage();
    } else if (pageName === 'admin-movies') {
      initAdminMoviesPage();
    } else if (pageName === 'admin-movie-add') {
      initAdminMovieAddModal();
    } else if (pageName === 'admin-movie-edit') {
      initAdminMovieEditModal();
    } else if (pageName === 'admin-answer') {
      initAdminAnswerModal();
    } else if (pageName === 'admin-notice-detail') {
      initAdminNoticeDetailModal();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();