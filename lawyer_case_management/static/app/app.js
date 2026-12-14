(function () {
  'use strict';

  const TOKEN = document.querySelector('meta[name="csrf-token"]').content;
  const API = '/law/api';
  const view = document.getElementById('view');
  const title = document.getElementById('title');

  // ---------- Translations ----------
  const I18N = {
    en: {
      home: 'Home', cases: 'Cases', hearings: 'Hearings', tasks: 'Tasks', caseDetail: 'Case',
      loading: 'Loading…', loginFirst: 'Please log in first.', login: 'Log in',
      forbidden: 'You are not allowed to see this data.', netError: 'Connection error. Please try again.',
      openCases: 'Active cases', hearingsWeek: 'Hearings in 7 days', overdueTasks: 'Overdue tasks',
      openTasks: 'Open tasks', deadlinesWeek: 'Deadlines in 7 days', nextHearings: 'Next hearings',
      noHearings: 'No upcoming hearings.', noCases: 'No cases.', noTasks: 'No open tasks. 🎉',
      searchCases: 'Search by case number or client', all: 'All', back: '← Back to cases',
      client: 'Client', opposing: 'Opposing party', court: 'Court', status: 'Status',
      feeTotal: 'Total fees', feePaid: 'Paid', feeDue: 'Due', expenses: 'Expenses',
      deadlines: 'Deadlines', noDeadlines: 'No open deadlines.', caseLabel: 'Case', due: 'Due',
      overdue: 'Overdue', markDone: 'Done ✔', switchLang: 'عربي',
      state: { draft: 'Draft', open: 'Open', pending: 'Pending judgment', won: 'Won', lost: 'Lost', closed: 'Closed' },
      hearing: { scheduled: 'Scheduled', done: 'Done', postponed: 'Postponed', cancelled: 'Cancelled' },
      task: { todo: 'To do', in_progress: 'In progress', done: 'Done' },
    },
    ar: {
      home: 'الرئيسية', cases: 'القضايا', hearings: 'الجلسات', tasks: 'المهام', caseDetail: 'تفاصيل القضية',
      loading: 'جارٍ التحميل…', loginFirst: 'يرجى تسجيل الدخول أولاً.', login: 'تسجيل الدخول',
      forbidden: 'ليست لديك صلاحية لعرض هذه البيانات.', netError: 'حدث خطأ في الاتصال. حاول مرة أخرى.',
      openCases: 'قضايا نشطة', hearingsWeek: 'جلسات خلال 7 أيام', overdueTasks: 'مهام متأخرة',
      openTasks: 'مهام مفتوحة', deadlinesWeek: 'مواعيد قانونية خلال 7 أيام', nextHearings: 'أقرب الجلسات',
      noHearings: 'لا توجد جلسات قادمة.', noCases: 'لا توجد قضايا.', noTasks: 'لا توجد مهام مفتوحة. 🎉',
      searchCases: 'ابحث برقم القضية أو الموكل', all: 'الكل', back: '→ رجوع إلى القضايا',
      client: 'الموكل', opposing: 'الخصم', court: 'المحكمة', status: 'الحالة',
      feeTotal: 'إجمالي الأتعاب', feePaid: 'المدفوع', feeDue: 'المتبقي', expenses: 'المصروفات',
      deadlines: 'المواعيد القانونية', noDeadlines: 'لا توجد مواعيد مفتوحة.', caseLabel: 'القضية', due: 'الموعد',
      overdue: 'متأخرة', markDone: 'تم ✔', switchLang: 'English',
      state: { draft: 'مسودة', open: 'مفتوحة', pending: 'بانتظار الحكم', won: 'مكسوبة', lost: 'خاسرة', closed: 'مغلقة' },
      hearing: { scheduled: 'مجدولة', done: 'تمت', postponed: 'مؤجلة', cancelled: 'ملغاة' },
      task: { todo: 'للتنفيذ', in_progress: 'قيد التنفيذ', done: 'منتهية' },
    },
  };

  const userLang = document.querySelector('meta[name="user-lang"]').content.startsWith('ar') ? 'ar' : 'en';
  let lang = localStorage.getItem('law_app_lang') || userLang;
  if (!I18N[lang]) lang = 'en';
  const t = (key) => I18N[lang][key] ?? key;
  const locale = () => (lang === 'ar' ? 'ar-EG' : 'en-GB');

  function applyLang() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.getElementById('lang-toggle').textContent = t('switchLang');
  }

  document.getElementById('lang-toggle').addEventListener('click', () => {
    lang = lang === 'ar' ? 'en' : 'ar';
    localStorage.setItem('law_app_lang', lang);
    applyLang();
    route();
  });

  // ---------- Helpers ----------
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString(locale()) : '—');
  const fmtDateTime = (iso) => (iso ? new Date(iso).toLocaleString(locale(), { dateStyle: 'medium', timeStyle: 'short' }) : '—');
  const money = (v, cur) => `${Number(v || 0).toLocaleString(locale())} ${esc(cur || '')}`;
  const label = (group, key) => esc(t(group)[key] || key);

  async function api(path, options = {}) {
    const res = await fetch(API + path, { credentials: 'same-origin', ...options });
    if (res.redirected || res.url.includes('/web/login') || res.status === 401) throw new Error('LOGIN');
    if (res.status === 403) throw new Error('FORBIDDEN');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return res.json();
  }

  function showError(err) {
    if (err.message === 'LOGIN') {
      const back = encodeURIComponent('/law/app');
      view.innerHTML = `<div class="msg">${t('loginFirst')} <a href="/web/login?redirect=${back}">${t('login')}</a></div>`;
    } else if (err.message === 'FORBIDDEN') {
      view.innerHTML = `<div class="msg">${t('forbidden')}</div>`;
    } else {
      view.innerHTML = `<div class="msg">${t('netError')}</div>`;
    }
  }

  function setActiveTab(name) {
    document.querySelectorAll('.tabbar a').forEach((a) => a.classList.toggle('active', a.dataset.tab === name));
  }

  // ---------- Screens ----------
  async function renderHome() {
    title.textContent = t('home');
    const [s, h] = await Promise.all([api('/summary'), api('/hearings/upcoming')]);
    view.innerHTML = `
      <div class="stat-grid">
        <div class="stat"><b>${s.open_cases}</b><span>${t('openCases')}</span></div>
        <div class="stat"><b>${s.hearings_week}</b><span>${t('hearingsWeek')}</span></div>
        <div class="stat ${s.deadlines_week ? 'warn' : ''}"><b>${s.deadlines_week}</b><span>${t('deadlinesWeek')}</span></div>
        <div class="stat ${s.overdue_tasks ? 'warn' : ''}"><b>${s.overdue_tasks}</b><span>${t('overdueTasks')}</span></div>
      </div>
      <h2 class="section-title">${t('nextHearings')}</h2>
      ${h.length ? h.slice(0, 5).map(hearingCard).join('') : `<p class="empty">${t('noHearings')}</p>`}`;
  }

  async function renderCases(params) {
    title.textContent = t('cases');
    const state = params.get('state') || '';
    const q = params.get('q') || '';
    const filters = [['', t('all')], ...['open', 'pending', 'won', 'lost', 'closed'].map((k) => [k, t('state')[k]])];
    view.innerHTML = `
      <input class="search" id="q" placeholder="${esc(t('searchCases'))}" value="${esc(q)}">
      <div class="chips">${filters.map(([v, l]) =>
        `<button class="chip ${v === state ? 'active' : ''}" data-state="${v}">${esc(l)}</button>`).join('')}</div>
      <div id="list"><p class="loading">${t('loading')}</p></div>`;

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
          <div class="row"><h3>${esc(c.name)}</h3><span class="badge">${label('state', c.state)}</span></div>
          <p>${esc(c.title)}</p>
          <p>${esc(c.client)}</p>
        </a>`).join('')
      : `<p class="empty">${t('noCases')}</p>`;
  }

  async function renderCase(id) {
    title.textContent = t('caseDetail');
    const c = await api(`/cases/${encodeURIComponent(id)}`);
    view.innerHTML = `
      <a class="back" href="#/cases">${t('back')}</a>
      <div class="card"><h3>${esc(c.name)}</h3><p>${esc(c.title)}</p>
        <p>${t('client')}: ${esc(c.client)}</p><p>${t('opposing')}: ${esc(c.opposing_party || '—')}</p>
        <p>${t('court')}: ${esc(c.court || '—')}</p>
        <p>${t('status')}: <span class="badge">${label('state', c.state)}</span></p></div>
      <div class="kv">
        <div><small>${t('feeTotal')}</small>${money(c.fee_total, c.currency)}</div>
        <div><small>${t('feePaid')}</small>${money(c.fee_paid, c.currency)}</div>
        <div><small>${t('feeDue')}</small>${money(c.fee_due, c.currency)}</div>
        <div><small>${t('expenses')}</small>${money(c.expense_total, c.currency)}</div>
      </div>
      <h2 class="section-title">${t('hearings')}</h2>
      ${c.hearings.length ? c.hearings.map(hearingCard).join('') : `<p class="empty">${t('noHearings')}</p>`}
      <h2 class="section-title">${t('deadlines')}</h2>
      ${c.deadlines.length ? c.deadlines.map(deadlineCard).join('') : `<p class="empty">${t('noDeadlines')}</p>`}
      <h2 class="section-title">${t('tasks')}</h2>
      ${c.tasks.length ? c.tasks.map(taskCard).join('') : `<p class="empty">${t('noTasks')}</p>`}`;
    bindTaskButtons();
  }

  async function renderHearings() {
    title.textContent = t('hearings');
    const h = await api('/hearings/upcoming');
    view.innerHTML = h.length ? h.map(hearingCard).join('') : `<p class="empty">${t('noHearings')}</p>`;
  }

  async function renderTasks() {
    title.textContent = t('tasks');
    const list = await api('/tasks');
    view.innerHTML = list.length ? list.map(taskCard).join('') : `<p class="empty">${t('noTasks')}</p>`;
    bindTaskButtons();
  }

  // ---------- Cards ----------
  function hearingCard(h) {
    return `
      <a class="card" href="#/cases/${h.case_id}">
        <div class="row"><h3>${esc(h.case_name)}</h3><span class="badge">${label('hearing', h.state)}</span></div>
        <p>📅 ${fmtDateTime(h.hearing_date)}</p>
        <p>${esc(h.court || '')}</p>
      </a>`;
  }

  function deadlineCard(d) {
    const badge = d.is_overdue ? `<span class="badge overdue">${t('overdue')}</span>`
      : (d.days_left <= 3 ? `<span class="badge soon">${fmtDate(d.deadline_date)}</span>` : '');
    return `
      <div class="card">
        <div class="row"><h3>${esc(d.name)}</h3>${badge}</div>
        <p>${t('due')}: ${fmtDate(d.deadline_date)}</p>
      </div>`;
  }

  function taskCard(task) {
    const overdue = task.is_overdue ? `<span class="badge overdue">${t('overdue')}</span>` : '';
    const done = task.state === 'done';
    return `
      <div class="card">
        <div class="row"><h3>${esc(task.name)}</h3>${overdue}</div>
        <p>${t('caseLabel')}: ${esc(task.case_name)} · ${t('due')}: ${fmtDate(task.deadline)}</p>
        <div class="row" style="margin-top:8px">
          <span class="badge ${done ? 'done' : ''}">${label('task', task.state)}</span>
          ${done ? '' : `<button class="btn" data-task="${task.id}">${t('markDone')}</button>`}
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
    setActiveTab(section);
    view.innerHTML = `<p class="loading">${t('loading')}</p>`;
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

  applyLang();
  window.addEventListener('hashchange', route);
  window.addEventListener('load', () => {
    if (!location.hash) location.hash = '#/home';
    route();
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('/law/sw.js').catch(() => {});
  });
})();
