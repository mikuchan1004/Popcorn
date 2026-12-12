/**
 * 고객센터 전용 프런트엔드 연동 스크립트 (STEP 14-06)
 * - 대상: notices.html, faq.html (이후 inquiry, suggestion, inquiry-list 확장)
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

if (!['notices', 'faq', 'inquiry', 'suggestion', 'inquiry-list'].includes(pageName)) {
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

  // 1) 공지사항 목록 (notices.html)
  async function initNoticesPage() {
    const tbody = document.querySelector('main table tbody');
    const paginationEl = document.querySelector('main .pagination');
    if (!tbody) return;

    let currentPage = 1;
    const pageSize = 10;

    function renderPagination(total, page, size) {
      if (!paginationEl) return;
      paginationEl.querySelectorAll('[data-support-dynamic]').forEach((el) => el.remove());

      const totalPages = Math.max(1, Math.ceil(total / size));
      const startPage = Math.max(1, page - 2);
      const endPage = Math.min(totalPages, startPage + 4);

      const addBtn = (label, targetPage, isActive = false, disabled = false) => {
        const a = document.createElement('a');
        a.href = '#';
        a.textContent = label;
        a.setAttribute('data-support-dynamic', '1');
        if (isActive) a.className = 'active';
        if (disabled) {
          a.style.opacity = '0.4';
          a.style.pointerEvents = 'none';
        } else {
          a.addEventListener('click', (e) => {
            e.preventDefault();
            currentPage = targetPage;
            loadNotices();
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

    async function loadNotices() {
      tbody.querySelectorAll('[data-support-dynamic]').forEach((el) => el.remove());

      const loadingTr = document.createElement('tr');
      loadingTr.setAttribute('data-support-dynamic', '1');
      loadingTr.innerHTML = '<td colspan="4" class="muted">공지사항을 불러오는 중입니다...</td>';
      tbody.appendChild(loadingTr);

      try {
        const res = await apiJson(`/api/support/notices?page=${currentPage}&size=${pageSize}`, { method: 'GET' });
        tbody.querySelectorAll('[data-support-dynamic]').forEach((el) => el.remove());

        if (!res.ok) {
          const errTr = document.createElement('tr');
          errTr.setAttribute('data-support-dynamic', '1');
          errTr.innerHTML = `<td colspan="4" class="muted">${escHtml(res.data.detail || '공지사항을 불러오지 못했습니다.')}</td>`;
          tbody.appendChild(errTr);
          return;
        }

        const items = Array.isArray(res.data.items) ? res.data.items : [];
        const total = Number(res.data.total || 0);

        if (items.length === 0) {
          const emptyTr = document.createElement('tr');
          emptyTr.setAttribute('data-support-dynamic', '1');
          emptyTr.innerHTML = '<td colspan="4" class="muted">등록된 공지사항이 없습니다.</td>';
          tbody.appendChild(emptyTr);
        } else {
          items.forEach((notice) => {
            const tr = document.createElement('tr');
            tr.setAttribute('data-support-dynamic', '1');
            tr.innerHTML = `
              <td>${escHtml(notice.notice_id || notice.id)}</td>
              <td><a href="#" data-notice-toggle="1">${escHtml(notice.title || '(제목 없음)')}</a></td>
              <td>${escHtml(notice.author || '관리자')}</td>
              <td>${escHtml(formatDate(notice.created_at))}</td>
            `;

            const detailTr = document.createElement('tr');
            detailTr.setAttribute('data-support-dynamic', '1');
            detailTr.style.display = 'none';
            detailTr.innerHTML = `
              <td colspan="4" style="white-space:pre-wrap; padding:16px; background:rgba(255,255,255,0.03);">
                ${escHtml(notice.content || '내용이 없습니다.')}
              </td>
            `;

            const link = tr.querySelector('a[data-notice-toggle]');
            if (link) {
              link.addEventListener('click', (e) => {
                e.preventDefault();
                detailTr.style.display = detailTr.style.display === 'none' ? '' : 'none';
              });
            }

            tbody.appendChild(tr);
            tbody.appendChild(detailTr);
          });
        }

        renderPagination(total, currentPage, pageSize);
      } catch {
        tbody.querySelectorAll('[data-support-dynamic]').forEach((el) => el.remove());
        const errTr = document.createElement('tr');
        errTr.setAttribute('data-support-dynamic', '1');
        errTr.innerHTML = '<td colspan="4" class="muted">서버 통신 중 오류가 발생했습니다.</td>';
        tbody.appendChild(errTr);
      }
    }

    loadNotices();
  }

  // 2) 자주 묻는 질문 (faq.html)
  async function initFaqPage() {
    const panel = document.querySelector('main section.panel.stack');
    if (!panel) return;

    try {
      const res = await apiJson('/api/support/faq', { method: 'GET' });
      if (!res.ok) return;

      const items = Array.isArray(res.data.items) ? res.data.items : [];
      if (items.length === 0) return;

      panel.innerHTML = '';
      items.forEach((item) => {
        const details = document.createElement('details');
        const categoryPrefix = item.category ? `[${item.category}] ` : '';
        details.innerHTML = `
          <summary>${escHtml(categoryPrefix + (item.question || ''))}</summary>
          <p class="muted" style="margin-top:10px">${escHtml(item.answer || '')}</p>
        `;
        panel.appendChild(details);
      });
    } catch {
      // 통신 실패 시 기존 정적 FAQ 유지
    }
  }

 function showSupportNotice(form, msg, withLoginBtn = false) {
    let box = form.querySelector('[data-support-status]');
    if (!box) {
      box = document.createElement('div');
      box.className = 'muted';
      box.setAttribute('data-support-status', '1');
      box.setAttribute('role', 'status');
      const rows = form.querySelectorAll('.row');
      const btnRow = rows[rows.length - 1];
      if (btnRow) {
        form.insertBefore(box, btnRow);
      } else {
        form.appendChild(box);
      }
    }
    box.innerHTML = withLoginBtn
      ? `<p>${escHtml(msg)}</p><div class="row" style="margin-top:8px"><a class="btn small" href="login.html">로그인하러 가기</a></div>`
      : escHtml(msg);
  }

  // 3) 1:1 문의 작성 (inquiry.html) & 건의사항 보내기 (suggestion.html)
  async function initInquiryForm() {
    const form = document.querySelector('main section.panel form.form');
    if (!form) return;

    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const selectEl = form.querySelector('select');
    const titleInput = form.querySelector('input[type="text"]');
    const contentInput = form.querySelector('textarea');
    const submitBtn = form.querySelector('button.btn');

    if (pageName === 'suggestion' && selectEl) {
      for (const opt of selectEl.options) {
        if (opt.textContent.trim() === '건의') {
          selectEl.value = opt.value;
          break;
        }
      }
    }

    const meRes = await apiJson('/api/mypage/profile', { method: 'GET' });
    if (meRes.status === 401) {
      if (selectEl) selectEl.disabled = true;
      if (titleInput) titleInput.disabled = true;
      if (contentInput) contentInput.disabled = true;
      if (submitBtn) submitBtn.disabled = true;
      showSupportNotice(form, '문의·건의를 등록하려면 먼저 로그인해 주세요.', true);
      return;
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const rawCategory = selectEl ? selectEl.value.trim() : '';
      const category = !rawCategory || rawCategory === '문의 유형 선택'
        ? (pageName === 'suggestion' ? '건의' : '일반 문의')
        : rawCategory;
      const title = (titleInput ? titleInput.value : '').trim();
      const content = (contentInput ? contentInput.value : '').trim();

      if (!title) {
        showSupportNotice(form, '제목을 입력해 주세요.');
        if (titleInput) titleInput.focus();
        return;
      }
      if (!content) {
        showSupportNotice(form, '내용을 입력해 주세요.');
        if (contentInput) contentInput.focus();
        return;
      }

      if (submitBtn) submitBtn.disabled = true;
      showSupportNotice(form, '문의 내용을 등록하는 중입니다...');

      try {
        const res = await apiJson('/api/support/inquiries', {
          method: 'POST',
          body: JSON.stringify({ category, title, content }),
        });
        if (res.status === 401) {
          showSupportNotice(form, '로그인 세션이 만료되었습니다. 다시 로그인해 주세요.', true);
          return;
        }
        if (!res.ok) {
          showSupportNotice(form, res.data.detail || '문의 등록에 실패했습니다.');
          return;
        }
        notify('문의가 성공적으로 접수되었습니다.');
        location.href = 'inquiry-list.html';
      } catch {
        showSupportNotice(form, '서버 통신 중 오류가 발생했습니다.');
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }

  // 4) 내 문의 내역 (inquiry-list.html)
  async function initInquiryListPage() {
    const main = document.querySelector('main');
    const tbody = document.querySelector('main table tbody');
    const paginationEl = document.querySelector('main .pagination');
    const subtitleEl = document.querySelector('main p.muted[data-review-text]');
    if (!main || !tbody) return;

    tbody.querySelectorAll('[data-support-dynamic]').forEach((el) => el.remove());
    if (paginationEl) {
      paginationEl.querySelectorAll('[data-support-dynamic]').forEach((el) => el.remove());
    }

    const res = await apiJson('/api/support/inquiries', { method: 'GET' });
    if (res.status === 401) {
      if (subtitleEl) subtitleEl.textContent = '로그인 후 본인의 문의 내역과 답변을 확인할 수 있습니다.';
      const tr = document.createElement('tr');
      tr.setAttribute('data-support-dynamic', '1');
      tr.innerHTML = `
        <td colspan="3">
          <div class="stack" style="padding:12px 0">
            <p class="muted">문의 내역을 확인하려면 먼저 로그인해 주세요.</p>
            <div class="row"><a class="btn small" href="login.html">로그인하러 가기</a></div>
          </div>
        </td>
      `;
      tbody.appendChild(tr);
      return;
    }

    if (!res.ok) {
      const errTr = document.createElement('tr');
      errTr.setAttribute('data-support-dynamic', '1');
      errTr.innerHTML = `<td colspan="3" class="muted">${escHtml(res.data.detail || '문의 내역을 불러오지 못했습니다.')}</td>`;
      tbody.appendChild(errTr);
      return;
    }

    const items = Array.isArray(res.data.items) ? res.data.items : [];
    if (subtitleEl) {
      subtitleEl.textContent = `총 ${items.length}건의 문의 내역이 있습니다. 제목을 누르면 상세 내용과 답변을 확인할 수 있습니다.`;
    }

    if (items.length === 0) {
      const emptyTr = document.createElement('tr');
      emptyTr.setAttribute('data-support-dynamic', '1');
      emptyTr.innerHTML = '<td colspan="3" class="muted">등록된 문의 내역이 없습니다.</td>';
      tbody.appendChild(emptyTr);
      return;
    }

    items.forEach((item) => {
      const isDone = Number(item.inquiry_status_id) === 2 || item.status_name === '답변 완료';
      const badgeClass = isDone ? 'status green' : 'status orange';
      const badgeText = item.status_name || (isDone ? '답변 완료' : '답변 대기');
      const categoryTag = item.category ? `[${item.category}] ` : '';

      const tr = document.createElement('tr');
      tr.setAttribute('data-support-dynamic', '1');
      tr.innerHTML = `
        <td><a href="#" data-inquiry-toggle="1">${escHtml(categoryTag + (item.title || '(제목 없음)'))}</a></td>
        <td>${escHtml(formatDate(item.created_at))}</td>
        <td><span class="${badgeClass}">${escHtml(badgeText)}</span></td>
      `;

      const detailTr = document.createElement('tr');
      detailTr.setAttribute('data-support-dynamic', '1');
      detailTr.style.display = 'none';
      const answerHtml = item.answer
        ? `<hr style="margin:12px 0; opacity:0.2"><strong>관리자 답변</strong><p style="white-space:pre-wrap; margin-top:6px">${escHtml(item.answer)}</p>`
        : '<hr style="margin:12px 0; opacity:0.2"><p class="muted">아직 등록된 답변이 없습니다.</p>';
      detailTr.innerHTML = `
        <td colspan="3" style="padding:16px; background:rgba(255,255,255,0.03);">
          <strong>문의 내용</strong>
          <p style="white-space:pre-wrap; margin-top:6px">${escHtml(item.content || '')}</p>
          ${answerHtml}
        </td>
      `;

      const link = tr.querySelector('a[data-inquiry-toggle]');
      if (link) {
        link.addEventListener('click', (e) => {
          e.preventDefault();
          detailTr.style.display = detailTr.style.display === 'none' ? '' : 'none';
        });
      }

      tbody.appendChild(tr);
      tbody.appendChild(detailTr);
    });
  }

  function start() {
    if (pageName === 'notices') {
      initNoticesPage();
    } else if (pageName === 'faq') {
      initFaqPage();
    } else if (pageName === 'inquiry' || pageName === 'suggestion') {
      initInquiryForm();
    } else if (pageName === 'inquiry-list') {
      initInquiryListPage();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();