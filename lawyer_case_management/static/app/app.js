(function () {
  'use strict';

  const TOKEN = document.querySelector('meta[name="csrf-token"]').content;
  const API = '/law/api';
  const view = document.getElementById('view');
  const title = document.getElementById('title');

  const LABEL = {
    state: { draft: 'مسودة', open: 'مفتوحة', pending: 'بانتظار الحكم', won: 'مكسوبة', lost: 'خاسرة', closed: 'مغلقة' },
    hearing: { scheduled: 'مجدولة', done: 'تمت', postponed: 'مؤجلة', cancelled: 'ملغاة' },
    task: { todo: 'للتنفيذ', in_progress: 'جارية', done: 'منتهية' },
  };

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString('ar-EG') : '—');
  const fmtDateTime = (iso) => (iso ? new Date(iso).toLocaleString('ar-EG', { dateStyle: 'medium', timeStyle: 'short' }) : '—');
  const money = (v, cur) => `${Number(v || 0).toLocaleString('ar-EG')} ${esc(cur || '')}`;

  async function api(path, options = {}) {
    const res = await fetch(API + path, { credentials: 'same-origin', ...options });
    if (res.redirected || res.url.includes('/web/login') || res.status === 401) throw new Error('LOGIN');
    if (res.status === 403) throw new Error('FORBIDDEN');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return res.json();
  }

  function showLogin() {
    const back = encodeURIComponent('/law/app');
    view.innerHTML = `<div class="msg">لازم تسجل دخول الأول. <a href="/web/login?redirect=${back}">تسجيل الدخول</a></div>`;
  }

  function showError(err) {
    if (err.message === 'LOGIN') return showLogin();
    if (err.message === 'FORBIDDEN') {
      view.innerHTML = '<div class="msg">ليس لديك صلاحية لعرض هذه البيانات.</div>';
      return;
    }
    view.innerHTML = '<div class="msg">حصل خطأ في الاتصال. حاول تاني.</div>';
  }

  function setActiveTab(name) {
    document.querySelectorAll('.tabbar a').forEach((a) => a.classList.toggle('active', a.dataset.tab === name));
  }

  // ---------- Screens ----------
  async function renderHome() {
    title.textContent = 'الرئيسية';
    const s = await api('/summary');
    view.innerHTML = `
      <div class="stat-grid">
        <div class="stat"><b>${s.open_cases}</b><span>قضايا مفتوحة</span></div>
        <div class="stat"><b>${s.hearings_week}</b><span>جلسات خلال 7 أيام</span></div>
        <div class="stat warn"><b>${s.overdue_tasks}</b><span>مهام متأخرة</span></div>
        <div class="stat"><b>${s.open_tasks}</b><span>مهام مفتوحة</span></div>
      </div>
      <h2 class="section-title">أقرب الجلسات</h2>
      <div id="next"></div>`;
    const h = await api('/hearings/upcoming');
    const box = document.getElementById('next');
    box.innerHTML = h.length ? h.slice(0, 5).map(hearingCard).join('') : '<p class="empty">لا توجد جلسات قادمة.</p>';
  }

  async function renderCases(params) {
    title.textContent = 'القضايا';
    const state = params.get('state') || '';
    const q = params.get('q') || '';
    const filters = [['', 'الكل'], ['open', 'مفتوحة'], ['pending', 'بانتظار الحكم'], ['closed', 'مغلقة']];
    view.innerHTML = `
      <input class="search" id="q" placeholder="ابحث برقم القضية أو الموكل" value="${esc(q)}">
      <div class="chips">${filters.map(([v, l]) =>
        `<button class="chip ${v === state ? 'active' : ''}" data-state="${v}">${l}</button>`).join('')}</div>
      <div id="list"><p class="loading">جاري التحميل...</p></div>`;

    const search = document.getElementById('q');
    search.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') location.hash = `#/cases?state=${state}&q=${encodeURIComponent(search.value)}`;
    });
    document.querySelectorAll('.chip').forEach((b) => b.addEventListener('click', () => {
      location.hash = `#/cases?state=${b.dataset.state}&q=${encodeURIComponent(search.value)}`;
    }));

    const cases = await api(`/cases?state=${encodeURIComponent(state)}&q=${encodeURIComponent(q)}`);
    document.getElementById('list').innerHTML = cases.length
      ? cases.map((c) => `
        <a class="card" href="#/cases/${c.id}">
          <div class="row"><h3>${esc(c.name)}</h3><span class="badge">${LABEL.state[c.state] || c.state}</span></div>
          <p>${esc(c.title)}</p>
          <p>${esc(c.client)}</p>
        </a>`).join('')
      : '<p class="empty">لا توجد قضايا.</p>';
  }

  async function renderCase(id) {
    title.textContent = 'تفاصيل القضية';
    const c = await api(`/cases/${id}`);
    view.innerHTML = `
      <a class="back" href="#/cases">→ رجوع للقضايا</a>
      <div class="card"><h3>${esc(c.name)}</h3><p>${esc(c.title)}</p>
        <p>الموكل: ${esc(c.client)}</p><p>الطرف الآخر: ${esc(c.opposing_party || '—')}</p>
        <p>المحكمة: ${esc(c.court || '—')}</p>
        <p>الحالة: <span class="badge">${LABEL.state[c.state] || c.state}</span></p></div>
      <div class="kv">
        <div><small>إجمالي الأتعاب</small>${money(c.fee_total, c.currency)}</div>
        <div><small>المدفوع</small>${money(c.fee_paid, c.currency)}</div>
        <div><small>المتبقي</small>${money(c.fee_due, c.currency)}</div>
        <div><small>المصروفات</small>${money(c.expense_total, c.currency)}</div>
      </div>
      <h2 class="section-title">الجلسات</h2>
      ${c.hearings.length ? c.hearings.map(hearingCard).join('') : '<p class="empty">لا توجد جلسات.</p>'}
      <h2 class="section-title">المهام</h2>
      ${c.tasks.length ? c.tasks.map(taskCard).join('') : '<p class="empty">لا توجد مهام.</p>'}`;
    bindTaskButtons();
  }

  async function renderHearings() {
    title.textContent = 'الجلسات';
    const h = await api('/hearings/upcoming');
    view.innerHTML = h.length ? h.map(hearingCard).join('') : '<p class="empty">لا توجد جلسات قادمة.</p>';
  }

  async function renderTasks() {
    title.textContent = 'المهام';
    const t = await api('/tasks');
    view.innerHTML = t.length ? t.map(taskCard).join('') : '<p class="empty">لا توجد مهام مفتوحة. 🎉</p>';
    bindTaskButtons();
  }

  // ---------- Cards ----------
  function hearingCard(h) {
    return `
      <a class="card" href="#/cases/${h.case_id}">
        <div class="row"><h3>${esc(h.case_name)}</h3><span class="badge">${LABEL.hearing[h.state] || h.state}</span></div>
        <p>📅 ${fmtDateTime(h.hearing_date)}</p>
        <p>${esc(h.court || '')}</p>
      </a>`;
  }

  function taskCard(t) {
    const overdue = t.is_overdue ? '<span class="badge overdue">متأخرة</span>' : '';
    const done = t.state === 'done';
    return `
      <div class="card">
        <div class="row"><h3>${esc(t.name)}</h3>${overdue}</div>
        <p>القضية: ${esc(t.case_name)} · الموعد: ${fmtDate(t.deadline)}</p>
        <div class="row" style="margin-top:8px">
          <span class="badge ${done ? 'done' : ''}">${LABEL.task[t.state] || t.state}</span>
          ${done ? '' : `<button class="btn" data-task="${t.id}">تم ✔</button>`}
        </div>
      </div>`;
  }

  function bindTaskButtons() {
    document.querySelectorAll('button[data-task]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        btn.disabled = true;
        try {
          const fd = new FormData();
          fd.append('csrf_token', TOKEN);
          await api(`/tasks/${btn.dataset.task}/done`, { method: 'POST', body: fd });
          route();
        } catch (err) {
          btn.disabled = false;
          showError(err);
        }
      });
    });
  }

  // ---------- Router ----------
  async function route() {
    const hash = location.hash || '#/home';
    const [path, query] = hash.slice(1).split('?');
    const params = new URLSearchParams(query || '');
    const parts = path.split('/').filter(Boolean);
    const section = parts[0] || 'home';
    setActiveTab(section === 'cases' && parts[1] ? 'cases' : section);
    view.innerHTML = '<p class="loading">جاري التحميل...</p>';
    try {
      if (section === 'cases' && parts[1]) await renderCase(parts[1]);
      else if (section === 'cases') await renderCases(params);
      else if (section === 'hearings') await renderHearings();
      else if (section === 'tasks') await renderTasks();
      else await renderHome();
    } catch (err) {
      showError(err);
    }
  }

  window.addEventListener('hashchange', route);
  window.addEventListener('load', () => {
    if (!location.hash) location.hash = '#/home';
    route();
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('/law/sw.js').catch(() => {});
  });
})();
