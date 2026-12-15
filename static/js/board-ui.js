/**
 * 자유게시판 전용 프런트엔드 연동 스크립트 (STEP 14-05)
 * - 대상: board.html, post-detail.html, post-own.html (이후 post-new, post-edit 확장)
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

 if (!['board', 'post-detail', 'post-own', 'post-new', 'post-edit'].includes(pageName)) {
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

  // 1) 자유게시판 목록 (board.html)
  async function initBoardList() {
    const tbody = document.querySelector('main table tbody');
    const paginationEl = document.querySelector('main .pagination');
    const searchForm = document.querySelector('main form.row');
    if (!tbody) return;

    const params = new URLSearchParams(location.search);
    let currentPage = Math.max(1, parseInt(params.get('page') || '1', 10) || 1);
    let currentQuery = (params.get('q') || '').trim();
    let currentField = (params.get('field') || '').trim().toLowerCase() === 'author' ? 'author' : 'title';
    const pageSize = 10;

    let searchInput = null;
    let searchSelect = null;
    if (searchForm) {
      searchForm.setAttribute('data-backend-owned', '1');
      searchForm.removeAttribute('data-form');
      searchInput = searchForm.querySelector('input');
      searchSelect = searchForm.querySelector('select');
      if (searchInput) searchInput.value = currentQuery;
      if (searchSelect) {
        searchSelect.value = currentField === 'author' ? '작성자' : '제목';
      }

      searchForm.addEventListener('submit', (e) => {
        e.preventDefault();
        e.stopImmediatePropagation();
        currentQuery = (searchInput ? searchInput.value : '').trim();
        currentField = (searchSelect && searchSelect.value === '작성자') ? 'author' : 'title';
        currentPage = 1;
        loadPosts();
      });
    }

    function renderPagination(total, page, size) {
      if (!paginationEl) return;
      paginationEl.querySelectorAll('[data-board-dynamic]').forEach((el) => el.remove());

      const totalPages = Math.max(1, Math.ceil(total / size));
      const startPage = Math.max(1, page - 2);
      const endPage = Math.min(totalPages, startPage + 4);

      const addBtn = (label, targetPage, isActive = false, disabled = false) => {
        const a = document.createElement('a');
        a.href = '#';
        a.textContent = label;
        a.setAttribute('data-board-dynamic', '1');
        if (isActive) a.className = 'active';
        if (disabled) {
          a.style.opacity = '0.4';
          a.style.pointerEvents = 'none';
        } else {
          a.addEventListener('click', (e) => {
            e.preventDefault();
            currentPage = targetPage;
            loadPosts();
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

    async function loadPosts() {
      tbody.querySelectorAll('[data-board-dynamic]').forEach((el) => el.remove());

      const loadingTr = document.createElement('tr');
      loadingTr.setAttribute('data-board-dynamic', '1');
      loadingTr.innerHTML = '<td colspan="5" class="muted">게시글을 불러오는 중입니다...</td>';
      tbody.appendChild(loadingTr);

      const qs = new URLSearchParams({
        page: String(currentPage),
        size: String(pageSize),
      });
      if (currentQuery) {
        qs.set('q', currentQuery);
        qs.set('field', currentField);
      }

      try {
        const res = await apiJson(`/api/board/posts?${qs.toString()}`, { method: 'GET' });
        tbody.querySelectorAll('[data-board-dynamic]').forEach((el) => el.remove());

        if (!res.ok) {
          const errTr = document.createElement('tr');
          errTr.setAttribute('data-board-dynamic', '1');
          errTr.innerHTML = `<td colspan="5" class="muted">${escHtml(res.data.detail || '게시글을 불러오지 못했습니다.')}</td>`;
          tbody.appendChild(errTr);
          return;
        }

        const items = Array.isArray(res.data.items) ? res.data.items : [];
        const total = Number(res.data.total || 0);

        if (items.length === 0) {
          const emptyTr = document.createElement('tr');
          emptyTr.setAttribute('data-board-dynamic', '1');
          emptyTr.innerHTML = `<td colspan="5" class="muted">${
            currentQuery ? '검색 조건에 맞는 게시글이 없습니다.' : '등록된 게시글이 없습니다. 첫 글을 작성해 보세요!'
          }</td>`;
          tbody.appendChild(emptyTr);
        } else {
          items.forEach((post) => {
            const pid = encodeURIComponent(String(post.post_id || post.id || ''));
            const tr = document.createElement('tr');
            tr.setAttribute('data-board-dynamic', '1');
            tr.innerHTML = `
              <td>${escHtml(post.post_id || post.id)}</td>
              <td><a href="post-detail.html?id=${pid}">${escHtml(post.title || '(제목 없음)')}</a></td>
              <td>${escHtml(post.author || '익명')}</td>
              <td>${escHtml(formatDate(post.created_at))}</td>
              <td>${escHtml(post.views ?? post.view_count ?? 0)}</td>
            `;
            tbody.appendChild(tr);
          });
        }

        renderPagination(total, currentPage, pageSize);
      } catch {
        tbody.querySelectorAll('[data-board-dynamic]').forEach((el) => el.remove());
        const errTr = document.createElement('tr');
        errTr.setAttribute('data-board-dynamic', '1');
        errTr.innerHTML = '<td colspan="5" class="muted">서버 통신 중 오류가 발생했습니다.</td>';
        tbody.appendChild(errTr);
      }
    }

    loadPosts();
  }

  // 2) 게시글 상세 (post-detail.html / post-own.html)
  async function initPostDetail() {
    const form = document.querySelector('main section.panel form.form');
    if (!form) return;

    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const titleInput = form.querySelector('input[type="text"]');
    const metaEl = form.querySelector('.row.muted');
    const contentEl = form.querySelector('.panel');
    const btnRows = form.querySelectorAll('.row');
    const actionRow = btnRows[btnRows.length - 1];

    // 기존 검토용 정적 수정/삭제 버튼이 있다면 숨겨 충돌 방지
    if (actionRow) {
      actionRow.querySelectorAll('[data-action="demo"], a[data-nav="post-edit"]').forEach((el) => {
        el.style.display = 'none';
      });
    }

    const params = new URLSearchParams(location.search);
    const postId = parseInt(params.get('id') || '0', 10);
    if (!postId || postId < 1) {
      if (titleInput) titleInput.value = '잘못된 접근입니다.';
      if (metaEl) metaEl.textContent = '게시글 번호가 지정되지 않았습니다.';
      if (contentEl) contentEl.textContent = '자유게시판 목록에서 게시글을 선택해 주세요.';
      return;
    }

    const [postRes, meRes] = await Promise.all([
      apiJson(`/api/board/posts/${postId}`, { method: 'GET' }),
      apiJson('/api/mypage/profile', { method: 'GET' }),
    ]);

    if (!postRes.ok) {
      if (titleInput) titleInput.value = '게시글을 불러올 수 없습니다.';
      if (metaEl) metaEl.textContent = '';
      if (contentEl) contentEl.textContent = postRes.data.detail || '존재하지 않거나 삭제된 게시글입니다.';
      return;
    }

    const post = postRes.data || {};
    if (titleInput) titleInput.value = post.title || '';
    if (metaEl) {
      metaEl.textContent = `글 번호 ${post.post_id} · 작성자 ${post.author || '익명'} · ${formatDate(post.created_at)} · 조회수 ${post.views ?? post.view_count ?? 0}`;
    }
    if (contentEl) {
      contentEl.style.whiteSpace = 'pre-wrap';
      contentEl.textContent = post.content || '';
      const imgPath = String(post.image_path || '').trim();
      if (imgPath.startsWith('/assets/uploads/') && !imgPath.includes('..')) {
        const imgWrap = document.createElement('div');
        imgWrap.style.marginTop = '16px';
        const img = document.createElement('img');
        img.src = imgPath;
        img.alt = '게시글 첨부 이미지';
        img.style.maxWidth = '100%';
        img.style.maxHeight = '480px';
        img.style.borderRadius = '8px';
        img.style.display = 'block';
        imgWrap.appendChild(img);
        contentEl.appendChild(imgWrap);
      }
    }

    // 작성자 본인일 때만 수정·삭제 버튼 표시
    const me = meRes.ok ? meRes.data : null;
    const isOwner = me && Number(me.user_id) === Number(post.user_id);
    if (isOwner && actionRow) {
      const editLink = document.createElement('a');
      editLink.className = 'btn';
      editLink.href = `post-edit.html?id=${encodeURIComponent(String(post.post_id))}`;
      editLink.textContent = '수정';
      editLink.setAttribute('data-board-dynamic', '1');

      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'btn danger';
      delBtn.textContent = '삭제';
      delBtn.setAttribute('data-board-dynamic', '1');
      delBtn.addEventListener('click', async () => {
        if (!confirm('이 게시글을 삭제하시겠습니까?')) return;
        delBtn.disabled = true;
        try {
          const delRes = await apiJson(`/api/board/posts/${post.post_id}`, { method: 'DELETE' });
          if (!delRes.ok) {
            notify(delRes.data.detail || '게시글 삭제에 실패했습니다.');
            delBtn.disabled = false;
            return;
          }
          notify('게시글이 삭제되었습니다.');
          location.href = 'board.html';
        } catch {
          notify('서버 통신 중 오류가 발생했습니다.');
          delBtn.disabled = false;
        }
      });

      actionRow.prepend(editLink);
      actionRow.prepend(delBtn);
    }
  }

  function showFormNotice(form, msg, withLoginBtn = false) {
    let box = form.querySelector('[data-board-status]');
    if (!box) {
      box = document.createElement('div');
      box.className = 'muted';
      box.setAttribute('data-board-status', '1');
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

  function readImageAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      if (!file) {
        resolve('');
        return;
      }
      if (!String(file.type || '').startsWith('image/')) {
        reject(new Error('이미지 파일(JPG, PNG, WEBP, GIF)만 첨부할 수 있습니다.'));
        return;
      }
      if (file.size > 5 * 1024 * 1024) {
        reject(new Error('첨부 이미지 크기는 5MB 이하여야 합니다.'));
        return;
      }
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ''));
      reader.onerror = () => reject(new Error('이미지 파일을 읽지 못했습니다.'));
      reader.readAsDataURL(file);
    });
  }

  async function uploadBoardImage(file) {
    const dataUrl = await readImageAsDataUrl(file);
    if (!dataUrl) return '';
    const res = await apiJson('/api/images/upload', {
      method: 'POST',
      body: JSON.stringify({
        purpose: 'post',
        filename: file.name || 'attachment.jpg',
        data_url: dataUrl,
      }),
    });
    if (!res.ok) {
      throw new Error(res.data?.detail || '이미지 업로드에 실패했습니다.');
    }
    return res.data?.url || '';
  }

  function attachBoardImagePreview(fileInput, initialUrl = '') {
    if (!fileInput || !fileInput.parentElement) return () => {};
    let wrap = fileInput.parentElement.querySelector('[data-board-preview]');
    if (!wrap) {
      wrap = document.createElement('div');
      wrap.setAttribute('data-board-preview', '1');
      wrap.style.marginTop = '8px';
      fileInput.parentElement.appendChild(wrap);
    }
    const setPreview = (src) => {
      wrap.innerHTML = '';
      if (!src) return;
      const img = document.createElement('img');
      img.src = src;
      img.alt = '첨부 이미지 미리보기';
      img.style.maxHeight = '160px';
      img.style.borderRadius = '6px';
      img.style.display = 'block';
      wrap.appendChild(img);
    };
    if (initialUrl && initialUrl.startsWith('/assets/uploads/') && !initialUrl.includes('..')) {
      setPreview(initialUrl);
    }
    fileInput.addEventListener('change', () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      readImageAsDataUrl(file)
        .then((url) => setPreview(url))
        .catch((err) => {
          notify(err.message || '이미지 파일을 확인해 주세요.');
          fileInput.value = '';
        });
    });
    return setPreview;
  }

  // 3) 게시글 작성 (post-new.html)
  async function initPostNew() {
    const form = document.querySelector('main section.panel form.form');
    if (!form) return;

    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const titleInput = form.querySelector('input[type="text"]');
    const contentInput = form.querySelector('textarea');
    const fileInput = form.querySelector('input[type="file"]');
    const submitBtn = form.querySelector('button.btn');
    attachBoardImagePreview(fileInput);

    const meRes = await apiJson('/api/mypage/profile', { method: 'GET' });
    if (meRes.status === 401) {
      if (titleInput) titleInput.disabled = true;
      if (contentInput) contentInput.disabled = true;
      if (fileInput) fileInput.disabled = true;
      if (submitBtn) submitBtn.disabled = true;
      showFormNotice(form, '게시글을 작성하려면 먼저 로그인해 주세요.', true);
      return;
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const title = (titleInput ? titleInput.value : '').trim();
      const content = (contentInput ? contentInput.value : '').trim();

      if (!title) {
        showFormNotice(form, '제목을 입력해 주세요.');
        if (titleInput) titleInput.focus();
        return;
      }
      if (!content) {
        showFormNotice(form, '내용을 입력해 주세요.');
        if (contentInput) contentInput.focus();
        return;
      }

      if (submitBtn) submitBtn.disabled = true;
      showFormNotice(form, '게시글을 등록하는 중입니다...');

      try {
        let imagePath = null;
        const selectedFile = fileInput && fileInput.files ? fileInput.files[0] : null;
        if (selectedFile) {
          showFormNotice(form, '첨부 이미지를 업로드하는 중입니다...');
          imagePath = await uploadBoardImage(selectedFile);
        }
        const res = await apiJson('/api/board/posts', {
          method: 'POST',
          body: JSON.stringify({ title, content, image_path: imagePath }),
        });
        if (res.status === 401) {
          showFormNotice(form, '로그인 세션이 만료되었습니다. 다시 로그인해 주세요.', true);
          return;
        }
        if (!res.ok) {
          showFormNotice(form, res.data.detail || '게시글 등록에 실패했습니다.');
          return;
        }
        notify('게시글이 등록되었습니다.');
        const createdId = res.data.post_id || res.data.id;
        location.href = createdId
          ? `post-detail.html?id=${encodeURIComponent(String(createdId))}`
          : 'board.html';
      } catch (err) {
        showFormNotice(form, (err && err.message) || '서버 통신 중 오류가 발생했습니다.');
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }

  // 4) 게시글 수정 (post-edit.html)
  async function initPostEdit() {
    const form = document.querySelector('main section.panel form.form');
    if (!form) return;

    form.setAttribute('data-backend-owned', '1');
    form.removeAttribute('data-form');

    const titleInput = form.querySelector('input[type="text"]');
    const contentInput = form.querySelector('textarea');
    const fileInput = form.querySelector('input[type="file"]');
    const submitBtn = form.querySelector('button.btn');
    const cancelLink = form.querySelector('a[data-nav="board"]');

    const params = new URLSearchParams(location.search);
    const postId = parseInt(params.get('id') || '0', 10);
    if (!postId || postId < 1) {
      if (submitBtn) submitBtn.disabled = true;
      showFormNotice(form, '수정할 게시글 번호가 지정되지 않았습니다.');
      return;
    }

    if (cancelLink) {
      cancelLink.href = `post-detail.html?id=${encodeURIComponent(String(postId))}`;
    }

    const [postRes, meRes] = await Promise.all([
      apiJson(`/api/board/posts/${postId}`, { method: 'GET' }),
      apiJson('/api/mypage/profile', { method: 'GET' }),
    ]);

    if (meRes.status === 401) {
      if (titleInput) titleInput.disabled = true;
      if (contentInput) contentInput.disabled = true;
      if (submitBtn) submitBtn.disabled = true;
      showFormNotice(form, '게시글을 수정하려면 먼저 로그인해 주세요.', true);
      return;
    }
    if (!postRes.ok) {
      if (submitBtn) submitBtn.disabled = true;
      showFormNotice(form, postRes.data.detail || '게시글을 불러올 수 없습니다.');
      return;
    }

    const post = postRes.data || {};
    const me = meRes.ok ? meRes.data : null;
    if (!me || Number(me.user_id) !== Number(post.user_id)) {
      if (titleInput) titleInput.disabled = true;
      if (contentInput) contentInput.disabled = true;
      if (submitBtn) submitBtn.disabled = true;
      showFormNotice(form, '본인이 작성한 게시글만 수정할 수 있습니다.');
      return;
    }

    if (titleInput) titleInput.value = post.title || '';
    if (contentInput) contentInput.value = post.content || '';
    const existingImagePath = String(post.image_path || '').trim() || null;
    attachBoardImagePreview(fileInput, existingImagePath || '');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();

      const title = (titleInput ? titleInput.value : '').trim();
      const content = (contentInput ? contentInput.value : '').trim();

      if (!title) {
        showFormNotice(form, '제목을 입력해 주세요.');
        if (titleInput) titleInput.focus();
        return;
      }
      if (!content) {
        showFormNotice(form, '내용을 입력해 주세요.');
        if (contentInput) contentInput.focus();
        return;
      }

      if (submitBtn) submitBtn.disabled = true;
      showFormNotice(form, '게시글을 수정하는 중입니다...');

      try {
        let imagePath = existingImagePath;
        const selectedFile = fileInput && fileInput.files ? fileInput.files[0] : null;
        if (selectedFile) {
          showFormNotice(form, '첨부 이미지를 업로드하는 중입니다...');
          imagePath = await uploadBoardImage(selectedFile);
        }
        const res = await apiJson(`/api/board/posts/${postId}`, {
          method: 'PUT',
          body: JSON.stringify({ title, content, image_path: imagePath }),
        });
        if (!res.ok) {
          showFormNotice(form, res.data.detail || '게시글 수정에 실패했습니다.');
          return;
        }
        notify('게시글이 수정되었습니다.');
        location.href = `post-detail.html?id=${encodeURIComponent(String(postId))}`;
      } catch (err) {
        showFormNotice(form, (err && err.message) || '서버 통신 중 오류가 발생했습니다.');
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }

  function start() {
    if (pageName === 'board') {
      initBoardList();
    } else if (pageName === 'post-detail' || pageName === 'post-own') {
      initPostDetail();
    } else if (pageName === 'post-new') {
      initPostNew();
    } else if (pageName === 'post-edit') {
      initPostEdit();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();